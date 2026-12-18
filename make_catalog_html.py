# -*- coding: utf-8 -*-
"""生成 index.html（素材分类总览 · 网页端入口）：
合并 Pixel Studio 原 2177 张 + 新增收纳 86 张 + 游戏资源归类的 197 张 + 音频 43 个，
内联搜索 / 分类 / 置信度 / 来源筛选 / 排序 / 大图预览 / 深浅主题 / 个人站点链接，链接指向 assets/"""
import os, json, html, collections
from PIL import Image, ImageDraw
from config import BASE, OUT

# ── 页面外部链接（改这里后重新运行本脚本即可更新 index.html）─────────────────
# (显示文字, 链接, 图标 key, 是否为主按钮)
SITE_LINKS = [
    ('个人主页', 'https://newderfolder.github.io', 'home', True),
    ('工作室', 'https://func-range.github.io', 'globe', False),
    ('GitHub', 'https://github.com/newDerFolder', 'github', False),
    ('邮箱', 'mailto:KLderMR@163.com', 'mail', False),
]
REPO_URL = 'https://github.com/newDerFolder/der-assets-store'
STUDIO_NAME = 'Func Range 工作室'
OWNER = 'NewDerFolder'

ICONS = {
    'home': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 11.5 12 4l9 7.5"/><path d="M5 10v10h5v-6h4v6h5V10"/></svg>',
    'globe': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M3 12h18"/><path d="M12 3c2.8 3.2 2.8 14.8 0 18c-2.8-3.2-2.8-14.8 0-18z"/></svg>',
    'github': '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M12 .5C5.7.5.5 5.7.5 12c0 5.1 3.3 9.4 7.9 10.9.6.1.8-.2.8-.6v-2c-3.2.7-3.9-1.5-3.9-1.5-.5-1.3-1.3-1.7-1.3-1.7-1-.7.1-.7.1-.7 1.2.1 1.8 1.2 1.8 1.2 1 1.8 2.8 1.3 3.5 1 .1-.8.4-1.3.7-1.6-2.6-.3-5.3-1.3-5.3-5.7 0-1.3.5-2.3 1.2-3.1-.1-.3-.5-1.5.1-3.1 0 0 1-.3 3.2 1.2a11.2 11.2 0 0 1 5.8 0c2.2-1.5 3.2-1.2 3.2-1.2.6 1.6.2 2.8.1 3.1.8.8 1.2 1.8 1.2 3.1 0 4.4-2.7 5.4-5.3 5.7.4.4.8 1.1.8 2.2v3.3c0 .3.2.7.8.6 4.6-1.5 7.9-5.8 7.9-10.9C23.5 5.7 18.3.5 12 .5z"/></svg>',
    'mail': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/></svg>',
    'search': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>',
}
FAVICON = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='14' fill='%232a3a63'/%3E%3Crect x='13' y='13' width='17' height='17' rx='3' fill='%234f7cff'/%3E%3Crect x='34' y='13' width='17' height='17' rx='3' fill='%237c5cff'/%3E%3Crect x='13' y='34' width='17' height='17' rx='3' fill='%23e9a23b'/%3E%3Crect x='34' y='34' width='17' height='17' rx='3' fill='%2334c58a'/%3E%3C/svg%3E"

esc = lambda s: html.escape(str(s), quote=True)

ASSET_REL = os.path.relpath(BASE, OUT).replace(os.sep, '/')
THUMB_DIR = os.path.join(OUT, 'thumbs')
os.makedirs(THUMB_DIR, exist_ok=True)

CAT_ORDER = ['角色', '武器装备', '杂项道具', '植物或建筑', '特效或子弹', '界面', '音频']
CAT_COLOR = {'角色': '#4a9d7c', '武器装备': '#cf5c56', '杂项道具': '#d08a2e', '植物或建筑': '#3a9a58', '特效或子弹': '#a565c9', '界面': '#4a7fd8', '音频': '#16a085'}
GRP_ORDER = ['Pixel Studio', 'gsDanmu', '素材', '原创音乐']
GRP_COLOR = {'Pixel Studio': '#5b7cfa', 'gsDanmu': '#e9a23b', '素材': '#34c58a', '原创音乐': '#c26bd8'}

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


def grp_of(o):
    """来源分组（用于来源筛选 / 顶部快速统计）"""
    origin = o.get('origin', '')
    if origin == 'Pixel Studio':
        return 'Pixel Studio'
    low = origin.lower()
    if low.startswith('gsdanmu'):
        return 'gsDanmu'
    if origin.startswith('音乐'):
        return '原创音乐'
    if origin.startswith('素材'):
        return '素材'
    return '其他'


def tags_text(o):
    t = o.get('tags')
    if isinstance(t, (list, tuple)):
        return ' '.join(str(x) for x in t)
    return str(t or '')


n_img = sum(1 for o in rows if not is_audio(o))
n_aud = sum(1 for o in rows if is_audio(o))
grp_counts = collections.Counter(grp_of(o) for o in rows)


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


def search_text(o, date, src, grp):
    parts = [o['new_fn'], o['old_rel'], o['desc'], o.get('origin', ''), date, src, tags_text(o), grp, o['cat']]
    return ' '.join(str(p) for p in parts if p).lower()


