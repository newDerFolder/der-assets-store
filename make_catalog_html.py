# -*- coding: utf-8 -*-
"""生成 分类总览.html：合并 Pixel Studio 原 2177 张 + 新增收纳 86 张 + 游戏资源归类的 197 张 + 音频 43 个（14 + gsdanmu 29），链接指向 assets/"""
import os, json, html, collections, re, datetime
from PIL import Image, ImageDraw
from config import BASE, OUT

ASSET_REL = os.path.relpath(BASE, OUT).replace(os.sep, '/')
THUMB_DIR = os.path.join(OUT, 'thumbs')
os.makedirs(THUMB_DIR, exist_ok=True)

CAT_ORDER = ['角色', '武器装备', '杂项道具', '植物或建筑', '特效或子弹', '界面', '音频']
CAT_COLOR = {'角色': '#4a7', '武器装备': '#c55', '杂项道具': '#c92', '植物或建筑': '#2a5', '特效或子弹': '#a5c', '界面': '#48c', '音频': '#16a085'}

rows = json.load(open(os.path.join(OUT, 'mapping_final.json'), encoding='utf-8'))
for o in rows:
    o['origin'] = 'Pixel Studio'
new_entries = json.load(open(os.path.join(OUT, 'ingest_mapping.json'), encoding='utf-8'))['new_entries']
for o in new_entries:
    o['origin'] = o.get('source_group', '')
audio_path = os.path.join(OUT, 'audio_mapping.json')
audio_entries = []
if os.path.exists(audio_path):
    audio_entries = json.load(open(audio_path, encoding='utf-8'))['new_entries']
    for o in audio_entries:
        o['origin'] = o.get('source_group', '')
        o['is_audio'] = True

# 游戏资源（gsdanmu）唯一内容：已归入六大分类的 197 张图片（gs_mapping.json）
gs_path = os.path.join(OUT, 'gs_mapping.json')
gs_entries = []
if os.path.exists(gs_path):
    gs_entries = json.load(open(gs_path, encoding='utf-8'))['new_entries']
    for o in gs_entries:
        o['origin'] = o.get('source_group', '')

rows = rows + new_entries + audio_entries + gs_entries


def is_audio(o):
    return bool(o.get('is_audio')) or o['cat'] == '音频'


