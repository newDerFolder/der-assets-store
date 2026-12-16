# -*- coding: utf-8 -*-
"""生成可在浏览器打开的预览 HTML：按新分类展示 缩略图 + 旧路径 -> 新文件名"""
import os, json, html, collections
from PIL import Image, ImageDraw
from config import BASE, OUT

ASSET_REL = os.path.relpath(BASE, OUT).replace(os.sep, '/')
THUMB_DIR = os.path.join(OUT, 'thumbs')
os.makedirs(THUMB_DIR, exist_ok=True)

rows = json.load(open(os.path.join(OUT, 'mapping_preview.json'), encoding='utf-8'))
CAT_ORDER = ['角色', '武器装备', '杂项道具', '植物或建筑', '特效或子弹', '界面']
CAT_COLOR = {'角色': '#4a7', '武器装备': '#c55', '杂项道具': '#c92', '植物或建筑': '#2a5', '特效或子弹': '#a5c', '界面': '#48c'}

def make_checker(size, sq=8):
    c = Image.new('RGB', (size, size), (242, 242, 242))
    d = ImageDraw.Draw(c)
    for y in range(0, size, sq):
        for x in range(0, size, sq):
            if ((x // sq) + (y // sq)) % 2 == 0:
                d.rectangle([x, y, x + sq - 1, y + sq - 1], fill=(222, 222, 222))
    return c

CHECKER = make_checker(112)
BOX = 112

def make_thumb(o):
    dst = os.path.join(THUMB_DIR, o['id'] + '.png')
    if os.path.exists(dst):
        return
    p = os.path.join(BASE, o['old_rel'].replace('/', os.sep))
    try:
        im = Image.open(p); im.seek(0); im = im.convert('RGBA')
        bb = im.getchannel('A').getbbox()
        if bb:
            im = im.crop((max(0, bb[0]-1), max(0, bb[1]-1), min(im.width, bb[2]+1), min(im.height, bb[3]+1)))
        w, h = im.size
        if w == 0 or h == 0:
            raise ValueError('empty')
        sc = min(BOX / w, BOX / h)
        tw, th = max(1, int(round(w * sc))), max(1, int(round(h * sc)))
        im = im.resize((tw, th), Image.NEAREST if sc >= 1 else Image.LANCZOS)
        canvas = CHECKER.copy().convert('RGBA')
        canvas.alpha_composite(im, ((BOX - tw)//2, (BOX - th)//2))
        canvas.convert('RGB').save(dst)
    except Exception as e:
        print('thumb err', o['id'], e)
        c = Image.new('RGB', (BOX, BOX), (255, 230, 230)); ImageDraw.Draw(c).text((10, 50), 'ERR', fill=(200, 0, 0)); c.save(dst)

for o in rows:
    make_thumb(o)

def card(o):
    conf_cls = 'conf-' + o['conf']
    badge = {'high': '', 'medium': '<span class="b med">?</span>', 'low': '<span class="b low">!</span>'}[o['conf']]
    desc = html.escape(o['desc'])
    newrel = html.escape(o['cat'] + '/' + o['new_fn'])
    newrel_raw = html.escape(o['new_rel'])
    oldrel = html.escape(o['old_rel'])
    changed = o['old_rel'] != o['new_rel']
    return f'''<div class="card {conf_cls}" data-s="{html.escape((o['new_fn'] + ' ' + o['old_rel'] + ' ' + o['desc']).lower())}">
<div class="th"><img loading="lazy" src="thumbs/{o['id']}.png" width="112" height="112" alt=""></div>
<div class="nm" title="{desc}">{html.escape(o['new_fn'])}{badge}</div>
<div class="old" title="{oldrel}">{'↪ ' if changed else ''}{oldrel}</div>
<div class="meta">{o['width']}×{o['height']}{' · GIF'+str(o['n_frames']) if o['is_animated'] else ''} · {o['id']}</div>
<div class="desc">{desc}</div>
<a class="orig" href="{ASSET_REL}/{newrel_raw}" target="_blank">原图</a>
</div>'''

by = collections.defaultdict(list)
for o in rows:
    by[o['cat']].append(o)

stats = {c: len(by[c]) for c in CAT_ORDER}
parts = []
parts.append('''<!doctype html><html lang="zh"><head><meta charset="utf-8">
<title>Pixel Studio 素材整理预览</title>
<style>
body{font-family:"Microsoft YaHei",system-ui,sans-serif;margin:0;background:#f5f6f8;color:#222}
header{padding:18px 24px;background:#1e2433;color:#fff}
header h1{margin:0 0 6px;font-size:20px}
header p{margin:0;color:#aab;font-size:13px}
.controls{position:sticky;top:0;z-index:9;background:#fff;border-bottom:1px solid #ddd;padding:10px 24px;display:flex;gap:14px;align-items:center;flex-wrap:wrap}
.controls input{padding:6px 10px;width:320px;font-size:14px;border:1px solid #bbb;border-radius:6px}
.sum{display:flex;gap:10px;flex-wrap:wrap;font-size:13px}
.sum a{padding:3px 10px;border-radius:12px;color:#fff;text-decoration:none}
details{margin:16px 24px;background:#fff;border-radius:10px;box-shadow:0 1px 3px rgba(0,0,0,.08);overflow:hidden}
summary{cursor:pointer;padding:12px 16px;font-weight:700;font-size:16px;border-left:6px solid #888}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(168px,1fr));gap:10px;padding:12px 16px 18px}
.card{background:#fafafa;border:1px solid #e3e3e3;border-radius:8px;padding:8px;font-size:12px;position:relative}
.card.conf-low{border-color:#e44;background:#fff6f6}
.card.conf-medium{border-color:#e9b44c}
.th{text-align:center;background:#fff;border-radius:6px;overflow:hidden}
.th img{display:block;margin:0 auto}
.nm{font-weight:700;font-size:12.5px;margin-top:5px;word-break:break-all;line-height:1.35;color:#113}
.old{color:#777;font-size:11px;word-break:break-all;margin-top:2px;line-height:1.3}
.meta{color:#999;font-size:10.5px;margin-top:2px}
.desc{color:#446;font-size:11px;margin-top:3px;line-height:1.3}
.b{display:inline-block;margin-left:4px;padding:0 4px;border-radius:6px;font-size:10px;color:#fff}
.b.med{background:#e9a23b}.b.low{background:#e44}
a.orig{display:inline-block;margin-top:4px;font-size:11px;color:#48c;text-decoration:none}
.hidden{display:none!important}
</style></head><body>
<header><h1>Pixel Studio 素材整理预览（共 %d 张）</h1>
<p>按新分类分组 · 卡片显示：新文件名（粗体）/ 旧路径（灰）/ 尺寸 / 描述 · 红框=低置信度，黄框=中置信度 · 点“原图”可看原图</p></header>
<div class="controls"><input id="q" placeholder="搜索：新名 / 旧名 / 描述...">
<div class="sum">''' % len(rows))

for c in CAT_ORDER:
    parts.append(f'<a href="#cat-{CAT_ORDER.index(c)}" style="background:{CAT_COLOR[c]}">{c} {stats[c]}</a>')
parts.append('</div></div>')

for i, c in enumerate(CAT_ORDER):
    lst = sorted(by[c], key=lambda o: o['new_fn'].lower())
    parts.append(f'<details open id="cat-{i}" style="--c:{CAT_COLOR[c]}"><summary style="border-left-color:{CAT_COLOR[c]}">{c}（{len(lst)}）</summary><div class="grid">')
    parts.extend(card(o) for o in lst)
    parts.append('</div></details>')

parts.append('''<script>
const q=document.getElementById('q');
q.addEventListener('input',()=>{const v=q.value.trim().toLowerCase();
document.querySelectorAll('.card').forEach(el=>{el.classList.toggle('hidden', v && !el.dataset.s.includes(v));});});
</script></body></html>''')

open(os.path.join(OUT, '预览.html'), 'w', encoding='utf-8').write('\n'.join(parts))
print('preview written', len(rows), stats)
