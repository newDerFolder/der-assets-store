# -*- coding: utf-8 -*-
"""同步 gsDanmu 工程新增素材 -> assets/游戏资源/gsdanmu/

来源：C:/godotProject/gsDanmu（只读，绝不移动/修改/删除任何文件）
- sc/lh/ 中仓库快照缺失的截图 png（及配套 .import，若缺）
- galtalk/ 下的全部图片 png + .png.import（保留 galTalk_* 目录结构）
- 根目录 icon.svg + icon.svg.import
- sc/op.ogv（310 MB 片头视频）明确不入库

仅复制仓库里不存在的文件；已存在的文件不覆盖（md5 相同跳过，不同则报冲突）。
用法：python sync_gsdanmu_project.py [--dry-run]
产出：gsdanmu_project_sync.json（每条：来源相对路径、仓库路径、大小、md5、类别）"""
import os, sys, json, hashlib, shutil

OUT = os.path.dirname(os.path.abspath(__file__))
SRC = r"C:\godotProject\gsDanmu"
DEST = os.path.join(OUT, 'assets', '游戏资源', 'gsdanmu')
DRY = '--dry-run' in sys.argv
LOG = os.path.join(OUT, 'gsdanmu_project_sync.json')

EXCLUDED = ['sc/op.ogv']  # 310 MB 视频，不入库（见 收纳报告.md 第八节）


def classified():
    """已归类移出 游戏资源/gsdanmu（gs_mapping.json）或已去重删除（gs_dedup.csv）的相对路径集合。
    这些文件已按分类重命名放入 assets/<分类>/ 或 assets/音频/，重跑同步时不再复制回来。"""
    skip = set()
    mp = os.path.join(OUT, 'gs_mapping.json')
    if os.path.isfile(mp):
        for e in json.load(open(mp, encoding='utf-8')).get('new_entries', []):
            if e.get('old_rel', '').startswith('游戏资源/gsdanmu/'):
                skip.add(e['old_rel'][len('游戏资源/gsdanmu/'):])
    dp = os.path.join(OUT, 'gs_dedup.csv')
    if os.path.isfile(dp):
        import csv
        for r in csv.DictReader(open(dp, encoding='utf-8-sig')):
            if r['原路径'].startswith('assets/游戏资源/gsdanmu/'):
                skip.add(r['原路径'][len('assets/游戏资源/gsdanmu/'):])
    ap = os.path.join(OUT, 'audio_mapping.json')
    if os.path.isfile(ap):
        for e in json.load(open(ap, encoding='utf-8')).get('new_entries', []):
            if e.get('old_rel', '').startswith('游戏资源/gsdanmu/'):
                skip.add(e['old_rel'][len('游戏资源/gsdanmu/'):])
    return skip


def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''):
            h.update(c)
    return h.hexdigest()


def plan():
    """返回 [(src_rel_in_project, dest_rel_in_repo_root, kind)]"""
    items = []

    # 1) sc/ 下快照缺失的媒体文件（png/jpg/webp/gif/mp3/wav/ogg/svg），op.ogv 除外
    media_ext = ('.png', '.jpg', '.jpeg', '.webp', '.gif', '.mp3', '.wav', '.ogg', '.svg')
    sc_dir = os.path.join(SRC, 'sc')
    for root, _, files in os.walk(sc_dir):
        for fn in sorted(files):
            rel = os.path.relpath(os.path.join(root, fn), SRC).replace('\\', '/')
            if rel in EXCLUDED or not fn.lower().endswith(media_ext):
                continue
            dst_rel = rel[len('sc/'):]
            items.append((rel, dst_rel, 'sc_new_media'))

    # 2) galtalk/ 下的 png + 对应 .import（保持目录结构）
    gt_dir = os.path.join(SRC, 'galtalk')
    for root, _, files in os.walk(gt_dir):
        for fn in sorted(files):
            if not fn.lower().endswith(('.png', '.png.import')):
                continue
            rel = os.path.relpath(os.path.join(root, fn), SRC).replace('\\', '/')
            items.append((rel, rel, 'galtalk'))

    # 3) 工程图标
    for fn in ('icon.svg', 'icon.svg.import'):
        if os.path.isfile(os.path.join(SRC, fn)):
            items.append((fn, fn, 'project_icon'))

    # 去重 + 只保留仓库里还没有的；已归类/已去重的不再复制
    skip = classified()
    out, seen = [], set()
    for src_rel, dst_rel, kind in items:
        if src_rel in seen:
            continue
        seen.add(src_rel)
        if dst_rel in skip:
            continue
        sp = os.path.join(SRC, src_rel)
        dp = os.path.join(DEST, dst_rel)
        if os.path.exists(dp):
            assert os.path.isfile(dp) and md5(sp) == md5(dp), 'conflict: ' + dst_rel
            continue  # 仓库已有且内容一致
        out.append((src_rel, dst_rel, kind))
    return out


def main():
    assert os.path.isdir(SRC), SRC
    todo = plan()
    print('to copy:', len(todo), 'files,', sum(os.path.getsize(os.path.join(SRC, s)) for s, _, _ in todo), 'bytes')
    for s, d, k in todo:
        print(' ', k, s, '->', d)
    if DRY:
        return

    entries = []
    for src_rel, dst_rel, kind in todo:
        sp = os.path.join(SRC, src_rel)
        dp = os.path.join(DEST, dst_rel)
        os.makedirs(os.path.dirname(dp), exist_ok=True)
        shutil.copy2(sp, dp)
        h = md5(sp)
        assert md5(dp) == h, 'md5 mismatch after copy: ' + dst_rel
        entries.append({
            'source': 'C:/godotProject/gsDanmu/' + src_rel,
            'repo_path': 'assets/游戏资源/gsdanmu/' + dst_rel,
            'kind': kind, 'size_bytes': os.path.getsize(dp), 'md5': h,
        })

    # 与旧日志合并（重复运行幂等）
    old = []
    if os.path.isfile(LOG):
        old = json.load(open(LOG, encoding='utf-8')).get('entries', [])
    by_path = {e['repo_path']: e for e in old}
    for e in entries:
        by_path[e['repo_path']] = e
    doc = {
        'source_project': 'C:/godotProject/gsDanmu',
        'note': '只读复制，源工程未做任何改动；op.ogv（310MB 视频）未入库',
        'excluded': ['sc/op.ogv'],
        'entries': sorted(by_path.values(), key=lambda e: e['repo_path']),
    }
    json.dump(doc, open(LOG, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('copied', len(entries), 'files; log entries ->', len(doc['entries']))


if __name__ == '__main__':
    main()