def acard(o):
    desc = esc(o['desc'])
    newrel_raw = esc(o['new_rel'])
    oldrel = esc(o['old_rel'])
    date = o.get('date_guess') or ''
    src = source_text(o)
    grp = grp_of(o)
    conf = o.get('conf') or 'high'
    search = search_text(o, date, src, grp)
    date_html = f'<div class="meta dt" title="推测日期（文件修改时间）">时间：{esc(date)}</div>' if date else '<div class="meta dt">时间：—</div>'
    return f'''<article class="card audio conf-{conf}" data-cat="音频" data-conf="{conf}" data-grp="{esc(grp)}" data-name="{esc(o['new_fn'].lower())}" data-date="{esc(date)}" data-size="{int(o.get('size_bytes') or 0)}" data-s="{esc(search)}">
<div class="th aud" aria-hidden="true">♪</div>
<div class="nm" title="{desc}">{esc(o['new_fn'])}</div>
<div class="old" title="{oldrel}">{oldrel}</div>
<div class="meta">mp3 · {human_size(o.get('size_bytes'))} · {o['id']}</div>
{date_html}
<div class="meta src" title="{esc(src)}">来源：{esc(src)}</div>
<div class="desc" title="{desc}">{desc}</div>
<audio controls preload="none" src="{ASSET_REL}/{newrel_raw}"></audio>
<div class="actions"><a class="orig" href="{ASSET_REL}/{newrel_raw}" target="_blank" rel="noopener">打开音频 ↗</a></div>
</article>'''


def card(o):
    conf = o.get('conf') or 'high'
    badge = {'high': '', 'medium': '<span class="badge med" title="中置信度">?</span>', 'low': '<span class="badge low" title="低置信度">!</span>'}[conf]
    desc = esc(o['desc'])
    newrel_raw = esc(o['new_rel'])
    oldrel = esc(o['old_rel'])
    changed = o['old_rel'] != o['new_rel']
    date = o.get('date_guess') or ''
    src = source_text(o)
    grp = grp_of(o)
    search = search_text(o, date, src, grp)
    date_html = f'<div class="meta dt" title="推测日期（来自原文件名时间戳或文件修改时间）">时间：{esc(date)}</div>' if date else '<div class="meta dt">时间：—</div>'
    dims = f"{o['width']}×{o['height']}" if o.get('width') else human_size(o.get('size_bytes'))
    return f'''<article class="card conf-{conf}" data-cat="{esc(o['cat'])}" data-conf="{conf}" data-grp="{esc(grp)}" data-name="{esc(o['new_fn'].lower())}" data-date="{esc(date)}" data-size="{int(o.get('size_bytes') or 0)}" data-s="{esc(search)}">
<div class="th" title="点击放大预览"><img loading="lazy" decoding="async" src="thumbs/{o['id']}.png" width="112" height="112" alt="{esc(o['new_fn'])}">{badge}</div>
<div class="nm" title="{desc}">{esc(o['new_fn'])}</div>
<div class="old" title="{oldrel}">{'↪ ' if changed else ''}{oldrel}</div>
<div class="meta">{dims}{' · GIF' + str(o['n_frames']) if o.get('is_animated') else ''} · {o['id']}</div>
{date_html}
<div class="meta src" title="{esc(src)}">来源：{esc(src)}</div>
<div class="desc" title="{desc}">{desc}</div>
<div class="actions"><a class="orig" href="{ASSET_REL}/{newrel_raw}" target="_blank" rel="noopener">原图</a><button class="zoom" type="button" title="放大预览">预览</button></div>
</article>'''


by = collections.defaultdict(list)
for o in rows:
    by[o['cat']].append(o)

stats = {c: len(by[c]) for c in CAT_ORDER}
total = len(rows)

