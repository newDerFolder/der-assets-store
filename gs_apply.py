# -*- coding: utf-8 -*-
"""把 gsdanmu 游戏资源中的唯一内容移动到原有分类（去重 / 移动 / 音频保留原名）
- 197 张图片：游戏资源/gsdanmu/<src> -> assets/<分类>/<前缀_名称[_修饰][_序号]>.<ext>
- 29 个音频：游戏资源/gsdanmu/<src> -> assets/音频/<原名>，并向 audio_mapping.json 追加 AU015–AU043
- 67 个与已有素材 md5 相同的 png + 11 个组内重复副本：从仓库 gsdanmu 目录删除，记录 gs_dedup.csv
用法：python gs_apply.py [--dry-run]
产出：gs_mapping.json、整理映射表_游戏资源.csv、gs_dedup.csv，并更新 audio_mapping.json / 整理映射表_音频.csv"""
import os, sys, json, csv, shutil, datetime, collections

OUT = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(OUT, 'assets')
GS_DIR = os.path.join(ASSETS, '游戏资源', 'gsdanmu')
DRY = '--dry-run' in sys.argv

PREFIX = {'角色': '角色', '界面': '界面', '武器装备': '武器', '杂项道具': '道具', '植物或建筑': '植物建筑', '特效或子弹': '特效'}
CATS = ['角色', '武器装备', '杂项道具', '植物或建筑', '特效或子弹', '界面']

AUDIO_DESC = {
    'sound_BGM': '背景音乐：{}（gsDanmu 游戏音频，保留原名）',
    'sound_roleYY/gzc': '界面/角色音：{}（gsDanmu 游戏音频，保留原名）',
    'sound_roleYY/story': '剧情语音：{}（gsDanmu 游戏音频，保留原名）',
    'sound_yx': '音效：{}（gsDanmu 游戏音频，保留原名）',
}


def md5(p):
    import hashlib
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''):
            h.update(c)
    return h.hexdigest()


def mtime_str(p):
    return datetime.datetime.fromtimestamp(os.path.getmtime(p)).strftime('%Y-%m-%d %H:%M:%S')


def db_rel(src):
    d = os.path.dirname(src)
    return 'gsDanmu根目录' if not d else 'gsDanmu/' + d


