# -*- coding: utf-8 -*-
"""搬迁已执行完成后，补写日志：ingest_moves.csv / ingest_deleted.csv / ingest_mapping.json / 回滚_收纳.py"""
import os, json, csv, hashlib, re, datetime

OUT = os.path.dirname(os.path.abspath(__file__))
OLD = r"C:\asset\old"
ASSETS = os.path.join(OUT, 'assets')
PREFIX = {'角色': '角色', '武器装备': '武器', '杂项道具': '道具', '植物或建筑': '植物建筑', '特效或子弹': '特效', '界面': '界面'}
CATS = list(PREFIX)


def guess_date(src_rel, asset_abs):
    """从原文件名提取时间：13 位毫秒时间戳 / MM-DD-YYYY HH-MM-SS / MMDDYYYY HHMMSS，回退文件 mtime"""
    fn = os.path.basename(src_rel)
    m = re.search(r'(1[5-9]\d{11})', fn)
    if m:
        try:
            return datetime.datetime.fromtimestamp(int(m.group(1)) / 1000).strftime('%Y-%m-%d %H:%M:%S')
        except Exception:
            pass
    m = re.search(r'(\d{2})-(\d{2})-(\d{4})[ _](\d{2})-(\d{2})-(\d{2})', fn)
    if m:
        mo, d, y, hh, mi, ss = m.groups()
        return f'{y}-{mo}-{d} {hh}:{mi}:{ss}'
    m = re.search(r'(\d{2})(\d{2})(\d{4})[ _](\d{2})(\d{2})(\d{2})', fn)
    if m:
        mo, d, y, hh, mi, ss = m.groups()
        return f'{y}-{mo}-{d} {hh}:{mi}:{ss}'
    m = re.search(r'(\d{4})(\d{2})(\d{2})', fn)
    if m and m.group(1).startswith(('19', '20')):
        y, mo, d = m.groups()
        return f'{y}-{mo}-{d} 00:00:00'
    try:
        return datetime.datetime.fromtimestamp(os.path.getmtime(asset_abs)).strftime('%Y-%m-%d %H:%M:%S')
    except Exception:
        return ''


def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''):
            h.update(c)
    return h.hexdigest()


def walk(root):
    res = []
    for dp, dn, fn in os.walk(root):
        dn.sort()
        for f in sorted(fn):
            res.append(os.path.join(dp, f))
    return res


def other_rel(src_rel):
    if src_rel.startswith('素材/other/屏保/'):
        return '其他/屏保/' + src_rel[len('素材/other/屏保/'):]
    if src_rel.endswith('.mp3'):
        return '音频/' + os.path.basename(src_rel)
    raise ValueError(src_rel)


inv = json.load(open(os.path.join(OUT, 'ingest_inventory.json'), encoding='utf-8'))
cls = {c['id']: c for c in json.load(open(os.path.join(OUT, 'ingest_classify.json'), encoding='utf-8'))}

moves = []
# 先算出新增分类散图的 new_rel，避免与 Pixel Studio 已整理文件混淆
new_rels = set()
for c in inv['candidates']:
    k = cls[c['id']]
    fn = PREFIX[k['cat']] + '_' + k['name']
    if k['variant']:
        fn += '_' + k['variant']
    if k['seq']:
        fn += '_' + k['seq']
    fn += c['ext']
    for ch in '\\/:*?"<>|':
        fn = fn.replace(ch, '_')
    new_rels.add(k['cat'] + '/' + fn)

# A. Pixel Studio 6 类
for cat in CATS:
    for p in walk(os.path.join(ASSETS, cat)):
        rel = os.path.relpath(p, ASSETS).replace(os.sep, '/')
        if rel in new_rels:
            continue
        moves.append(('Pixel Studio/' + rel, 'assets/' + rel, 'move'))
# B. gsdanmu sc
for it in inv['keep_project']['gsdanmu_sc']:
    dst_rel = 'assets/游戏资源/gsdanmu/' + it['rel'][len('gsdanmu/'):]
    moves.append((it['src'], dst_rel, 'move'))
# C. 素材 其他保留
for src_rel in inv['keep_project']['other_files']:
    kind = 'audio' if src_rel.endswith('.mp3') else 'move'
    moves.append((src_rel, 'assets/' + other_rel(src_rel), kind))
# C2. 音乐/原创 音频（ingest_audio.py 之后）
audio_map = os.path.join(OUT, 'audio_mapping.json')
if os.path.exists(audio_map):
    for e in json.load(open(audio_map, encoding='utf-8'))['new_entries']:
        if e['old_rel'].startswith('音乐/原创/'):
            moves.append(('../' + e['old_rel'], 'assets/' + e['new_rel'], 'audio'))