CSS = r'''
:root{
  --bg:#f2f5f9;--panel:#ffffff;--panel2:#f6f8fb;--card:#ffffff;--th:#f0f2f6;
  --text:#182030;--text2:#55617a;--muted:#8a94a8;
  --border:#e1e6ef;--border2:#c8d0de;
  --accent:#4f7cff;--accent2:#7c5cff;
  --hero1:#182138;--hero2:#2b3d6b;
  --shadow:0 1px 2px rgba(16,24,40,.05),0 3px 12px rgba(16,24,40,.07);
  --shadow-lg:0 16px 48px rgba(6,10,22,.35);
  --med:#e9a23b;--low:#e5484d;--ok:#2f9e6b;
  --checker:repeating-conic-gradient(#edf0f5 0 25%,#e1e6ef 0 50%) 50%/22px 22px;
  color-scheme:light;
}
html[data-theme="dark"]{
  --bg:#0e1219;--panel:#161c28;--panel2:#1b2332;--card:#1a2232;--th:#111722;
  --text:#e8edf6;--text2:#a8b3c7;--muted:#7b8699;
  --border:#283146;--border2:#3a4660;
  --accent:#6f96ff;--accent2:#9d82ff;
  --hero1:#0a1020;--hero2:#1c2b52;
  --shadow:0 1px 2px rgba(0,0,0,.35),0 3px 12px rgba(0,0,0,.28);
  --shadow-lg:0 16px 48px rgba(0,0,0,.6);
  --checker:repeating-conic-gradient(#242d40 0 25%,#1b2232 0 50%) 50%/22px 22px;
  color-scheme:dark;
}
*{box-sizing:border-box}
[hidden]{display:none!important}
.hidden{display:none!important}
html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--text);font-family:"Microsoft YaHei","PingFang SC",system-ui,-apple-system,sans-serif;-webkit-font-smoothing:antialiased}
a{color:var(--accent)}
:focus-visible{outline:2px solid var(--accent);outline-offset:2px}

/* ── 顶部 ─────────────────────────────── */
.hero{background:radial-gradient(1200px 400px at 85% -10%,rgba(124,92,255,.35),transparent 60%),radial-gradient(900px 360px at -5% 110%,rgba(79,124,255,.28),transparent 55%),linear-gradient(135deg,var(--hero1),var(--hero2));color:#fff;padding:24px 28px 20px}
.hero-inner{max-width:1720px;margin:0 auto}
.hero-top{display:flex;align-items:center;justify-content:space-between;gap:18px;flex-wrap:wrap}
.hero-title{min-width:0}
.hero-title h1{margin:0 0 5px;font-size:22px;letter-spacing:.4px;display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.hero-title h1 .logo{width:26px;height:26px;border-radius:7px;background:linear-gradient(135deg,var(--accent),var(--accent2));display:inline-grid;grid-template-columns:1fr 1fr;gap:2px;padding:4px;flex:none}
.hero-title h1 .logo i{background:#fff;border-radius:1.5px;opacity:.95}
.hero-title p{margin:0;color:#b8c4dd;font-size:13px;line-height:1.55}
.hero-title p b{color:#fff;font-weight:700}
.hero-title kbd{display:inline-block;padding:0 6px;border-radius:5px;border:1px solid rgba(255,255,255,.35);background:rgba(255,255,255,.12);font-family:inherit;font-size:12px;line-height:1.5}
.ext-links{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
.ext-link{display:inline-flex;align-items:center;gap:6px;padding:8px 14px;border-radius:999px;font-size:13px;font-weight:600;color:#e9effc;text-decoration:none;background:rgba(255,255,255,.09);border:1px solid rgba(255,255,255,.18);transition:background .15s,transform .15s,border-color .15s,box-shadow .15s;white-space:nowrap}
.ext-link svg{width:15px;height:15px;flex:none}
.ext-link:hover{background:rgba(255,255,255,.18);border-color:rgba(255,255,255,.4);transform:translateY(-1px)}
.ext-link.primary{background:linear-gradient(135deg,var(--accent),var(--accent2));border-color:transparent;color:#fff;box-shadow:0 4px 14px rgba(79,124,255,.35)}
.ext-link.primary:hover{filter:brightness(1.1);box-shadow:0 6px 18px rgba(79,124,255,.5)}
.hero-stats{display:flex;gap:8px;flex-wrap:wrap;margin-top:16px}
.stat{appearance:none;font:inherit;display:inline-flex;align-items:center;gap:6px;padding:5px 11px;border-radius:10px;border:1px solid rgba(255,255,255,.16);background:rgba(255,255,255,.06);color:#c6d1e8;font-size:12px;cursor:pointer;transition:background .15s,border-color .15s,color .15s}
.stat b{color:#fff;font-size:12.5px}
.stat .dot{width:8px;height:8px;border-radius:50%;background:var(--c,#8aa)}
.stat:hover{background:rgba(255,255,255,.15)}
.stat.active{background:rgba(255,255,255,.24);border-color:rgba(255,255,255,.5);color:#fff}

/* ── 工具栏 ───────────────────────────── */
.toolbar{position:sticky;top:0;z-index:30;background:var(--panel);border-bottom:1px solid var(--border);box-shadow:0 2px 10px rgba(16,24,40,.05);padding:10px 24px}
.toolbar-inner{max-width:1720px;margin:0 auto}
.tb-row{display:flex;gap:9px;align-items:center;flex-wrap:wrap}
.tb-row+.tb-row{margin-top:8px}
.searchbox{position:relative;flex:1 1 280px;min-width:200px}
.searchbox .sicon{position:absolute;left:11px;top:50%;transform:translateY(-50%);width:16px;height:16px;color:var(--muted);pointer-events:none;display:flex}
.searchbox .sicon svg{width:16px;height:16px}
.searchbox input{width:100%;padding:9px 34px 9px 35px;font-size:14px;font-family:inherit;color:var(--text);background:var(--panel2);border:1px solid var(--border2);border-radius:10px;outline:none;transition:border-color .15s,box-shadow .15s}
.searchbox input::placeholder{color:var(--muted)}
.searchbox input:focus{border-color:var(--accent);box-shadow:0 0 0 3px color-mix(in srgb,var(--accent) 22%,transparent)}
#qclear{position:absolute;right:6px;top:50%;transform:translateY(-50%);width:24px;height:24px;border:none;border-radius:50%;background:transparent;color:var(--muted);font-size:17px;line-height:1;cursor:pointer;display:flex;align-items:center;justify-content:center}
#qclear:hover{background:var(--border);color:var(--text)}
.toolbar select{font-family:inherit;font-size:13px;color:var(--text);background:var(--panel2);border:1px solid var(--border2);border-radius:10px;padding:8px 10px;cursor:pointer;outline:none}
.toolbar select:focus{border-color:var(--accent)}
.icon-btn{appearance:none;width:37px;height:37px;display:inline-flex;align-items:center;justify-content:center;font-size:16px;border-radius:10px;border:1px solid var(--border2);background:var(--panel2);color:var(--text);cursor:pointer;transition:background .15s,border-color .15s}
.icon-btn:hover{border-color:var(--accent);background:var(--panel)}
.chips{display:flex;gap:7px;flex-wrap:wrap;flex:1 1 auto}
.chip{--c:#5b7cfa;appearance:none;font-family:inherit;display:inline-flex;align-items:center;gap:6px;padding:5px 11px;border-radius:999px;border:1px solid var(--border2);background:var(--panel);color:var(--text2);font-size:12.5px;font-weight:600;cursor:pointer;white-space:nowrap;transition:background .15s,border-color .15s,color .15s,opacity .15s}
.chip::before{content:"";width:8px;height:8px;border-radius:50%;background:var(--c);transition:background .15s}
.chip .n{font-weight:500;opacity:.8;font-variant-numeric:tabular-nums}
.chip:hover{border-color:var(--c);color:var(--text)}
.chip.active{background:var(--c);border-color:var(--c);color:#fff}
.chip.active::before{background:#fff}
.chip.active .n{opacity:.9}
.chip.zero:not(.active){opacity:.42}
.tb-right{display:flex;gap:10px;align-items:center;margin-left:auto}
.count{font-size:12.5px;color:var(--muted);white-space:nowrap;font-variant-numeric:tabular-nums}
.ghost{appearance:none;font-family:inherit;font-size:12.5px;padding:5px 11px;border-radius:8px;border:1px solid var(--border2);background:transparent;color:var(--text2);cursor:pointer;white-space:nowrap;transition:border-color .15s,color .15s}
.ghost:hover{border-color:var(--accent);color:var(--accent)}

/* ── 分类与卡片 ───────────────────────── */
main{max-width:1720px;margin:0 auto;padding:6px 24px 10px}
details.cat{background:var(--panel);border:1px solid var(--border);border-radius:14px;box-shadow:var(--shadow);margin:14px 0;overflow:hidden;scroll-margin-top:150px}
summary{list-style:none;cursor:pointer;padding:12px 16px;display:flex;align-items:center;gap:9px;font-size:15.5px;font-weight:700;user-select:none;transition:background .15s}
summary::-webkit-details-marker{display:none}
summary:hover{background:var(--panel2)}
summary .dot{width:10px;height:10px;border-radius:3px;background:var(--c,#888);flex:none}
summary .cat-n{font-weight:500;color:var(--muted);font-size:13px}
summary::after{content:"▸";margin-left:auto;color:var(--muted);font-size:14px;transition:transform .15s;transform:rotate(0deg)}
details.cat[open]>summary{border-bottom:1px solid var(--border)}
details.cat[open]>summary::after{transform:rotate(90deg)}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(172px,1fr));gap:12px;padding:14px 16px 18px}
.grid.aud{grid-template-columns:repeat(auto-fill,minmax(300px,1fr))}
.card{background:var(--card);border:1px solid var(--border);border-radius:11px;padding:9px;font-size:12px;display:flex;flex-direction:column;gap:3px;position:relative;transition:transform .12s ease,box-shadow .12s ease,border-color .12s ease;content-visibility:auto;contain-intrinsic-size:auto 236px}
.card:hover{transform:translateY(-2px);box-shadow:var(--shadow);border-color:var(--border2)}
.card.conf-medium{border-color:var(--med);background:color-mix(in srgb,var(--med) 7%,var(--card))}
.card.conf-low{border-color:var(--low);background:color-mix(in srgb,var(--low) 7%,var(--card))}
.card.hidden{display:none!important}
.th{position:relative;aspect-ratio:1/1;display:flex;align-items:center;justify-content:center;background:var(--th);border-radius:8px;overflow:hidden;cursor:zoom-in}
.th img{width:100%;height:100%;object-fit:contain;display:block;image-rendering:pixelated}
.th.aud{aspect-ratio:auto;height:92px;font-size:34px;color:#16a085;background:color-mix(in srgb,#16a085 10%,var(--th));cursor:default}
.badge{position:absolute;top:6px;right:6px;width:19px;height:19px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:11px;font-weight:700;color:#fff;box-shadow:0 1px 4px rgba(0,0,0,.3)}
.badge.med{background:var(--med)}
.badge.low{background:var(--low)}
.nm{font-weight:700;font-size:12.5px;line-height:1.35;word-break:break-all;color:var(--text);margin-top:3px}
.old{color:var(--muted);font-size:11px;line-height:1.3;word-break:break-all}
.meta{color:var(--muted);font-size:10.5px;line-height:1.35}
.meta.dt{color:var(--text2)}
.meta.src{color:var(--text2);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.desc{color:var(--text2);font-size:11px;line-height:1.4;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
.actions{display:flex;align-items:center;gap:8px;margin-top:auto;padding-top:5px}
.orig{font-size:11.5px;color:var(--accent);text-decoration:none;font-weight:600}
.orig:hover{text-decoration:underline}
.zoom{margin-left:auto;appearance:none;font-family:inherit;font-size:11px;padding:2px 9px;border-radius:7px;border:1px solid var(--border2);background:transparent;color:var(--text2);cursor:pointer;transition:border-color .15s,color .15s}
.zoom:hover{border-color:var(--accent);color:var(--accent)}
.card.audio audio{width:100%;height:34px;margin-top:4px;display:block;border-radius:8px}

.empty{margin:46px auto;max-width:430px;text-align:center;color:var(--muted);background:var(--panel);border:1px dashed var(--border2);border-radius:16px;padding:34px 22px;font-size:14px;line-height:1.7}
.empty button{margin-top:12px;font-family:inherit;font-size:13px;font-weight:600;padding:7px 16px;border-radius:9px;border:none;background:var(--accent);color:#fff;cursor:pointer}
.empty button:hover{filter:brightness(1.08)}

/* ── 页脚 ─────────────────────────────── */
.site-foot{max-width:1720px;margin:18px auto 0;padding:20px 24px 34px;border-top:1px solid var(--border);text-align:center;font-size:12.5px;color:var(--muted);line-height:1.8}
.foot-links{display:flex;gap:18px;justify-content:center;flex-wrap:wrap;margin-bottom:8px}
.foot-links a{color:var(--text2);text-decoration:none;font-weight:600}
.foot-links a:hover{color:var(--accent);text-decoration:underline}

/* ── 大图预览 ─────────────────────────── */
.lb{position:fixed;inset:0;z-index:100;display:flex;align-items:center;justify-content:center;padding:24px}
.lb-backdrop{position:absolute;inset:0;background:rgba(5,8,15,.8);backdrop-filter:blur(4px)}
.lb-panel{position:relative;z-index:1;width:100%;max-width:min(1080px,94vw);max-height:92vh;display:flex;flex-direction:column;background:var(--panel);border:1px solid var(--border);border-radius:16px;box-shadow:var(--shadow-lg);overflow:hidden}
.lb-stage{position:relative;flex:1 1 auto;min-height:200px;display:flex;align-items:center;justify-content:center;padding:18px;background:var(--checker);overflow:hidden}
.lb-stage img{max-width:100%;max-height:62vh;object-fit:contain;display:block;border-radius:4px}
.lb-stage img.pixelated{image-rendering:pixelated}
.lb-loading{position:absolute;font-size:12px;color:var(--muted);background:var(--panel);padding:3px 10px;border-radius:999px;opacity:.9}
.lb-info{padding:12px 18px 15px;border-top:1px solid var(--border);display:flex;flex-direction:column;gap:3px}
.lb-title{display:flex;align-items:baseline;gap:10px;flex-wrap:wrap}
#lbName{font-weight:700;font-size:15px;word-break:break-all}
.lb-pos{font-size:12px;color:var(--muted);margin-left:auto;white-space:nowrap;font-variant-numeric:tabular-nums}
.lb-meta{font-size:12px;color:var(--text2);line-height:1.5}
.lb-desc{font-size:12.5px;color:var(--text2);line-height:1.5}
.lb-open{font-size:12.5px;font-weight:600;text-decoration:none;margin-top:3px;align-self:flex-start}
.lb-open:hover{text-decoration:underline}
.lb-btn{position:absolute;z-index:2;width:38px;height:38px;border-radius:50%;border:1px solid var(--border2);background:var(--panel);color:var(--text);font-size:22px;line-height:1;cursor:pointer;display:flex;align-items:center;justify-content:center;box-shadow:var(--shadow);transition:background .15s,transform .15s;padding:0}
.lb-btn:hover:not(:disabled){background:var(--panel2);transform:scale(1.06)}
.lb-btn:disabled{opacity:.3;cursor:default}
.lb-close{top:10px;right:10px;font-size:20px}
.lb-prev{left:10px;top:50%;transform:translateY(-50%)}
.lb-next{right:10px;top:50%;transform:translateY(-50%)}
.lb-prev:hover:not(:disabled),.lb-next:hover:not(:disabled){transform:translateY(-50%) scale(1.06)}
body.lb-open{overflow:hidden}

.to-top{position:fixed;right:20px;bottom:20px;z-index:60;width:42px;height:42px;border-radius:50%;border:1px solid var(--border2);background:var(--panel);color:var(--text);font-size:17px;cursor:pointer;box-shadow:var(--shadow);opacity:0;pointer-events:none;transform:translateY(8px);transition:opacity .2s,transform .2s,background .15s}
.to-top.show{opacity:1;pointer-events:auto;transform:none}
.to-top:hover{background:var(--panel2);border-color:var(--accent)}

@media (max-width:700px){
  .hero{padding:18px 14px 16px}
  .hero-title h1{font-size:18px}
  .ext-link{padding:7px 11px;font-size:12px}
  .toolbar{padding:8px 12px}
  .toolbar select{flex:1 1 120px}
  .icon-btn{flex:none}
  main{padding:4px 12px 6px}
  details.cat{margin:10px 0;scroll-margin-top:190px}
  summary{padding:10px 12px;font-size:14.5px}
  .grid{grid-template-columns:repeat(auto-fill,minmax(140px,1fr));gap:8px;padding:10px}
  .grid.aud{grid-template-columns:1fr}
  .tb-right{margin-left:0;width:100%;justify-content:space-between}
  .site-foot{margin:14px auto 0;padding:16px 14px 26px}
  .lb{padding:10px}
  .lb-prev{left:4px}.lb-next{right:4px}
}
'''

