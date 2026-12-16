# -*- coding: utf-8 -*-
"""收纳 C:/asset/old 其他素材进仓库 assets/：
  - Pixel Studio 6 类        -> assets/<分类>/...            (原样移动，不改名)
  - gsdanmu 素材传输/sc      -> assets/游戏资源/gsdanmu/...  (原样移动，保留 Godot 引用)
  - 素材 mp3/屏保            -> assets/其他/音频|屏保/...
  - 86 张独有像素散图        -> assets/<分类>/<中文名>.png   (视觉分类+重命名)
  - 138 个完全重复文件       -> 删除（保留唯一一份）
生成 ingest_moves.csv / ingest_deleted.csv / 回滚_收纳.py
用法: python ingest_apply.py --dry-run | --apply
"""
import os, sys, json, csv, shutil, collections, hashlib

OUT = os.path.dirname(os.path.abspath(__file__))
OLD = r"C:\asset\old"
ASSETS = os.path.join(OUT, 'assets')
PS_DIR = os.path.join(OLD, 'Pixel Studio')

PREFIX = {'角色': '角色', '武器装备': '武器', '杂项道具': '道具', '植物或建筑': '植物建筑', '特效或子弹': '特效', '界面': '界面'}
IMG_EXT = ('.png', '.jpg', '.jpeg', '.gif', '.webp', '.bmp')


def walk(root):
    res = []
    for dp, dn, fn in os.walk(root):
        dn.sort()
        for f in sorted(fn):
            res.append(os.path.join(dp, f))
    return res


def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''):
            h.update(c)
    return h.hexdigest()


def old_path(rel):
    return os.path.join(OLD, rel.replace('/', os.sep))


def other_rel(src_rel):
    """非像素画保留文件的新路径（相对 assets/）"""
    if src_rel.startswith('素材/other/屏保/'):
        return '其他/屏保/' + src_rel[len('素材/other/屏保/'):]
    if src_rel.endswith('.mp3'):
        return '其他/音频/' + os.path.basename(src_rel)
    raise ValueError(src_rel)


def build_plan():
    inv = json.load(open(os.path.join(OUT, 'ingest_inventory.json'), encoding='utf-8'))
    cls = {c['id']: c for c in json.load(open(os.path.join(OUT, 'ingest_classify.json'), encoding='utf-8'))}

    moves = []      # (src_abs, dst_abs, src_rel_old, dst_rel_repo, kind, md5)
    deletes = []    # (path_abs, path_rel_old, reason, keep_old_rel, md5)

    # A. Pixel Studio 已整理 6 类
    for p in walk(PS_DIR):
        rel = os.path.relpath(p, PS_DIR).replace(os.sep, '/')
        dst_rel = 'assets/' + rel
        assert rel.split('/')[0] in PREFIX, rel
        moves.append((p, os.path.join(OUT, dst_rel.replace('/', os.sep)), 'Pixel Studio/' + rel, dst_rel, 'move', md5(p)))

    # B. gsdanmu sc 项目资源
    for it in inv['keep_project']['gsdanmu_sc']:
        src_rel = it['src']
        dst_rel = 'assets/游戏资源/gsdanmu/' + it['rel'][len('gsdanmu/'):]
        moves.append((old_path(src_rel), os.path.join(OUT, dst_rel.replace('/', os.sep)), src_rel, dst_rel, 'move', it['md5']))

    # C. 素材 其他保留文件（mp3 / 屏保）
    for src_rel in inv['keep_project']['other_files']:
        dst_rel = 'assets/' + other_rel(src_rel)
        moves.append((old_path(src_rel), os.path.join(OUT, dst_rel.replace('/', os.sep)), src_rel, dst_rel, 'move', None))

    # D. 86 张散图 -> 分类中文命名
    existing_names = set()
    for p in walk(PS_DIR):
        existing_names.add(os.path.relpath(p, PS_DIR).replace(os.sep, '/'))
    planned = set()
    new_entries = []
    for c in inv['candidates']:
        k = cls[c['id']]
        prefix = PREFIX[k['cat']]
        fn = prefix + '_' + k['name']
        if k['variant']:
            fn += '_' + k['variant']
        if k['seq']:
            fn += '_' + k['seq']
        fn += c['ext']
        fn = fn.replace('\\', '_').replace('/', '_').replace(':', '_').replace('*', '_').replace('?', '_').replace('"', '_')
        rel = k['cat'] + '/' + fn
        assert rel not in existing_names, ('collision with existing', rel)
        assert rel not in planned, ('collision among new', rel)
        planned.add(rel)
        dst_rel = 'assets/' + rel
        dst_abs = os.path.join(OUT, dst_rel.replace('/', os.sep))
        moves.append((old_path(c['src']), dst_abs, c['src'], dst_rel, 'classify', c['md5']))
        new_entries.append({
            'id': c['id'], 'cat': k['cat'], 'name': k['name'], 'variant': k['variant'], 'seq': k['seq'],
            'new_fn': fn, 'new_rel': rel, 'old_rel': c['src'], 'old_path': c['src'],
            'desc': k['desc'], 'tags': k['tags'], 'conf': k['conf'],
            'source_group': c['source_group'],
            'width': c.get('width'), 'height': c.get('height'), 'mode': c.get('mode'),
            'is_animated': c.get('is_animated', False), 'n_frames': c.get('n_frames', 1),
            'size_bytes': c.get('size'), 'md5': c['md5'],
        })

    # E. 重复删除
    for d in inv['deletions']:
        deletes.append((old_path(d['path']), d['path'], d['reason'], d['keep'], d['md5']))

    return moves, deletes, new_entries


