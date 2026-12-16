# -*- coding: utf-8 -*-
"""合并分类结果 -> 规范化命名 -> 冲突处理 -> 生成映射预览 CSV / 统计 / HTML 预览"""
import os, json, re, csv, collections, html

BASE = r"C:\asset\old\Pixel Studio"
OUT = r"C:\asset\old\_ps_organize"
CLS = os.path.join(OUT, 'classify')

CATS = ['角色', '武器装备', '杂项道具', '植物或建筑', '特效或子弹', '界面']
PREFIX = {
    '角色': '角色',
    '武器装备': '武器',
    '杂项道具': '道具',
    '植物或建筑': '植物建筑',
    '特效或子弹': '特效',
    '界面': '界面',
}
CAT_ALIAS = {
    '角色': '角色', '人物': '角色', '怪物': '角色', '生物': '角色',
    '武器装备': '武器装备', '武器': '武器装备', '装备': '武器装备', '防具': '武器装备',
    '杂项道具': '杂项道具', '道具': '杂项道具', '物品': '杂项道具',
    '植物或建筑': '植物或建筑', '植物建筑': '植物或建筑', '植物': '植物或建筑', '建筑': '植物或建筑', '场景': '植物或建筑',
    '特效或子弹': '特效或子弹', '特效': '特效或子弹', '子弹': '特效或子弹',
    '界面': '界面', 'UI': '界面', 'ui': '界面',
}
BAD_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')

def clean_name(s, maxlen=36):
    s = (s or '').strip()
    s = BAD_CHARS.sub('', s)
    s = s.strip(' ._')
    s = re.sub(r'\s+', '_', s)
    s = re.sub(r'_+', '_', s)
    s = s.replace('（', '(').replace('）', ')').replace('，', '_').replace(',', '_')
    s = s.strip('._')
    if len(s) > maxlen:
        s = s[:maxlen].rstrip('._')
    return s