JS = r'''
(function () {
  'use strict';
  var $ = function (s) { return document.querySelector(s); };
  var $$ = function (s) { return Array.prototype.slice.call(document.querySelectorAll(s)); };

  var cards = $$('.card');
  var sections = $$('details.cat');
  var total = cards.length;

  var q = $('#q'), qclear = $('#qclear'), confSel = $('#conf'), srcSel = $('#src'), sortSel = $('#sort');
  var countEl = $('#count'), emptyEl = $('#empty'), toggleAll = $('#toggleAll');
  var chips = $$('#catChips .chip');
  var stats = $$('.stat');
  var themeBtn = $('#theme');
  var activeCat = '';
  var filterTimer = null;

  // ── 主题 ──────────────────────────────
  function syncThemeBtn() {
    var dark = document.documentElement.dataset.theme === 'dark';
    themeBtn.textContent = dark ? '☀️' : '🌙';
    themeBtn.title = dark ? '切换到浅色主题' : '切换到深色主题';
  }
  themeBtn.addEventListener('click', function () {
    var next = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
    document.documentElement.dataset.theme = next;
    try { localStorage.setItem('der-assets-theme', next); } catch (e) {}
    syncThemeBtn();
  });
  syncThemeBtn();

  // ── 筛选 & 搜索 ───────────────────────
  function tokens() {
    var v = q.value.trim().toLowerCase();
    return v ? v.split(/\s+/) : [];
  }

  function applyFilter() {
    var ts = tokens();
    var conf = confSel.value, src = srcSel.value;
    var filtering = ts.length > 0 || !!conf || !!src || !!activeCat;
    var catCounts = {}, baseTotal = 0, shown = 0;
    var i, c, j, ok;

    // 第一遍：搜索 + 置信度 + 来源（不含分类），用于更新分类计数
    var base = new Array(cards.length);
    for (i = 0; i < cards.length; i++) {
      c = cards[i];
      ok = true;
      if (ts.length) {
        var s = c.dataset.s;
        for (j = 0; j < ts.length; j++) { if (s.indexOf(ts[j]) === -1) { ok = false; break; } }
      }
      if (ok && conf && c.dataset.conf !== conf) ok = false;
      if (ok && src && c.dataset.grp !== src) ok = false;
      base[i] = ok;
      if (ok) { baseTotal++; var cat = c.dataset.cat; catCounts[cat] = (catCounts[cat] || 0) + 1; }
    }
    // 第二遍：应用分类筛选
    for (i = 0; i < cards.length; i++) {
      c = cards[i];
      ok = base[i] && (!activeCat || c.dataset.cat === activeCat);
      if (ok !== !c.classList.contains('hidden')) c.classList.toggle('hidden', !ok);
      if (ok) shown++;
    }

    // 分类区块与计数
    for (i = 0; i < sections.length; i++) {
      var sec = sections[i];
      var grid = sec.querySelector('.grid');
      var secTotal = grid.children.length, vis = 0;
      for (j = 0; j < grid.children.length; j++) if (!grid.children[j].classList.contains('hidden')) vis++;
      sec.classList.toggle('hidden', vis === 0);
      var n = sec.querySelector('.cat-n');
      n.textContent = vis === secTotal ? '（' + secTotal + '）' : '（' + vis + ' / ' + secTotal + '）';
      if (filtering && vis > 0) sec.open = true;
    }

    // 顶部分类 chips
    for (i = 0; i < chips.length; i++) {
      var chip = chips[i], cat2 = chip.dataset.cat;
      var cnt = cat2 ? (catCounts[cat2] || 0) : baseTotal;
      chip.querySelector('.n').textContent = cnt;
      chip.classList.toggle('active', cat2 === activeCat);
      chip.classList.toggle('zero', cnt === 0 && cat2 !== '');
    }
    // 顶部来源快速统计
    for (i = 0; i < stats.length; i++) {
      var st = stats[i];
      if (st.dataset.grp) st.classList.toggle('active', src === st.dataset.grp);
      if (st.dataset.cat) st.classList.toggle('active', activeCat === st.dataset.cat);
    }

    countEl.textContent = '显示 ' + shown + ' / ' + total;
    emptyEl.hidden = shown !== 0;
    updateToggleLabel();
  }

  function updateToggleLabel() {
    var anyOpen = sections.some(function (s) {
      return !s.classList.contains('hidden') && s.open;
    });
    toggleAll.textContent = anyOpen ? '全部折叠' : '全部展开';
  }

  function scheduleFilter() {
    if (filterTimer) clearTimeout(filterTimer);
    filterTimer = setTimeout(applyFilter, 90);
  }

  q.addEventListener('input', function () {
    qclear.hidden = !q.value;
    scheduleFilter();
  });
  qclear.addEventListener('click', function () {
    q.value = ''; qclear.hidden = true; applyFilter(); q.focus();
  });
  confSel.addEventListener('change', applyFilter);
  srcSel.addEventListener('change', applyFilter);

  $('#catChips').addEventListener('click', function (e) {
    var chip = e.target.closest('.chip');
    if (!chip) return;
    var cat = chip.dataset.cat;
    activeCat = (cat === activeCat) ? '' : cat;
    applyFilter();
    if (activeCat) {
      for (var i = 0; i < sections.length; i++) {
        if (sections[i].dataset.cat === activeCat) {
          sections[i].scrollIntoView({ behavior: 'smooth', block: 'start' });
          break;
        }
      }
    }
  });

  stats.forEach(function (st) {
    st.addEventListener('click', function () {
      if (st.dataset.grp) {
        srcSel.value = (srcSel.value === st.dataset.grp) ? '' : st.dataset.grp;
        applyFilter();
      } else if (st.dataset.cat) {
        activeCat = (activeCat === st.dataset.cat) ? '' : st.dataset.cat;
        applyFilter();
      }
    });
  });

  $('#resetFilters').addEventListener('click', function () {
    q.value = ''; qclear.hidden = true; confSel.value = ''; srcSel.value = ''; activeCat = '';
    applyFilter();
  });

  toggleAll.addEventListener('click', function () {
    var anyOpen = sections.some(function (s) { return !s.classList.contains('hidden') && s.open; });
    sections.forEach(function (s) {
      if (!s.classList.contains('hidden')) s.open = !anyOpen;
    });
    updateToggleLabel();
  });
  sections.forEach(function (s) { s.addEventListener('toggle', updateToggleLabel); });

  // ── 排序 ──────────────────────────────
  function byName(a, b) {
    return a.dataset.name.localeCompare(b.dataset.name, 'zh-CN');
  }
  var CMP = {
    'name': byName,
    'date-desc': function (a, b) { return (b.dataset.date || '').localeCompare(a.dataset.date || '') || byName(a, b); },
    'date-asc': function (a, b) { return (a.dataset.date || '').localeCompare(b.dataset.date || '') || byName(a, b); },
    'size-desc': function (a, b) { return (Number(b.dataset.size) || 0) - (Number(a.dataset.size) || 0) || byName(a, b); }
  };
  sortSel.addEventListener('change', function () {
    var cmp = CMP[sortSel.value] || byName;
    sections.forEach(function (sec) {
      var grid = sec.querySelector('.grid');
      var list = Array.prototype.slice.call(grid.children);
      list.sort(cmp);
      var frag = document.createDocumentFragment();
      list.forEach(function (c) { frag.appendChild(c); });
      grid.appendChild(frag);
    });
  });

  // ── 大图预览 ──────────────────────────
  var lb = $('#lb'), lbImg = $('#lbImg'), lbLoad = $('#lbLoad');
  var lbName = $('#lbName'), lbMeta = $('#lbMeta'), lbDesc = $('#lbDesc'), lbOpen = $('#lbOpen'), lbPos = $('#lbPos');
  var lbPrev = $('#lbPrev'), lbNext = $('#lbNext');
  var lbList = [], lbIdx = -1;

  function visibleImageCards() {
    return cards.filter(function (c) {
      return !c.classList.contains('hidden') && !c.classList.contains('audio');
    });
  }

  function openLb(card) {
    lbList = visibleImageCards();
    lbIdx = lbList.indexOf(card);
    if (lbIdx < 0) lbIdx = 0;
    lb.hidden = false;
    document.body.classList.add('lb-open');
    showLb();
  }

  function showLb() {
    var card = lbList[lbIdx];
    if (!card) return;
    var a = card.querySelector('a.orig');
    var href = a ? a.getAttribute('href') : '';
    var nm = card.querySelector('.nm');
    var desc = card.querySelector('.desc');
    var metas = Array.prototype.map.call(card.querySelectorAll('.meta'), function (m) { return m.textContent.trim(); });
    lbName.textContent = nm ? nm.textContent : '';
    lbMeta.textContent = metas.join(' · ');
    lbDesc.textContent = desc ? desc.textContent : '';
    lbOpen.href = href;
    lbPos.textContent = (lbIdx + 1) + ' / ' + lbList.length;
    lbPrev.disabled = lbNext.disabled = lbList.length < 2;
    lbLoad.textContent = '加载中…';
    lbLoad.hidden = false;
    lbImg.classList.remove('pixelated');
    lbImg.onload = function () {
      lbLoad.hidden = true;
      if (lbImg.naturalWidth > 0 && lbImg.naturalWidth <= 512 && lbImg.naturalHeight <= 512) {
        lbImg.classList.add('pixelated');
      }
    };
    lbImg.onerror = function () { lbLoad.textContent = '图片加载失败'; };
    lbImg.src = href;
  }

  function closeLb() {
    lb.hidden = true;
    document.body.classList.remove('lb-open');
    lbImg.removeAttribute('src');
  }

  function stepLb(d) {
    if (lbList.length < 2) return;
    lbIdx = (lbIdx + d + lbList.length) % lbList.length;
    showLb();
  }

  document.addEventListener('click', function (e) {
    if (!lb.hidden) {
      if (e.target.closest('[data-close]')) { closeLb(); return; }
    }
    var card = e.target.closest('.card');
    if (!card || card.classList.contains('audio')) return;
    if (e.target.closest('a') || e.target.closest('audio')) return;
    if (e.target.closest('.th') || e.target.closest('.zoom')) {
      e.preventDefault();
      openLb(card);
    }
  });
  lbPrev.addEventListener('click', function () { stepLb(-1); });
  lbNext.addEventListener('click', function () { stepLb(1); });

  document.addEventListener('keydown', function (e) {
    if (!lb.hidden) {
      if (e.key === 'Escape') closeLb();
      else if (e.key === 'ArrowLeft') stepLb(-1);
      else if (e.key === 'ArrowRight') stepLb(1);
      return;
    }
    var tag = document.activeElement && document.activeElement.tagName;
    if (e.key === '/' && !/^(INPUT|TEXTAREA|SELECT)$/.test(tag)) {
      e.preventDefault(); q.focus();
    } else if (e.key === 'Escape' && q.value) {
      q.value = ''; qclear.hidden = true; applyFilter();
    }
  });

  // ── 音频互斥播放 ──────────────────────
  document.addEventListener('play', function (e) {
    if (!e.target || e.target.tagName !== 'AUDIO') return;
    $$('audio').forEach(function (a) {
      if (a !== e.target && !a.paused) a.pause();
    });
  }, true);

  // ── 回到顶部 ──────────────────────────
  var toTop = $('#toTop');
  window.addEventListener('scroll', function () {
    toTop.classList.toggle('show', window.scrollY > 600);
  }, { passive: true });
  toTop.addEventListener('click', function () {
    window.scrollTo({ top: 0, behavior: 'smooth' });
  });
})();
'''