# D. 分类散图
new_entries = []
for c in inv['candidates']:
    k = cls[c['id']]
    fn = PREFIX[k['cat']] + '_' + k['name']
    if k['variant']:
        fn += '_' + k['variant']
    if k['seq']:
        fn += '_' + k['seq']
    fn += c['ext']
    for ch in '\\/:*?"<>|':
        fn = fn.replace(ch, '_')
    rel = k['cat'] + '/' + fn
    dst_rel = 'assets/' + rel
    moves.append((c['src'], dst_rel, 'classify'))
    new_entries.append({
        'id': c['id'], 'cat': k['cat'], 'name': k['name'], 'variant': k['variant'], 'seq': k['seq'],
        'new_fn': fn, 'new_rel': rel, 'old_rel': c['src'], 'old_path': c['src'],
        'desc': k['desc'], 'tags': k['tags'], 'conf': k['conf'],
        'source_group': c['source_group'],
        'width': c.get('width'), 'height': c.get('height'), 'mode': c.get('mode'),
        'is_animated': c.get('is_animated', False), 'n_frames': c.get('n_frames', 1),
        'size_bytes': c.get('size'), 'md5': c['md5'],
        'orig_filename': os.path.basename(c['src']),
        'date_guess': guess_date(c['src'], os.path.join(OUT, dst_rel.replace('/', os.sep))),
    })

# 校验所有目标存在、源相对路径符合预期
bad = [m for m in moves if not os.path.isfile(os.path.join(OUT, m[1].replace('/', os.sep)))]
assert not bad, bad[:5]
names = [m[1] for m in moves]
assert len(names) == len(set(names)), 'dup dst'
print('moves', len(moves), 'classify', len(new_entries))

with open(os.path.join(OUT, 'ingest_moves.csv'), 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f)
    w.writerow(['old_path_rel', 'new_path_repo', 'kind'])
    w.writerows(moves)
keep_map = {m[0]: m[1] for m in moves}

with open(os.path.join(OUT, 'ingest_deleted.csv'), 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f)
    w.writerow(['deleted_path_rel', 'reason', 'keep_path_rel', 'keep_path_repo', 'md5'])
    for d in inv['deletions']:
        assert d['keep'] in keep_map, ('keep not moved', d)
        w.writerow([d['path'], d['reason'], d['keep'], keep_map[d['keep']], d['md5']])

json.dump({'new_entries': new_entries}, open(os.path.join(OUT, 'ingest_mapping.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('deletions', len(inv['deletions']))

# 回滚脚本
rb = '''# -*- coding: utf-8 -*-
"""回滚「收纳」：把 assets/ 里的文件移回 C:/asset/old，并按需还原已删除的重复副本
用法: python 回滚_收纳.py [--dry-run]"""
import os, csv, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
OLD = r"C:\\asset\\old"
dry = '--dry-run' in sys.argv
moves = list(csv.DictReader(open(os.path.join(HERE, 'ingest_moves.csv'), encoding='utf-8-sig')))
dels = list(csv.DictReader(open(os.path.join(HERE, 'ingest_deleted.csv'), encoding='utf-8-sig')))
if dry:
    print('will move back', len(moves), 'files; restore', len(dels), 'duplicates'); sys.exit(0)
ok = fail = 0
for r in reversed(moves):
    src = os.path.join(HERE, r['new_path_repo'].replace('/', os.sep))
    dst = os.path.join(OLD, r['old_path_rel'].replace('/', os.sep))
    if os.path.exists(src) and not os.path.exists(dst):
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        os.rename(src, dst); ok += 1
    else:
        fail += 1; print('skip', r['new_path_repo'])
rok = rfail = 0
for r in dels:
    keep = os.path.join(OLD, r['keep_path_rel'].replace('/', os.sep))
    dst = os.path.join(OLD, r['deleted_path_rel'].replace('/', os.sep))
    if r['keep_path_rel'] and os.path.exists(keep) and not os.path.exists(dst):
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(keep, dst); rok += 1
    else:
        rfail += 1; print('skip restore', r['deleted_path_rel'])
print('moved back', ok, 'skipped', fail, '; restored dup', rok, 'skipped', rfail)
'''
with open(os.path.join(OUT, '回滚_收纳.py'), 'w', encoding='utf-8', newline='\n') as f:
    f.write(rb)
print('wrote rollback script')