def main():
    rows = json.load(open(os.path.join(OUT, 'manifest.json'), encoding='utf-8'))
    by_id = {r['id']: r for r in rows}
    order = json.load(open(os.path.join(OUT, 'id_order.json'), encoding='utf-8'))
    order_idx = {k: i for i, k in enumerate(order)}
    hints = json.load(open(os.path.join(OUT, 'name_hints.json'), encoding='utf-8'))

    items = {}
    problems = []
    for fn in sorted(os.listdir(CLS)):
        if not fn.endswith('.json'):
            continue
        try:
            arr = json.load(open(os.path.join(CLS, fn), encoding='utf-8'))
        except Exception as e:
            problems.append(f'{fn}: JSON parse error {e}')
            continue
        for it in arr:
            iid = it.get('id')
            if iid in items:
                problems.append(f'duplicate id {iid} in {fn}')
            items[iid] = it

    missing = [r['id'] for r in rows if r['id'] not in items]
    extra = [k for k in items if k not in by_id]
    if missing: problems.append(f'MISSING {len(missing)}: {missing[:30]}')
    if extra: problems.append(f'EXTRA {len(extra)}: {extra[:30]}')

    # normalize each classification
    for iid, it in items.items():
        r = by_id.get(iid)
        if not r:
            continue
        cat = CAT_ALIAS.get(str(it.get('cat', '')).strip(), None)
        if cat is None:
            # try contains
            raw = str(it.get('cat', '')).strip()
            cat = next((c for c in CATS if c in raw), '杂项道具')
            problems.append(f'{iid} invalid cat "{raw}" -> {cat}')
        it['cat'] = cat
        it['name'] = clean_name(it.get('name', '')) or '未命名'
        it['variant'] = clean_name(it.get('variant', ''))
        seq = str(it.get('seq', '') or '').strip()
        m = re.match(r'^(\d+)$', seq)
        if m:
            seq = m.group(1).zfill(2)
        elif seq and seq not in ('', 'none', 'None'):
            problems.append(f'{iid} odd seq "{seq}" -> cleared')
            seq = ''
        it['seq'] = seq
        it['desc'] = str(it.get('desc', '')).strip()
        tags = it.get('tags') or []
        if isinstance(tags, str):
            tags = [t for t in re.split(r'[,，、\s]+', tags) if t]
        it['tags'] = tags
        conf = str(it.get('conf', 'medium')).strip().lower()
        if conf not in ('high', 'medium', 'low'):
            conf = 'medium'
        it['conf'] = conf

    # build new names
    out = []
    for r in rows:
        it = items.get(r['id'], {})
        cat = it.get('cat', '杂项道具')
        name = clean_name(it.get('name', ''))
        # strip leading category prefix if agent included it
        for p in ('角色_', '角色', '武器_', '武器', '道具_', '道具', '特效_', '特效', '界面_', '界面', '植物建筑_', '植物建筑'):
            if name.startswith(p + '_'):
                name = name[len(p) + 1:]
            elif name == p:
                name = ''
        if not name:
            name = clean_name(hints.get(r['id'], '')) or '未命名'
        variant = it.get('variant', '')
        if variant and variant == name:
            variant = ''
        # avoid duplicate variant tokens
        if variant and variant in name.split('_'):
            # keep variant only if meaningful; drop repeated
            variant = ''
        seq = it.get('seq', '')
        pref = PREFIX[cat]
        parts = [pref, name]
        if variant:
            parts.append(variant)
        if seq:
            parts.append(seq)
        newname = '_'.join(parts)
        new_fn = newname + r['ext']
        out.append({
            'id': r['id'], 'cat': cat, 'name': name, 'variant': variant, 'seq': seq,
            'desc': it.get('desc', ''), 'tags': '|'.join(it.get('tags', [])), 'conf': it.get('conf', 'medium'),
            'old_rel': (r['rel_dir'] + '/' + r['filename']) if r['rel_dir'] else r['filename'],
            'old_folder': r['folder'], 'old_filename': r['filename'],
            'ext': r['ext'], 'new_fn': new_fn,
            'name_kind': r['name_kind'], 'hint': hints.get(r['id'], ''),
            'md5': r['md5'], 'width': r['width'], 'height': r['height'],
            'is_animated': r['is_animated'], 'n_frames': r['n_frames'],
            'size_bytes': r['size_bytes'], 'date_guess': r['date_guess'],
        })

    # conflict resolution within each target folder (case-insensitive)
    groups = collections.defaultdict(list)
    for o in out:
        groups[(o['cat'], o['new_fn'].lower())].append(o)
    for (cat, low), lst in groups.items():
        if len(lst) == 1:
            continue
        # if md5 identical -> mark duplicates
        for i, o in enumerate(lst):
            if i == 0:
                continue
            md5_first = lst[0]['md5']
            base, ext = os.path.splitext(o['new_fn'])
            if o['md5'] == md5_first:
                o['new_fn'] = base + '_副本' + ext
                o['dup_of'] = lst[0]['id']
            else:
                o['new_fn'] = base + f'_{i+1}' + ext
            o['conflict'] = True
    # second pass in case suffix collides again
    seen = set()
    for o in out:
        key = (o['cat'], o['new_fn'].lower())
        n = 2
        orig = o['new_fn']
        while key in seen:
            base, ext = os.path.splitext(orig)
            o['new_fn'] = f'{base}_{n}{ext}'
            key = (o['cat'], o['new_fn'].lower())
            n += 1
        seen.add(key)
        o['new_rel'] = o['cat'] + '/' + o['new_fn']
        o['new_path'] = os.path.join(BASE, o['cat'], o['new_fn'])
        o['old_path'] = os.path.join(BASE, o['old_rel'].replace('/', os.sep))

    cols = ['id', 'old_rel', 'new_rel', 'cat', 'name', 'variant', 'seq', 'conf', 'desc', 'tags',
            'old_folder', 'old_filename', 'name_kind', 'hint', 'ext', 'width', 'height',
            'is_animated', 'n_frames', 'size_bytes', 'date_guess', 'md5']
    with open(os.path.join(OUT, 'mapping_preview.csv'), 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction='ignore')
        w.writeheader(); w.writerows(out)

    # stats
    stats = {}
    stats['total'] = len(out)
    stats['by_cat'] = collections.Counter(o['cat'] for o in out)
    stats['by_cat_old'] = collections.Counter(o['old_folder'] for o in out)
    stats['moved'] = sum(1 for o in out if o['old_rel'] != o['new_rel'])
    stats['moved_in'] = sum(1 for o in out if o['old_folder'] == 'ROOT')
    stats['cross_cat'] = sum(1 for o in out if o['old_folder'] != o['cat'])
    stats['renamed'] = sum(1 for o in out if o['old_filename'] != o['new_fn'])
    stats['conf'] = collections.Counter(o['conf'] for o in out)
    stats['conflicts'] = sum(1 for o in out if o.get('conflict'))
    stats['seq_items'] = sum(1 for o in out if o['seq'])
    stats['problems'] = problems
    print(json.dumps(stats, ensure_ascii=False, indent=1))

    json.dump(out, open(os.path.join(OUT, 'mapping_preview.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

if __name__ == '__main__':
    main()
