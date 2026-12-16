# -*- coding: utf-8 -*-
"""为 ingest_inventory.json 里的分类候选图生成联系表 -> ingest_sheets/sheet_XX.jpg"""
import os, json, math
from PIL import Image, ImageDraw, ImageFont

OUT = os.path.dirname(os.path.abspath(__file__))
OLD = r"C:\asset\old"
SH_DIR = os.path.join(OUT, 'ingest_sheets')
os.makedirs(SH_DIR, exist_ok=True)

TILE = 232
COLS, ROWS = 6, 6
PER = COLS * ROWS

font_id = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 20)
font_hint = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 13)


def checker(size, sq=10):
    c = Image.new('RGB', (size, size), (238, 238, 238))
    d = ImageDraw.Draw(c)
    for y in range(0, size, sq):
        for x in range(0, size, sq):
            if ((x // sq) + (y // sq)) % 2 == 0:
                d.rectangle([x, y, x + sq - 1, y + sq - 1], fill=(214, 214, 214))
    return c


def alpha_crop(im):
    im = im.convert('RGBA')
    bbox = im.getchannel('A').getbbox()
    if bbox:
        im = im.crop(bbox)
    return im


def draw_tile(tile_box, canvas, c):
    x0, y0, x1, y1 = tile_box
    d = ImageDraw.Draw(canvas)
    d.rectangle([x0, y0, x1, y1], outline=(180, 180, 180))
    try:
        src = os.path.join(OLD, c['src'].replace('/', os.sep))
        with Image.open(src) as im:
            if getattr(im, 'n_frames', 1) > 1:
                im.seek(0)
            im = alpha_crop(im)
            w, h = im.size
            avail = TILE - 62
            scale = min(avail / w, avail / h)
            if scale >= 1:
                nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
                im = im.resize((nw, nh), Image.NEAREST)
            else:
                nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
                im = im.resize((nw, nh), Image.LANCZOS)
            pat = checker(max(nw, nh), 10).crop((0, 0, nw, nh))
            pat.paste(im, (0, 0), im)
            px = x0 + (TILE - nw) // 2
            py = y0 + 8 + (avail - nh) // 2
            canvas.paste(pat, (px, py))
    except Exception as e:
        d.text((x0 + 8, y0 + 40), 'ERR ' + str(e)[:24], fill=(200, 0, 0), font=font_hint)
    d.rectangle([x0, y1 - 50, x1, y1], fill=(20, 20, 20))
    d.text((x0 + 8, y1 - 48), c['id'], fill=(255, 220, 40), font=font_id)
    hint = os.path.basename(c['src'])[:30]
    d.text((x0 + 78, y1 - 44), hint, fill=(120, 190, 255), font=font_hint)
    grp = c['source_group'].replace('素材/', '')
    d.text((x0 + 78, y1 - 24), f"{grp} {c.get('width','')}x{c.get('height','')}", fill=(170, 170, 170), font=font_hint)


def main():
    inv = json.load(open(os.path.join(OUT, 'ingest_inventory.json'), encoding='utf-8'))
    cands = inv['candidates']
    n = len(cands)
    nsheets = math.ceil(n / PER)
    index = {}
    for s in range(nsheets):
        chunk = cands[s * PER:(s + 1) * PER]
        rows = math.ceil(len(chunk) / COLS)
        canvas = Image.new('RGB', (COLS * TILE, rows * TILE), (255, 255, 255))
        for i, item in enumerate(chunk):
            r, col = divmod(i, COLS)
            draw_tile((col * TILE, r * TILE, (col + 1) * TILE, (r + 1) * TILE), canvas, item)
        name = f'sheet_{s + 1:02d}.jpg'
        canvas.save(os.path.join(SH_DIR, name), quality=88)
        index[name] = [x['id'] for x in chunk]
        print(name, len(chunk))
    json.dump(index, open(os.path.join(SH_DIR, 'index.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
