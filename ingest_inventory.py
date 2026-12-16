# -*- coding: utf-8 -*-
"""盘点 C:/asset/old 下其他文件夹：去重 + 分类候选清单 -> ingest_candidates.json / ingest_actions.json"""
import os, json, hashlib, collections
from PIL import Image

OLD = r"C:\asset\old"
OUT = os.path.dirname(os.path.abspath(__file__))
IMG_EXT = ('.png', '.jpg', '.jpeg', '.gif', '.webp', '.bmp')


def walk(root):
    res = []
    for dp, dn, fn in os.walk(root):
        dn.sort()
        for f in sorted(fn):
            res.append(os.path.join(dp, f).replace(os.sep, '/'))
    return res


def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''):
            h.update(c)
    return h.hexdigest()


def info(p):
    ext = os.path.splitext(p)[1].lower()
    d = {'md5': md5(p), 'size': os.path.getsize(p), 'ext': ext}
    if ext in IMG_EXT:
        try:
            with Image.open(p) as im:
                d['width'], d['height'] = im.size
                d['mode'] = im.mode
                d['is_animated'] = bool(getattr(im, 'is_animated', False))
                d['n_frames'] = getattr(im, 'n_frames', 1)
        except Exception as e:
            d['error'] = str(e)
    return d


def rel_old(p):
    return os.path.relpath(p, OLD).replace(os.sep, '/')


def main():
    # 已经整理完成的 Pixel Studio 集合（md5 -> 路径）
    ps = {}
    for p in walk(os.path.join(OLD, 'Pixel Studio')):
        ps.setdefault(md5(p), []).append(rel_old(p))

    # ---- gsdanmu ----
    g_root = [p for p in walk(os.path.join(OLD, 'gsdanmu')) if os.path.dirname(p) == os.path.join(OLD, 'gsdanmu').replace(os.sep, '/')]
    g_sc = [p for p in walk(os.path.join(OLD, 'gsdanmu', '素材传输'))]
    sc_by_md5 = collections.defaultdict(list)
    for p in g_sc:
        sc_by_md5[md5(p)].append(p)

    # ---- 素材 ----
    m_all = walk(os.path.join(OLD, '素材'))
    m_by_md5 = collections.defaultdict(list)
    for p in m_all:
        m_by_md5[md5(p)].append(p)

    candidates = []   # 待视觉分类的独有像素散图
    keep_as_is = []   # 原样保留的目录（项目资源 / 屏保 / 音频）
    deletions = []    # 完全重复的冗余文件 -> 保留哪一份

    # gsdanmu 根目录散图
    for p in g_root:
        h = md5(p)
        if h in sc_by_md5:
            deletions.append({'path': rel_old(p), 'reason': 'duplicate', 'keep': rel_old(sc_by_md5[h][0]), 'md5': h})
        else:
            candidates.append({'src': rel_old(p), 'md5': h, 'source_group': 'gsdanmu', 'orig_ts': os.path.splitext(os.path.basename(p))[0]})

    # 素材：唯一内容保留一份（优先早日期目录 -> 非(1)文件名 -> 浅层路径）
    def pref_key(paths):
        def k(p):
            r = rel_old(p)
            fp = r.split('/')
            dated = {'0808': 0, '0811': 1, '0820': 2, '0927': 3}
            top = dated.get(fp[1], 9) if len(fp) > 2 else 9
            return (top, '(1)' in os.path.basename(p), len(r), r)
        return sorted(paths, key=k)

    for h, paths in m_by_md5.items():
        paths_sorted = pref_key(paths)
        keep = paths_sorted[0]
        if h in ps:
            # 与已整理的 Pixel Studio 完全相同
            for p in paths_sorted:
                deletions.append({'path': rel_old(p), 'reason': 'duplicate_of_pixel_studio', 'keep': ps[h][0], 'md5': h})
            continue
        for p in paths_sorted[1:]:
            deletions.append({'path': rel_old(p), 'reason': 'duplicate', 'keep': rel_old(keep), 'md5': h})
        r = rel_old(keep)
        parts = r.split('/')
        is_img = os.path.splitext(keep)[1].lower() in IMG_EXT
        if is_img and parts[1] in ('0808', '0811', '0820', '0927', 'fireAtker'):
            candidates.append({'src': r, 'md5': h, 'source_group': '素材/' + parts[1], 'orig_ts': os.path.splitext(os.path.basename(keep))[0]})
        elif is_img and parts[1] == 'other' and '屏保' not in parts:
            candidates.append({'src': r, 'md5': h, 'source_group': '素材/other', 'orig_ts': os.path.splitext(os.path.basename(keep))[0]})
        else:
            keep_as_is.append(r)

    # 分类段: dated 单图 -> fireAtker -> other；gsdanmu root 独有 -> 单独段
    order = {'素材/0808': 1, '素材/0811': 2, '素材/0820': 3, '素材/0927': 4, '素材/fireAtker': 5, '素材/other': 6, 'gsdanmu': 7}
    candidates.sort(key=lambda c: (order[c['source_group']], c['src']))
    gi = 0; mi = 0
    for c in candidates:
        if c['source_group'] == 'gsdanmu':
            gi += 1; c['id'] = f'G{gi:03d}'
        else:
            mi += 1; c['id'] = f'M{mi:03d}'
        c['ext'] = os.path.splitext(c['src'])[1].lower()
        c.update(info(os.path.join(OLD, c['src'].replace('/', os.sep))))

    # 原样保留：gsdanmu 项目资源 sc/（全部 585 文件） + 素材 屏保截图 / 音频 / 空壳目录
    sc_info = []
    for p in g_sc:
        r = rel_old(p)
        sub = r.split('素材传输/sc/', 1)[-1]
        sc_info.append({'src': r, 'rel': 'gsdanmu/' + sub, 'md5': md5(p), 'size': os.path.getsize(p)})

    # 素材的非候选保留文件（屏保截图 / mp3）
    kept_m = [rel_old(p) for p in m_all if not any(os.path.relpath(p, OLD).replace(os.sep, '/') == c['src'] for c in candidates)
              and not any(os.path.relpath(p, OLD).replace(os.sep, '/') == d['path'] for d in deletions)]
    # gsdanmu 非候选保留（sc 已单列）
    kept_g = [rel_old(p) for p in g_root if not any(os.path.relpath(p, OLD).replace(os.sep, '/') == c['src'] for c in candidates)
              and not any(os.path.relpath(p, OLD).replace(os.sep, '/') == d['path'] for d in deletions)]

    out = {
        'candidates': candidates,
        'deletions': deletions,
        'keep_project': {'gsdanmu_sc': sc_info, 'other_files': kept_m + kept_g},
    }
    with open(os.path.join(OUT, 'ingest_inventory.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print('candidates:', len(candidates), ' (', collections.Counter(c['source_group'] for c in candidates), ')')
    print('deletions:', len(deletions), collections.Counter(d['reason'] for d in deletions))
    print('gsdanmu sc files:', len(sc_info))
    print('other keep files:', kept_m + kept_g)


if __name__ == '__main__':
    main()
