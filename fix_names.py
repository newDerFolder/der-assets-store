# -*- coding: utf-8 -*-
"""对 mapping_preview.json 做人名级修整（帧后缀/冲突/空白图/重名变体），输出最终映射"""
import json, os, re, csv, collections

OUT = r"C:\asset\old\_ps_organize"
PREFIX = {'角色': '角色', '武器装备': '武器', '杂项道具': '道具', '植物或建筑': '植物建筑', '特效或子弹': '特效', '界面': '界面'}

m = json.load(open(os.path.join(OUT, 'mapping_preview.json'), encoding='utf-8'))
byid = {x['id']: x for x in m}

# 1) 通用清理
for x in m:
    v = x.get('variant', '')
    if x.get('seq') and re.search(r'_\d+$', v):
        x['variant'] = re.sub(r'_\d+$', '', v)
    if re.match(r'^(第?\s*\d+\s*帧|帧\s*\d+|首帧)$', x.get('variant', '')):
        x['variant'] = ''

# 2) 人工修正（重名冲突组 / 空白图 / 近重复变体）
OV = {
    # 爱心_红色 ×3
    'R045': {'variant': '小尺寸'},
    'UI494': {'variant': '白色描边'},
    # 黑色方块 ×4
    'R228': {'variant': '大尺寸'},
    'UI488': {'variant': '深棕黑'},
    # 白色底板_纯白 ×2
    'UI455': {'variant': '大号'},
    # 猎枪_棕色 ×2
    'WP121': {'variant': '长管'},
    # 感叹号_红色 ×2
    'UI495': {'variant': '带描边'},
    # 木棒 ×3：WP096 实为方块头木槌
    'WP096': {'name': '木槌', 'variant': '棕色'},
    # 灰色机器人 ×2
    'CH243': {'variant': '方眼'},
    # 空白透明图 ×5（完全透明无内容，统一编号，可考虑删除）
    'UI002': {'name': '空白透明图', 'variant': '', 'seq': '01'},
    'UI481': {'name': '空白透明图', 'variant': '', 'seq': '02'},
    'UI482': {'name': '空白透明图', 'variant': '', 'seq': '03'},
    'UI546': {'name': '空白透明图', 'variant': '', 'seq': '04'},
    'WP100': {'name': '空白透明图', 'variant': '', 'seq': '05'},
    # 武器图标_步枪 ×4
    'UI044': {'variant': '棕木银身', 'seq': ''},
    'UI047': {'variant': '深灰弯匣', 'seq': ''},
    'UI079': {'variant': '深灰长匣', 'seq': ''},
    'UI085': {'variant': '深灰带镜', 'seq': ''},
    # 武器卡片_冲锋枪 ×4
    'UI112': {'variant': '灰色', 'seq': '01'},
    'UI142': {'variant': '灰色', 'seq': '02'},
    'UI152': {'variant': '灰色', 'seq': '03'},
    # 卡片_条纹上衣_蓝白 ×2
    'UI154': {'variant': '蓝白', 'seq': '01'},
    'UI155': {'variant': '蓝白', 'seq': '02'},
    # 白色竖条 ×2
    'UI203': {'variant': '渐变'},
    'UI375': {'variant': '纯白'},
    # 白色面板_绿色边框 ×2
    'R199': {'variant': '青绿边框'},
    'UI557': {'variant': '深绿边框'},
}
for iid, ov in OV.items():
    byid[iid].update(ov)

# 3) 重建文件名
for x in m:
    parts = [PREFIX[x['cat']], x['name']]
    if x.get('variant'):
        parts.append(x['variant'])
    if x.get('seq'):
        parts.append(x['seq'])
    x['new_fn'] = '_'.join(parts) + x['ext']
    x['new_rel'] = x['cat'] + '/' + x['new_fn']

# 4) 冲突检查（Windows 大小写不敏感）
groups = collections.defaultdict(list)
for x in m:
    groups[(x['cat'], x['new_fn'].lower())].append(x)
conf = [(k, v) for k, v in groups.items() if len(v) > 1]
print('remaining conflicts:', len(conf))
for k, v in conf:
    print('  ', k, [x['id'] for x in v])
    for i, x in enumerate(v[1:], start=2):
        base, ext = os.path.splitext(x['new_fn'])
        x['new_fn'] = base + f'_{i}' + ext
        x['new_rel'] = x['cat'] + '/' + x['new_fn']
        print('    -> fallback', x['id'], x['new_fn'])

# 5) 最终校验
errs = []
for x in m:
    if not re.match(r'^[^<>:"/\\|?*\x00-\x1f]+$', x['new_fn']):
        errs.append(('badchar', x['id'], x['new_fn']))
    if len(x['new_fn']) > 70:
        errs.append(('long', x['id'], x['new_fn']))
    if not x['new_fn'].startswith(PREFIX[x['cat']] + '_'):
        errs.append(('prefix', x['id'], x['new_fn']))
seen = set()
for x in m:
    k = x['new_rel'].lower()
    if k in seen: errs.append(('dup', x['id'], x['new_rel']))
    seen.add(k)
print('final errors:', errs[:10], 'count', len(errs))

# 6) 写最终映射
json.dump(m, open(os.path.join(OUT, 'mapping_final.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
cols = ['id', 'old_rel', 'new_rel', 'cat', 'new_fn', 'name', 'variant', 'seq', 'conf', 'desc', 'tags',
        'old_folder', 'old_filename', 'name_kind', 'hint', 'width', 'height', 'is_animated', 'n_frames', 'size_bytes', 'date_guess', 'md5']
with open(os.path.join(OUT, '整理映射表.csv'), 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.DictWriter(f, fieldnames=cols, extrasaction='ignore')
    w.writeheader(); w.writerows(m)

st = {
    'total': len(m),
    'by_cat': dict(collections.Counter(x['cat'] for x in m)),
    'conf': dict(collections.Counter(x['conf'] for x in m)),
    'moved': sum(1 for x in m if x['old_rel'] != x['new_rel']),
    'from_root': sum(1 for x in m if x['old_folder'] == 'ROOT'),
    'cross_cat': sum(1 for x in m if x['old_folder'] != x['cat']),
    'renamed': sum(1 for x in m if x['old_filename'] != x['new_fn']),
    'seq_items': sum(1 for x in m if x.get('seq')),
}
print(json.dumps(st, ensure_ascii=False, indent=1))
