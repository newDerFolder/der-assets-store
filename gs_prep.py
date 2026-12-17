# -*- coding: utf-8 -*-
"""盘点 assets/游戏资源/gsdanmu 下的图片/音频（md5 去重），并为待分类图片生成联系表。
产出：gs_inventory.json、gs_sheets/sheet_XX.jpg、gs_sheets/index.json
规则：
- md5 已在六大分类/音频中存在的 -> dup_library（不再入库）
- 组内重复 -> dup_internal（只保留一个代表入库）
- 其余唯一内容 -> candidates（图片，编号 GM001…）与 audio（编号 AU015…，保留原名）"""
import os, json, hashlib, math, collections
from PIL import Image, ImageDraw, ImageFont

OUT = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(OUT, 'assets')
GS_DIR = os.path.join(ASSETS, '游戏资源', 'gsdanmu')
SH_DIR = os.path.join(OUT, 'gs_sheets')
os.makedirs(SH_DIR, exist_ok=True)

IMG_EXT = ('.png', '.jpg', '.jpeg', '.webp', '.gif', '.svg')
AUD_EXT = ('.mp3', '.wav', '.ogg')
MEDIA_EXT = IMG_EXT + AUD_EXT

TILE, COLS, ROWS = 232, 6, 6
PER = COLS * ROWS
font_id = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 20)
font_hint = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 13)


def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''):
            h.update(c)
    return h.hexdigest()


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
    if c['src'].lower().endswith('.svg'):
        d.text((x0 + 60, y0 + 80), 'SVG', fill=(110, 110, 140), font=font_id)
    else:
        try:
            with Image.open(os.path.join(GS_DIR, c['src'])) as im:
                if getattr(im, 'n_frames', 1) > 1:
                    im.seek(0)
                im = alpha_crop(im)
                w, h = im.size
                avail = TILE - 62
                scale = min(avail / w, avail / h)
                nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
                im = im.resize((nw, nh), Image.NEAREST if scale >= 1 else Image.LANCZOS)
                pat = checker(max(nw, nh), 10).crop((0, 0, nw, nh))
                pat.paste(im, (0, 0), im)
                canvas.paste(pat, (x0 + (TILE - nw) // 2, y0 + 8 + (avail - nh) // 2))
        except Exception as e:
            d.text((x0 + 8, y0 + 40), 'ERR ' + str(e)[:24], fill=(200, 0, 0), font=font_hint)
    d.rectangle([x0, y1 - 50, x1, y1], fill=(20, 20, 20))
    d.text((x0 + 8, y1 - 48), c['id'], fill=(255, 220, 40), font=font_id)
    hint = os.path.basename(c['src'])[:28]
    d.text((x0 + 78, y1 - 44), hint, fill=(120, 190, 255), font=font_hint)
    d.text((x0 + 78, y1 - 24), f"{os.path.dirname(c['src'])} {c.get('width','')}x{c.get('height','')}", fill=(170, 170, 170), font=font_hint)


def main():
    # 1) 全库（除游戏资源外）md5 -> 现有文件
    lib = {}
    for root, _, fns in os.walk(ASSETS):
        if '游戏资源' in root.replace(os.sep, '/'):
            continue
        for fn in fns:
            if fn.lower().endswith(MEDIA_EXT):
                p = os.path.join(root, fn)
                lib.setdefault(md5(p), os.path.relpath(p, ASSETS).replace(os.sep, '/'))

    # 2) gsdanmu 下所有媒体
    files = []
    for root, _, fns in os.walk(GS_DIR):
        for fn in fns:
            if fn.lower().endswith(MEDIA_EXT):
                p = os.path.join(root, fn)
                files.append(os.path.relpath(p, GS_DIR).replace(os.sep, '/'))
    files.sort()

    dup_library, dup_internal = [], []
    groups = collections.OrderedDict()  # md5 -> [rel...]
    for rel in files:
        h = md5(os.path.join(GS_DIR, rel))
        if h in lib:
            dup_library.append({'src': rel, 'md5': h, 'retained': lib[h]})
        else:
            groups.setdefault(h, []).append(rel)

    images, audio = [], []
    for h, rels in groups.items():
        rep = rels[0]
        for other in rels[1:]:
            dup_internal.append({'src': other, 'md5': h, 'retained_src': rep})
        p = os.path.join(GS_DIR, rep)
        ext = os.path.splitext(rep)[1].lower()
        size = os.path.getsize(p)
        if ext in AUD_EXT:
            audio.append({'id': 'AU%03d' % (15 + len(audio)), 'src': rep, 'md5': h, 'size_bytes': size})
        else:
            w = hh = None
            anim, nf = False, 1
            if ext == '.svg':
                import re
                txt = open(p, encoding='utf-8', errors='ignore').read(600)
                m = re.search(r'width="(\d+(?:\.\d+)?)"[^>]*height="(\d+(?:\.\d+)?)"', txt)
                if not m:
                    m2 = re.search(r'height="(\d+(?:\.\d+)?)"[^>]*width="(\d+(?:\.\d+)?)"', txt)
                    if m2:
                        w, hh = int(float(m2.group(2))), int(float(m2.group(1)))
                else:
                    w, hh = int(float(m.group(1))), int(float(m.group(2)))
            else:
                with Image.open(p) as im:
                    w, hh = im.size
                    anim = bool(getattr(im, 'is_animated', False))
                    nf = getattr(im, 'n_frames', 1)
            images.append({'id': '', 'src': rep, 'md5': h, 'ext': ext, 'width': w, 'height': hh,
                           'is_animated': anim, 'n_frames': nf, 'size_bytes': size})

    # 图片按来源目录分组、编号 GM001…
    images.sort(key=lambda c: (os.path.dirname(c['src']), os.path.basename(c['src'])))
    for i, c in enumerate(images):
        c['id'] = 'GM%03d' % (i + 1)

    inv = {'dup_library': dup_library, 'dup_internal': dup_internal,
           'candidates': images, 'audio': audio}
    json.dump(inv, open(os.path.join(OUT, 'gs_inventory.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('total media', len(files), '| dup_library', len(dup_library), '| dup_internal', len(dup_internal),
          '| images', len(images), '| audio', len(audio))

    # 3) 联系表（含 svg，画 SVG 占位）
    nsheets = math.ceil(len(images) / PER)
    index = {}
    for s in range(nsheets):
        chunk = images[s * PER:(s + 1) * PER]
        rows = math.ceil(len(chunk) / COLS)
        canvas = Image.new('RGB', (COLS * TILE, rows * TILE), (255, 255, 255))
        for i, item in enumerate(chunk):
            r, col = divmod(i, COLS)
            draw_tile((col * TILE, r * TILE, (col + 1) * TILE, (r + 1) * TILE), canvas, item)
        name = f'sheet_{s + 1:02d}.jpg'
        canvas.save(os.path.join(SH_DIR, name), quality=88)
        index[name] = [x['id'] for x in chunk]
        print(name, len(chunk), chunk[0]['id'], '..', chunk[-1]['id'])
    json.dump(index, open(os.path.join(SH_DIR, 'index.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