n_img = sum(1 for o in rows if not is_audio(o))
n_aud = sum(1 for o in rows if is_audio(o))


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
    p = os.path.join(BASE, o['new_rel'].replace('/', os.sep))
    if o['new_rel'].lower().endswith('.svg'):
        canvas = CHECKER.copy().convert('RGBA')
        d = ImageDraw.Draw(canvas)
        d.text((BOX // 2 - 12, BOX // 2 - 6), 'SVG', fill=(90, 90, 120))
        canvas.convert('RGB').save(dst)
        return
    try:
        im = Image.open(p); im.seek(0); im = im.convert('RGBA')
        bb = im.getchannel('A').getbbox()
        if bb:
            im = im.crop((max(0, bb[0] - 1), max(0, bb[1] - 1), min(im.width, bb[2] + 1), min(im.height, bb[3] + 1)))
        w, h = im.size
        if w == 0 or h == 0:
            raise ValueError('empty')
        sc = min(BOX / w, BOX / h)
        tw, th = max(1, int(round(w * sc))), max(1, int(round(h * sc)))
        im = im.resize((tw, th), Image.NEAREST if sc >= 1 else Image.LANCZOS)
        canvas = CHECKER.copy().convert('RGBA')
        canvas.alpha_composite(im, ((BOX - tw) // 2, (BOX - th) // 2))
        canvas.convert('RGB').save(dst)
    except Exception as e:
        print('thumb err', o['id'], e)
        c = Image.new('RGB', (BOX, BOX), (255, 230, 230)); ImageDraw.Draw(c).text((10, 50), 'ERR', fill=(200, 0, 0)); c.save(dst)


for o in rows:
    if not is_audio(o):
        make_thumb(o)


FOLDER_LABEL = {'ROOT': '根目录'}


def source_text(o):
    """来源说明：Pixel Studio 原目录 / 素材 子目录 / gsdanmu 根目录"""
    if o.get('origin') == 'Pixel Studio':
        f = o.get('old_folder', '')
        return 'Pixel Studio · 原目录：' + FOLDER_LABEL.get(f, f)
    sg = o.get('origin', '')
    if sg == 'gsdanmu':
        return 'gsdanmu · 根目录散图'
    if sg == '素材':
        return '素材 · 根目录'
    if sg:
        return sg.replace('/', ' · ')
    return '未知'


def human_size(n):
    if n is None:
        return ''
    if n < 1024:
        return f'{n} B'
    if n < 1024 * 1024:
        return f'{n / 1024:.0f} KB'
    return f'{n / 1024 / 1024:.2f} MB'


def acard(o):
    desc = html.escape(o['desc'])
    newrel_raw = html.escape(o['new_rel'])
    oldrel = html.escape(o['old_rel'])
    origin = html.escape(o.get('origin', ''))
    date = o.get('date_guess') or ''
    src = source_text(o)
    search = (o['new_fn'] + ' ' + o['old_rel'] + ' ' + o['desc'] + ' ' + origin + ' ' + date + ' ' + src + ' 音频 mp3').lower()
    date_html = f'<div class="meta dt" title="推测日期（文件修改时间）">时间：{html.escape(date)}</div>' if date else '<div class="meta dt">时间：—</div>'
    return f'''<div class="card conf-high audio" data-s="{html.escape(search)}">
<div class="th aud">🎵</div>
<div class="nm" title="{desc}">{html.escape(o['new_fn'])}</div>
<div class="old" title="{oldrel}">{oldrel}</div>
<div class="meta">mp3 · {human_size(o.get('size_bytes'))} · {o['id']}</div>
{date_html}
<div class="meta src" title="{html.escape(src)}">来源：{html.escape(src)}</div>
<div class="desc">{desc}</div>
<audio controls preload="none" src="{ASSET_REL}/{newrel_raw}"></audio>
<a class="orig" href="{ASSET_REL}/{newrel_raw}" target="_blank">打开音频</a>
</div>'''


def card(o):
    conf_cls = 'conf-' + o['conf']
    badge = {'high': '', 'medium': '<span class="b med">?</span>', 'low': '<span class="b low">!</span>'}[o['conf']]
    desc = html.escape(o['desc'])
    newrel_raw = html.escape(o['new_rel'])
    oldrel = html.escape(o['old_rel'])
    changed = o['old_rel'] != o['new_rel']
    origin = html.escape(o.get('origin', ''))
    date = o.get('date_guess') or ''
    src = source_text(o)
    search = (o['new_fn'] + ' ' + o['old_rel'] + ' ' + o['desc'] + ' ' + origin + ' ' + date + ' ' + src).lower()
    date_html = f'<div class="meta dt" title="推测日期（来自原文件名时间戳或文件修改时间）">时间：{html.escape(date)}</div>' if date else '<div class="meta dt">时间：—</div>'
    dims = f"{o['width']}×{o['height']}" if o.get('width') else human_size(o.get('size_bytes'))
    return f'''<div class="card {conf_cls}" data-s="{html.escape(search)}">
<div class="th"><img loading="lazy" src="thumbs/{o['id']}.png" width="112" height="112" alt=""></div>
<div class="nm" title="{desc}">{html.escape(o['new_fn'])}{badge}</div>
<div class="old" title="{oldrel}">{'↪ ' if changed else ''}{oldrel}</div>
<div class="meta">{dims}{' · GIF' + str(o['n_frames']) if o.get('is_animated') else ''} · {o['id']}</div>
{date_html}
<div class="meta src" title="{html.escape(src)}">来源：{html.escape(src)}</div>
<div class="desc">{desc}</div>
<a class="orig" href="{ASSET_REL}/{newrel_raw}" target="_blank">原图</a>
</div>'''


by = collections.defaultdict(list)
for o in rows:
    by[o['cat']].append(o)

stats = {c: len(by[c]) for c in CAT_ORDER}
n_img = sum(1 for o in rows if not is_audio(o))
total = len(rows)
parts = []
parts.append('''<!doctype html><html lang="zh"><head><meta charset="utf-8">
<title>素材分类总览</title>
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
.grid.aud{grid-template-columns:repeat(auto-fill,minmax(260px,1fr))}
.card{background:#fafafa;border:1px solid #e3e3e3;border-radius:8px;padding:8px;font-size:12px;position:relative}
.card.conf-low{border-color:#e44;background:#fff6f6}
.card.conf-medium{border-color:#e9b44c}
.card.audio audio{width:100%%;height:34px;margin-top:6px;display:block}
.th{text-align:center;background:#fff;border-radius:6px;overflow:hidden}
.th img{display:block;margin:0 auto}
.th.aud{font-size:34px;line-height:112px;height:112px;background:#eef7f5;color:#16a085}
.nm{font-weight:700;font-size:12.5px;margin-top:5px;word-break:break-all;line-height:1.35;color:#113}
.old{color:#777;font-size:11px;word-break:break-all;margin-top:2px;line-height:1.3}
.meta{color:#999;font-size:10.5px;margin-top:2px}
.meta.dt{color:#567;margin-top:3px}
.meta.src{color:#567}
.desc{color:#446;font-size:11px;margin-top:3px;line-height:1.3}
.b{display:inline-block;margin-left:4px;padding:0 4px;border-radius:6px;font-size:10px;color:#fff}
.b.med{background:#e9a23b}.b.low{background:#e44}
a.orig{display:inline-block;margin-top:4px;font-size:11px;color:#48c;text-decoration:none}
.hidden{display:none!important}
</style></head><body>
<header><h1>素材分类总览（共 %d 个素材：%d 张图片 + %d 个音频）</h1>
<p>按分类分组 · 卡片显示：新文件名（粗体）/ 原路径（灰）/ 尺寸 / 时间（推测日期）/ 来源（原目录或项目）/ 描述 · 红框=低置信度，黄框=中置信度 · 点“原图”可看 assets/ 内原图 · 音频分类可直接在页面内试听 · gsDanmu 游戏资源的唯一内容已去重归类到六大分类与音频（197 图 + 29 音频，可搜索“gsDanmu”或来源目录查看）</p></header>
<div class="controls"><input id="q" placeholder="搜索：新名 / 原路径 / 描述 / 来源 / 时间（如 2025-08）/ 音频...">
<div class="sum">''' % (total, n_img, n_aud))

for c in CAT_ORDER:
    parts.append(f'<a href="#cat-{CAT_ORDER.index(c)}" style="background:{CAT_COLOR[c]}">{c} {stats[c]}</a>')
parts.append('</div></div>')

for i, c in enumerate(CAT_ORDER):
    lst = sorted(by[c], key=lambda o: o['new_fn'].lower())
    if c == '音频':
        parts.append(f'<details open id="cat-{i}" style="--c:{CAT_COLOR[c]}"><summary style="border-left-color:{CAT_COLOR[c]}">{c}（{len(lst)}）</summary><div class="grid aud">')
        parts.extend(acard(o) for o in lst)
    else:
        parts.append(f'<details open id="cat-{i}" style="--c:{CAT_COLOR[c]}"><summary style="border-left-color:{CAT_COLOR[c]}">{c}（{len(lst)}）</summary><div class="grid">')
        parts.extend(acard(o) if is_audio(o) else card(o) for o in lst)
    parts.append('</div></details>')

parts.append('''<script>
const q=document.getElementById('q');
q.addEventListener('input',()=>{const v=q.value.trim().toLowerCase();
document.querySelectorAll('.card').forEach(el=>{el.classList.toggle('hidden', v && !el.dataset.s.includes(v));});});
</script></body></html>''')

open(os.path.join(OUT, '分类总览.html'), 'w', encoding='utf-8').write('\n'.join(parts))
print('catalog written', total, stats)