def links_html(cls):
    out = []
    for label, url, icon, primary in SITE_LINKS:
        target = '' if url.startswith('mailto:') else ' target="_blank" rel="noopener"'
        c = f'{cls} primary' if primary else cls
        out.append(f'<a class="{c}" href="{esc(url)}"{target}>{ICONS.get(icon, "")}<span>{esc(label)}</span></a>')
    return ''.join(out)


head_script = '<script>(function(){try{var t=localStorage.getItem("der-assets-theme");if(!t)t=(window.matchMedia&&matchMedia("(prefers-color-scheme: dark)").matches)?"dark":"light";document.documentElement.dataset.theme=t;}catch(e){}})();</script>'

parts = []
parts.append('<!doctype html><html lang="zh"><head><meta charset="utf-8">')
parts.append('<meta name="viewport" content="width=device-width, initial-scale=1">')
parts.append('<meta name="color-scheme" content="light dark">')
parts.append('<meta name="description" content="NewDerFolder 的像素素材库总览：图片与音频按分类浏览，支持搜索、筛选与大图预览">')
parts.append(f'<title>素材分类总览 · {esc(OWNER)}</title>')
parts.append(f'<link rel="icon" href="{FAVICON}">')
parts.append(head_script)
parts.append('<style>' + CSS + '</style></head><body>')

