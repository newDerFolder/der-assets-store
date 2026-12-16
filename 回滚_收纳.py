# -*- coding: utf-8 -*-
"""回滚「收纳」：把 assets/ 里的文件移回 C:/asset/old，并按需还原已删除的重复副本
用法: python 回滚_收纳.py [--dry-run]"""
import os, csv, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
OLD = r"C:\asset\old"
dry = '--dry-run' in sys.argv
moves = list(csv.DictReader(open(os.path.join(HERE, 'ingest_moves.csv'), encoding='utf-8-sig')))
dels = list(csv.DictReader(open(os.path.join(HERE, 'ingest_deleted.csv'), encoding='utf-8-sig')))
if dry:
    print('will move back', len(moves), 'files; restore', len(dels), 'duplicates'); sys.exit(0)
ok = fail = 0
for r in reversed(moves):
    src = os.path.join(HERE, r['new_path_repo'].replace('/', os.sep))
    dst = os.path.join(OLD, r['old_path_rel'].replace('/', os.sep))
    if os.path.exists(src) and not os.path.exists(dst):
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        os.rename(src, dst); ok += 1
    else:
        fail += 1; print('skip', r['new_path_repo'])
rok = rfail = 0
for r in dels:
    keep = os.path.join(OLD, r['keep_path_rel'].replace('/', os.sep))
    dst = os.path.join(OLD, r['deleted_path_rel'].replace('/', os.sep))
    if r['keep_path_rel'] and os.path.exists(keep) and not os.path.exists(dst):
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(keep, dst); rok += 1
    else:
        rfail += 1; print('skip restore', r['deleted_path_rel'])
print('moved back', ok, 'skipped', fail, '; restored dup', rok, 'skipped', rfail)