def main():
    inv = json.load(open(os.path.join(OUT, 'gs_inventory.json'), encoding='utf-8'))
    cls = json.load(open(os.path.join(OUT, 'gs_classify.json'), encoding='utf-8'))
    cls_by_id = {c['id']: c for c in cls}

    # 现有文件名集合（Windows 不区分大小写）
    existing = set()
    for cat in CATS + ['音频']:
        for fn in os.listdir(os.path.join(ASSETS, cat)):
            existing.add(fn.lower())

    entries, audio_entries = [], []
    plan = []  # (src_abs, dst_abs)
    src_to_newrel = {}
    conflicts = []

    for c in inv['candidates']:
        r = cls_by_id[c['id']]
        assert r['cat'] in CATS
        ext = c['ext']
        base = PREFIX[r['cat']] + '_' + r['name']
        if r['variant']:
            base += '_' + r['variant']
        if r['seq']:
            base += '_' + r['seq']
        new_fn = base + ext
        if new_fn.lower() in existing:
            conflicts.append(new_fn)
        existing.add(new_fn.lower())
        new_rel = r['cat'] + '/' + new_fn
        old_rel = '游戏资源/gsdanmu/' + c['src']
        src_abs = os.path.join(GS_DIR, c['src'].replace('/', os.sep))
        dst_abs = os.path.join(ASSETS, r['cat'], new_fn)
        plan.append((src_abs, dst_abs))
        src_to_newrel[c['src']] = new_rel
        entries.append({
            'id': c['id'], 'cat': r['cat'], 'name': r['name'], 'variant': r['variant'], 'seq': r['seq'],
            'new_fn': new_fn, 'new_rel': new_rel, 'old_rel': old_rel,
            'desc': r['desc'], 'tags': r['tags'], 'conf': r['conf'],
            'source_group': db_rel(c['src']),
            'width': c['width'], 'height': c['height'], 'is_animated': c['is_animated'], 'n_frames': c['n_frames'],
            'size_bytes': c['size_bytes'], 'date_guess': mtime_str(src_abs), 'md5': c['md5'], 'origin': '游戏资源/gsdanmu',
        })

    for a in inv['audio']:
        src = a['src']
        stem = os.path.splitext(os.path.basename(src))[0]
        new_fn = os.path.basename(src)
        if new_fn.lower() in existing:
            conflicts.append(new_fn)
        existing.add(new_fn.lower())
        new_rel = '音频/' + new_fn
        old_rel = '游戏资源/gsdanmu/' + src
        src_abs = os.path.join(GS_DIR, src.replace('/', os.sep))
        dst_abs = os.path.join(ASSETS, '音频', new_fn)
        plan.append((src_abs, dst_abs))
        src_to_newrel[src] = new_rel
        d = os.path.dirname(src)
        audio_entries.append({
            'id': a['id'], 'cat': '音频', 'name': stem, 'variant': '', 'seq': '',
            'new_fn': new_fn, 'new_rel': new_rel, 'old_rel': old_rel,
            'desc': AUDIO_DESC.get(d, '音频：{}（gsDanmu 游戏音频，保留原名）').format(stem),
            'tags': ['音频', 'mp3', d.split('/')[-1], stem], 'conf': 'high',
            'source_group': db_rel(src), 'size_bytes': a['size_bytes'], 'md5': a['md5'],
            'date_guess': mtime_str(src_abs),
        })

    if conflicts:
        print('NAME CONFLICTS:', conflicts)
        sys.exit(1)

    # 重复项（待删除）
    dedup = []
    for x in inv['dup_library']:
        dedup.append({'src': x['src'], 'reason': '与已有素材内容相同（md5 一致）',
                      'retained': 'assets/' + x['retained'], 'md5': x['md5']})
    for x in inv['dup_internal']:
        rep_new = src_to_newrel[x['retained_src']]
        dedup.append({'src': x['src'], 'reason': 'gsdanmu 组内重复副本',
                      'retained': 'assets/' + rep_new, 'md5': x['md5']})

    print(f'images {len(entries)} | audio {len(audio_entries)} | dedup-delete {len(dedup)}')
    n_by_cat = collections.Counter(e['cat'] for e in entries)
    print('images by cat', dict(n_by_cat))
    if DRY:
        for s, d in plan[:5]:
            print('  move', os.path.relpath(s, GS_DIR).replace(os.sep, '/'), '->', os.path.relpath(d, ASSETS))
        return

    # 1) 移动
    for src_abs, dst_abs in plan:
        assert os.path.isfile(src_abs), src_abs
        assert not os.path.exists(dst_abs), dst_abs
        os.rename(src_abs, dst_abs)

    # 2) 删除重复副本
    for x in dedup:
        p = os.path.join(GS_DIR, x['src'].replace('/', os.sep))
        assert os.path.isfile(p), p
        assert md5(p) == x['md5']
        os.remove(p)

    # 3) 写日志
    json.dump({'note': 'gsdanmu 游戏资源 197 张唯一图片归入六大分类；29 个音频见 audio_mapping.json（AU015–AU043）',
               'new_entries': entries},
              open(os.path.join(OUT, 'gs_mapping.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    cols = ['编号', '原路径', '新路径', '分类', '新文件名', '名称', '修饰', '序号', '置信度', '描述', '标签', '原文件夹', '原文件名', '名称类型', '原提示', '宽', '高', '是否动图', '帧数', '大小字节', '推测日期', 'MD5']
    with open(os.path.join(OUT, '整理映射表_游戏资源.csv'), 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(cols)
        for e in entries:
            rel_src = e['old_rel'][len('游戏资源/gsdanmu/'):]
            d = os.path.dirname(rel_src)
            old_folder = '游戏资源/gsdanmu' + ('/' + d if d else '')
            w.writerow([
                e['id'], e['old_rel'], 'assets/' + e['new_rel'], e['cat'], e['new_fn'], e['name'], e['variant'], e['seq'],
                e['conf'], e['desc'], '|'.join(e['tags']), old_folder, os.path.basename(rel_src), '游戏资源', '',
                e.get('width', ''), e.get('height', ''), e.get('is_animated', False), e.get('n_frames', 1),
                e.get('size_bytes', ''), e.get('date_guess', ''), e['md5'],
            ])

    with open(os.path.join(OUT, 'gs_dedup.csv'), 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['原路径', '原因', '保留文件', 'MD5'])
        for x in dedup:
            w.writerow(['assets/游戏资源/gsdanmu/' + x['src'], x['reason'], x['retained'], x['md5']])

    amp = os.path.join(OUT, 'audio_mapping.json')
    adoc = json.load(open(amp, encoding='utf-8'))
    have = {e['id'] for e in adoc['new_entries']}
    for e in audio_entries:
        if e['id'] not in have:
            adoc['new_entries'].append(e)
    json.dump(adoc, open(amp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    # 整理映射表_音频.csv 追加行（按编号去重）
    acsv = os.path.join(OUT, '整理映射表_音频.csv')
    old_rows = list(csv.reader(open(acsv, encoding='utf-8-sig')))
    header, body = old_rows[0], old_rows[1:]
    have_ids = {r[0] for r in body}
    for e in audio_entries:
        if e['id'] in have_ids:
            continue
        body.append([
            e['id'], e['old_rel'], 'assets/' + e['new_rel'], '音频', e['new_fn'], e['name'], '', '',
            e['conf'], e['desc'], '|'.join(e['tags']), e['source_group'], e['new_fn'], '音频', '',
            '', '', False, 1, e['size_bytes'], e['date_guess'], e['md5'],
        ])
    with open(acsv, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(body)

    print('moved', len(plan), 'deleted', len(dedup), 'audio entries', len(audio_entries))


if __name__ == '__main__':
    main()
