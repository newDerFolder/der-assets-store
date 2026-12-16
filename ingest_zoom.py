# -*- coding: utf-8 -*-
"""对指定 ID 放大预览 -> ingest_sheets/zoom_XX.jpg"""
import os, json, math, sys
from PIL import Image, ImageDraw, ImageFont

OUT = os.path.dirname(os.path.abspath(__file__))
OLD = r"C:\asset\old"
SH_DIR = os.path.join(OUT, 'ingest_sheets')
TILE = 420
COLS, ROWS = 3, 3
font_id = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 22)
font_hint = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 14)


def checker(size, sq=10):
    c = Image.new('RGB', (size, size), (238, 238, 238))
    d = ImageDraw.Draw(c)
    for y in range(0, size, sq):
        for x in range(0, size, sq):
            if ((x // sq) + (y // sq)) % 2 == 0:
                d.rectangle([x, y, x + sq - 1, y + sq - 1], fill=(210, 210, 210))
    return c


def main(ids, tag='zoom'):
    inv = json.load(open(os.path.join(OUT, 'ingest_inventory.json'), encoding='utf-8'))
    byid = {c['id']: c for c in inv['candidates']}
    items = [byid[i] for i in ids if i in byid]
    per = COLS * ROWS
    for s in range(math.ceil(len(items) / per)):
        chunk = items[s * per:(s + 1) * per]
        rows = math.ceil(len(chunk) / COLS)
        canvas = Image.new('RGB', (COLS * TILE, rows * TILE), (255, 255, 255))
        for i, c in enumerate(chunk):
            r, col = divmod(i, COLS)
            x0, y0 = col * TILE, r * TILE
            d = ImageDraw.Draw(canvas)
            try:
                src = os.path.join(OLD, c['src'].replace('/', os.sep))
                with Image.open(src) as im:
                    if getattr(im, 'n_frames', 1) > 1:
                        im.seek(0)
                    im = im.convert('RGBA')
                    bb = im.getchannel('A').getbbox()
                    if bb:
                        im = im.crop(bb)
                    w, h = im.size
                    avail = TILE - 64
                    sc = min(avail / w, avail / h)
                    nw, nh = max(1, int(w * sc)), max(1, int(h * sc))
                    im = im.resize((nw, nh), Image.NEAREST if sc >= 1 else Image.LANCZOS)
                    pat = checker(max(nw, nh), 10).crop((0, 0, nw, nh))
                    pat.paste(im, (0, 0), im)
                    canvas.paste(pat, (x0 + (TILE - nw) // 2, y0 + 8 + (avail - nh) // 2))
            except Exception as e:
                d.text((x0 + 10, y0 + 30), 'ERR ' + str(e)[:30], fill=(200, 0, 0), font=font_hint)
            d.rectangle([x0, y0 + TILE - 54, x0 + TILE, y0 + TILE], fill=(20, 20, 20))
            d.text((x0 + 8, y0 + TILE - 52), c['id'], fill=(255, 220, 40), font=font_id)
            d.text((x0 + 86, y0 + TILE - 48), os.path.basename(c['src'])[:36], fill=(120, 190, 255), font=font_hint)
            d.text((x0 + 86, y0 + TILE - 26), f"{c['source_group']} {c.get('width')}x{c.get('height')}", fill=(170, 170, 170), font=font_hint)
        name = f'{tag}_{s + 1:02d}.jpg'
        canvas.save(os.path.join(SH_DIR, name), quality=90)
        print(name, [c['id'] for c in chunk])


if __name__ == '__main__':
    ids = sys.argv[1].split(',')
    tag = sys.argv[2] if len(sys.argv) > 2 else 'zoom'
    main(ids, tag)
