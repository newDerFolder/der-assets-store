# -*- coding: utf-8 -*-
import os, re, json, hashlib, datetime
from PIL import Image

BASE = r"C:\asset\old\Pixel Studio"
OUT = r"C:\asset\old\_ps_organize"
FOLDERS = [
    ("ROOT", ".", "R"),
    ("角色", "角色", "CH"),
    ("界面", "界面", "UI"),
    ("武器装备", "武器装备", "WP"),
    ("杂项道具", "杂项道具", "IT"),
    ("植物或建筑", "植物或建筑", "PB"),
    ("特效或子弹", "特效或子弹", "FX"),
]
IMG_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp"}

def classify_name(fn):
    stem = os.path.splitext(fn)[0]
    if re.match(r'^Untitled[ _]', fn) or 'Untitled' in fn:
        return 'untitled'
    if re.match(r'^IMG_\d{8}_\d{6}', fn):
        return 'img_date'
    if re.match(r'^[0-9a-f]{32,}\.', fn.lower()):
        return 'hash'
    if re.match(r'^\d+$', stem):
        return 'numeric'
    return 'human'

def guess_date(fn, mtime):
    # MM-DD-YYYY HH-MM-SS  (e.g. Untitled 01-18-2023 05-26-42)
    m = re.search(r'(\d{2})-(\d{2})-(\d{4})[ _](\d{2})-(\d{2})-(\d{2})', fn)
    if m:
        mo, d, y, H, M, S = map(int, m.groups())
        try: return datetime.datetime(y, mo, d, H, M, S).strftime("%Y-%m-%d %H:%M:%S")
        except Exception: pass
    # MMDDYYYY HHMMSS  (e.g. Untitled 01182022 023208)
    m = re.search(r'(\d{2})(\d{2})(\d{4})[ _](\d{2})(\d{2})(\d{2})', fn)
    if m:
        mo, d, y, H, M, S = map(int, m.groups())
        try: return datetime.datetime(y, mo, d, H, M, S).strftime("%Y-%m-%d %H:%M:%S")
        except Exception: pass
    # IMG_YYYYMMDD_HHMMSS
    m = re.search(r'IMG_(\d{4})(\d{2})(\d{2})_(\d{2})(\d{2})(\d{2})', fn)
    if m:
        y, mo, d, H, M, S = map(int, m.groups())
        try: return datetime.datetime(y, mo, d, H, M, S).strftime("%Y-%m-%d %H:%M:%S")
        except Exception: pass
    # 13-digit ms timestamp prefix
    m = re.match(r'^(\d{13})', fn)
    if m:
        try: return datetime.datetime.fromtimestamp(int(m.group(1))/1000).strftime("%Y-%m-%d %H:%M:%S")
        except Exception: pass
    try:
        return datetime.datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M:%S")
    except Exception:
        return ""

rows = []
for folder_label, rel, code in FOLDERS:
    d = os.path.join(BASE, rel)
    files = sorted([f for f in os.listdir(d) if os.path.isfile(os.path.join(d, f))])
    idx = 0
    for fn in files:
        ext = os.path.splitext(fn)[1].lower()
        if ext not in IMG_EXT:
            continue
        idx += 1
        p = os.path.join(d, fn)
        st = os.stat(p)
        md5 = hashlib.md5(open(p, 'rb').read()).hexdigest()
        w = h = 0; mode = ''; anim = False; nframes = 1; alpha = False
        try:
            im = Image.open(p)
            w, h = im.size; mode = im.mode
            anim = bool(getattr(im, 'is_animated', False))
            nframes = getattr(im, 'n_frames', 1)
            if mode in ('RGBA', 'LA', 'PA'):
                a = im.convert('RGBA').getchannel('A')
                lo, hi = a.getextrema()
                alpha = lo < 255
            elif mode == 'P':
                alpha = 'transparency' in im.info
        except Exception as e:
            mode = 'ERR:' + str(e)[:50]
        rows.append({
            'id': f"{code}{idx:03d}",
            'folder': folder_label,
            'rel_dir': '' if rel == '.' else rel,
            'filename': fn,
            'ext': ext,
            'size_bytes': st.st_size,
            'width': w, 'height': h, 'mode': mode,
            'is_animated': anim, 'n_frames': nframes,
            'has_alpha': alpha,
            'md5': md5,
            'mtime': datetime.datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
            'name_kind': classify_name(fn),
            'date_guess': guess_date(fn, st.st_mtime),
        })

with open(os.path.join(OUT, 'manifest.json'), 'w', encoding='utf-8') as f:
    json.dump(rows, f, ensure_ascii=False, indent=1)

import csv
cols = ['id','folder','rel_dir','filename','ext','size_bytes','width','height','mode','is_animated','n_frames','has_alpha','md5','mtime','name_kind','date_guess']
with open(os.path.join(OUT, 'manifest.csv'), 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(rows)

print('total', len(rows))
import collections
print(collections.Counter(r['folder'] for r in rows))
print(collections.Counter(r['name_kind'] for r in rows))
big = [r for r in rows if max(r['width'], r['height']) > 512]
print('big(>512):', len(big))
small = [r for r in rows if max(r['width'], r['height']) <= 512]
print('small(<=512):', len(small))
