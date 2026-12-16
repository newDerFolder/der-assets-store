# -*- coding: utf-8 -*-
"""一键回滚：把 整理后路径 还原回 整理前路径（从 applied_moves.csv 读取）"""
import os, csv, sys
BASE = r"C:\asset\old\Pixel Studio"
HERE = os.path.dirname(os.path.abspath(__file__))
rows = list(csv.DictReader(open(os.path.join(HERE, 'applied_moves.csv'), encoding='utf-8-sig')))
if '--dry-run' in sys.argv:
    print('will revert', len(rows), 'files'); sys.exit(0)
ok = fail = 0
for r in reversed(rows):
    src = os.path.join(BASE, r['new_rel'].replace('/', os.sep))
    dst = os.path.join(BASE, r['old_rel'].replace('/', os.sep))
    if os.path.exists(src) and not os.path.exists(dst):
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        os.rename(src, dst); ok += 1
    else:
        fail += 1; print('skip', r['new_rel'], '->', r['old_rel'])
print('reverted', ok, 'skipped', fail)