# 顶部
parts.append('<header class="hero"><div class="hero-inner">')
parts.append('<div class="hero-top"><div class="hero-title">')
parts.append('<h1><span class="logo" aria-hidden="true"><i></i><i></i><i></i><i></i></span>素材分类总览</h1>')
parts.append(f'<p>共 <b>{total}</b> 个素材：<b>{n_img}</b> 张图片 + <b>{n_aud}</b> 个音频 · 按分类分组 · 支持搜索 / 筛选 / 排序 / 大图预览 · 按 <kbd>/</kbd> 快速搜索 · 点击缩略图看原图</p>')
parts.append('</div>')
parts.append('<nav class="ext-links" aria-label="外部链接">' + links_html('ext-link') + '</nav>')
parts.append('</div>')

parts.append('<div class="hero-stats">')
for g in GRP_ORDER:
    cnt = grp_counts.get(g, 0)
    parts.append(f'<button class="stat" type="button" data-grp="{esc(g)}" style="--c:{GRP_COLOR[g]}" title="筛选来源：{esc(g)}"><span class="dot"></span>{esc(g)} <b>{cnt}</b></button>')
parts.append(f'<button class="stat" type="button" data-cat="音频" style="--c:{CAT_COLOR["音频"]}" title="只看音频"><span class="dot"></span>音频 <b>{n_aud}</b></button>')
parts.append('</div>')
parts.append('</div></header>')