def validate(moves, deletes):
    errs = []
    seen_dst = {}
    srcs = set()
    for src, dst, srel, drel, kind, h in moves:
        if not os.path.isfile(src):
            errs.append('missing src: ' + srel)
        if src in srcs:
            errs.append('dup src: ' + srel)
        srcs.add(src)
        if os.path.exists(dst):
            errs.append('dst exists: ' + drel)
        if dst in seen_dst:
            errs.append(f'dup dst: {drel} <- {seen_dst[dst]} , {srel}')
        seen_dst[dst] = srel
    for p, rel, reason, keep, h in deletes:
        if not os.path.isfile(p):
            errs.append('missing del: ' + rel)
        if p in srcs:
            errs.append('both move and delete: ' + rel)
    # 覆盖检查：C:/asset/old 下每个文件都必须被 plan 覆盖
    covered = {os.path.normcase(m[0]) for m in moves} | {os.path.normcase(d[0]) for d in deletes}
    missing = []
    for r in ('Pixel Studio', 'gsdanmu', '素材'):
        for p in walk(os.path.join(OLD, r)):
            if os.path.normcase(p) not in covered:
                missing.append(p)
    if missing:
        errs.append('files not covered: %d sample=%s' % (len(missing), missing[:5]))
    return errs


def main():
    mode = '--apply' if '--apply' in sys.argv else '--dry-run'
    moves, deletes, new_entries = build_plan()
    errs = validate(moves, deletes)
    print('plan: moves=%d deletes=%d new_entries=%d' % (len(moves), len(deletes), len(new_entries)))
    if errs:
        print('VALIDATION FAILED:'); [print(' ', e) for e in errs[:30]]
        sys.exit(1)
    if mode == '--dry-run':
        print('dry-run OK; re-run with --apply')
        return

    # 执行：先移动，再删除，再清理空目录
    for src, dst, srel, drel, kind, h in moves:
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        os.rename(src, dst)
    for p, rel, reason, keep, h in deletes:
        os.remove(p)

    # 清理空目录（不动 C:/asset/old 本身）
    for r in ('Pixel Studio', 'gsdanmu', '素材'):
        root = os.path.join(OLD, r)
        for dp, dn, fn in os.walk(root, topdown=False):
            if not os.listdir(dp):
                os.rmdir(dp)
    leftover = []
    for r in ('Pixel Studio', 'gsdanmu', '素材'):
        rp = os.path.join(OLD, r)
        if os.path.exists(rp) or any(True for _ in walk(rp)):
            leftover.append(rp)
    print('leftover in old:', leftover)

    # 写日志
    with open(os.path.join(OUT, 'ingest_moves.csv'), 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['old_path_rel', 'new_path_repo', 'kind'])
        for src, dst, srel, drel, kind, h in moves:
            w.writerow([srel, drel, kind])
    # keep 的旧路径 -> 新路径
    keep_map = {srel: drel for src, dst, srel, drel, kind, h in moves}
    with open(os.path.join(OUT, 'ingest_deleted.csv'), 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['deleted_path_rel', 'reason', 'keep_path_rel', 'keep_path_repo', 'md5'])
        for p, rel, reason, keep, h in deletes:
            w.writerow([rel, reason, keep, keep_map.get(keep, ''), h])
    json.dump({'new_entries': new_entries}, open(os.path.join(OUT, 'ingest_mapping.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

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
    print('applied moves=%d deletes=%d' % (len(moves), len(deletes)))


if __name__ == '__main__':
    main()
