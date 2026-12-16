# -*- coding: utf-8 -*-
import os, json, re, math
from PIL import Image, ImageDraw, ImageFont

BASE = r"C:\asset\old\Pixel Studio"
OUT = r"C:\asset\old\_ps_organize"
SHEET_DIR = os.path.join(OUT, 'sheets')
os.makedirs(SHEET_DIR, exist_ok=True)

rows = json.load(open(os.path.join(OUT, 'manifest.json'), encoding='utf-8'))
FOLDER_ORDER = {'ROOT':0, '角色':1, '界面':2, '武器装备':3, '杂项道具':4, '植物或建筑':5, '特效或子弹':6}

def series_key(fn):
    m = re.search(r'(\d{2}-\d{2}-\d{4}[ _]\d{2}-\d{2}-\d{2})', fn)
    if m: return 'D' + m.group(1)
    m = re.search(r'(\d{2})(\d{2})(\d{4})[ _](\d{2})(\d{2})(\d{2})', fn)
    if m: return 'D' + ''.join(m.groups())
    m = re.search(r'IMG_(\d{8}_\d{6})', fn)
    if m: return 'I' + m.group(1)
    return None

for r in rows:
    r['_sk'] = series_key(r['filename'])
    r['_sortkey'] = (0, r['_sk'], FOLDER_ORDER[r['folder']], r['filename']) if r['_sk'] else (1, r['folder'], FOLDER_ORDER[r['folder']], r['filename'])

rows.sort(key=lambda r: r['_sortkey'])

COLS, NROWS = 6, 6
TILE = 232
IMG_BOX_W, IMG_BOX_H = 222, 198
STRIP_H = 28

font = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 20)
font_small = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 14)
font_hint = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 14)
HINTS = json.load(open(os.path.join(OUT, 'name_hints.json'), encoding='utf-8'))

# checkerboard template
def make_checker(size, sq=14):
    c = Image.new('RGB', (size, size), (240, 240, 240))
    d = ImageDraw.Draw(c)
    for y in range(0, size, sq):
        for x in range(0, size, sq):
            if ((x // sq) + (y // sq)) % 2 == 0:
                d.rectangle([x, y, x + sq - 1, y + sq - 1], fill=(214, 214, 214))
    return c
CHECKER = make_checker(IMG_BOX_W if IMG_BOX_W > IMG_BOX_H else IMG_BOX_W)  # square base
CHECKER = make_checker(512)

def load_tile_img(r):
    p = os.path.join(BASE, r['rel_dir'], r['filename'])
    try:
        im = Image.open(p)
        im.seek(0)
        im = im.convert('RGBA')
    except Exception as e:
        print('ERR load', p, e); return None
    bbox = None
    if r['has_alpha']:
        bbox = im.getchannel('A').getbbox()
    if bbox:
        # add tiny pad
        x0, y0, x1, y1 = bbox
        x0 = max(0, x0 - 2); y0 = max(0, y0 - 2); x1 = min(im.width, x1 + 2); y1 = min(im.height, y1 + 2)
        im = im.crop((x0, y0, x1, y1))
    w, h = im.size
    if w == 0 or h == 0: return None
    scale = min(IMG_BOX_W / w, IMG_BOX_H / h)
    tw, th = max(1, int(round(w * scale))), max(1, int(round(h * scale)))
    resample = Image.NEAREST if scale >= 1 else Image.LANCZOS
    if tw != w or th != h:
        im = im.resize((tw, th), resample)
    return im

sheets_index = {}
sheet_no = 0
per_sheet = COLS * NROWS
for start in range(0, len(rows), per_sheet):
    chunk = rows[start:start + per_sheet]
    sheet_h = NROWS * TILE
    sheet = Image.new('RGB', (COLS * TILE, sheet_h), (255, 255, 255))
    d = ImageDraw.Draw(sheet)
    ids = []
    for i, r in enumerate(chunk):
        cx = (i % COLS) * TILE
        cy = (i // COLS) * TILE
        # tile background checker
        box = CHECKER.resize((IMG_BOX_W, IMG_BOX_H))
        sheet.paste(box, (cx + (TILE - IMG_BOX_W)//2, cy + 2))
        timg = load_tile_img(r)
        if timg is not None:
            tx = cx + (TILE - timg.width)//2
            ty = cy + 2 + (IMG_BOX_H - timg.height)//2
            sheet.paste(timg, (tx, ty), timg)
        # strip
        sy = cy + TILE - STRIP_H
        d.rectangle([cx, sy, cx + TILE - 1, cy + TILE - 1], fill=(24, 28, 46))
        d.text((cx + 6, sy + 3), r['id'], font=font, fill=(255, 224, 90))
        tag = ''
        if r['is_animated']: tag += f"GIFx{r['n_frames']} "
        if not r['has_alpha'] and r['ext'] in ('.jpg', '.jpeg'): tag += "JPG"
        if tag:
            d.text((cx + TILE - 8, sy + 7), tag.strip(), font=font_small, fill=(160, 220, 255), anchor='ra')
        hint = HINTS.get(r['id'], '')
        if hint:
            hx = cx + TILE - 6
            # truncate to fit remaining width (~150px)
            maxw = 150
            while hint and d.textlength(hint, font=font_hint) > maxw:
                hint = hint[:-1]
            if hint != HINTS.get(r['id'], ''):
                hint = hint[:-1] + '…' if len(hint) > 1 else hint
            d.text((hx, sy + 5), hint, font=font_hint, fill=(150, 215, 255), anchor='ra')
        # grid border
        d.rectangle([cx, cy, cx + TILE - 1, cy + TILE - 1], outline=(120, 120, 120))
        ids.append(r['id'])
    sheet_no += 1
    name = f"sheet_{sheet_no:02d}.jpg"
    sheet.save(os.path.join(SHEET_DIR, name), quality=88)
    sheets_index[name] = ids

json.dump(sheets_index, open(os.path.join(OUT, 'sheets_index.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# save sorted order for reference
json.dump([r['id'] for r in rows], open(os.path.join(OUT, 'id_order.json'), 'w'), ensure_ascii=False)
print('sheets:', sheet_no, 'files:', len(rows))