# 工具栏
parts.append('<div class="toolbar"><div class="toolbar-inner">')
parts.append('<div class="tb-row">')
parts.append(f'<div class="searchbox"><span class="sicon">{ICONS["search"]}</span><input id="q" type="text" autocomplete="off" spellcheck="false" placeholder="搜索：文件名 / 原路径 / 描述 / 来源 / 时间（如 2025-08）… 多个词用空格分隔"><button id="qclear" type="button" title="清空搜索 (Esc)" hidden>×</button></div>')
parts.append('<select id="conf" title="按置信度筛选"><option value="">全部置信度</option><option value="high">高置信度</option><option value="medium">中置信度</option><option value="low">低置信度</option></select>')
parts.append('<select id="src" title="按来源筛选"><option value="">全部来源</option>' + ''.join(f'<option value="{esc(g)}">{esc(g)}</option>' for g in GRP_ORDER) + '</select>')
parts.append('<select id="sort" title="排序方式"><option value="name">按名称排序</option><option value="date-desc">时间：新 → 旧</option><option value="date-asc">时间：旧 → 新</option><option value="size-desc">大小：大 → 小</option></select>')
parts.append('<button id="theme" class="icon-btn" type="button" title="切换主题">🌙</button>')
parts.append('</div>')

parts.append('<div class="tb-row"><div class="chips" id="catChips">')
parts.append(f'<button class="chip active" type="button" data-cat="" style="--c:#5b7cfa">全部 <span class="n">{total}</span></button>')
for c in CAT_ORDER:
    parts.append(f'<button class="chip" type="button" data-cat="{esc(c)}" style="--c:{CAT_COLOR[c]}" title="筛选：{esc(c)}">{esc(c)} <span class="n">{stats[c]}</span></button>')
parts.append('</div>')
parts.append(f'<div class="tb-right"><span id="count" class="count">显示 {total} / {total}</span><button id="toggleAll" class="ghost" type="button">全部折叠</button></div>')
parts.append('</div>')
parts.append('</div></div>')

# 主体
parts.append('<main>')
for i, c in enumerate(CAT_ORDER):
    lst = sorted(by[c], key=lambda o: o['new_fn'].lower())
    grid_cls = 'grid aud' if c == '音频' else 'grid'
    parts.append(f'<details open class="cat" data-cat="{esc(c)}" id="cat-{i}" style="--c:{CAT_COLOR[c]}">')
    parts.append(f'<summary><span class="dot"></span><span class="cat-name">{esc(c)}</span><span class="cat-n">（{len(lst)}）</span></summary>')
    parts.append(f'<div class="{grid_cls}">')
    parts.extend(acard(o) if is_audio(o) else card(o) for o in lst)
    parts.append('</div></details>')
parts.append('<div id="empty" class="empty" hidden>没有找到匹配的素材。<br>试试清空搜索或切换筛选条件。<br><button id="resetFilters" type="button">重置筛选</button></div>')
parts.append('</main>')

# 页脚
foot_links = f'<a href="{esc(SITE_LINKS[0][1])}" target="_blank" rel="noopener">{esc(OWNER)} 个人主页</a>'
foot_links += f'<a href="{esc(SITE_LINKS[1][1])}" target="_blank" rel="noopener">{esc(STUDIO_NAME)}</a>'
foot_links += f'<a href="{esc(REPO_URL)}" target="_blank" rel="noopener">GitHub 仓库</a>'
foot_links += f'<a href="{esc(SITE_LINKS[3][1])}">{esc(SITE_LINKS[3][1].replace("mailto:", ""))}</a>'
parts.append('<footer class="site-foot">')
parts.append(f'<div class="foot-links">{foot_links}</div>')
parts.append(f'<div>{esc(OWNER)} · 素材分类总览 · 共 {total} 个素材（{n_img} 图片 + {n_aud} 音频）· 页面由 make_catalog_html.py 生成</div>')
parts.append('</footer>')

# 大图预览 / 回到顶部
parts.append('''<div id="lb" class="lb" hidden role="dialog" aria-modal="true" aria-label="大图预览">
<div class="lb-backdrop" data-close></div>
<div class="lb-panel">
<button class="lb-btn lb-close" type="button" title="关闭 (Esc)" data-close>×</button>
<button class="lb-btn lb-prev" id="lbPrev" type="button" title="上一张 (←)">‹</button>
<button class="lb-btn lb-next" id="lbNext" type="button" title="下一张 (→)">›</button>
<div class="lb-stage"><img id="lbImg" alt=""><div id="lbLoad" class="lb-loading" hidden>加载中…</div></div>
<div class="lb-info">
<div class="lb-title"><span id="lbName"></span><span id="lbPos" class="lb-pos"></span></div>
<div id="lbMeta" class="lb-meta"></div>
<div id="lbDesc" class="lb-desc"></div>
<a id="lbOpen" class="lb-open" target="_blank" rel="noopener">在新窗口打开原图 ↗</a>
</div>
</div>
</div>
<button id="toTop" class="to-top" type="button" title="回到顶部">↑</button>''')

parts.append('<script>' + JS + '</script>')
parts.append('</body></html>')

open(os.path.join(OUT, 'index.html'), 'w', encoding='utf-8').write('\n'.join(parts))
print('index.html written', total, stats)
