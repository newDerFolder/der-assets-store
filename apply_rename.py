# -*- coding: utf-8 -*-
"""执行批量移动+重命名（校验 -> 执行 -> 生成回滚脚本与报告）
用法: python apply_rename.py            # 正式执行
      python apply_rename.py --dry-run  # 仅校验不执行
"""
import os, sys, json, csv, collections, shutil

BASE = r"C:\asset\old\Pixel Studio"
OUT = r"C:\asset\old\_ps_organize"

def main():
    dry = '--dry-run' in sys.argv
    mapping = json.load(open(os.path.join(OUT, 'mapping_final.json'), encoding='utf-8'))
    print('items:', len(mapping))

    errors = []
    seen_dst = {}
    for m in mapping:
        src = os.path.join(BASE, m['old_rel'].replace('/', os.sep))
        dst = os.path.join(BASE, m['new_rel'].replace('/', os.sep))
        if not os.path.exists(src):
            errors.append(f"src missing: {m['old_rel']}")
        low = dst.lower()
        if low in seen_dst and seen_dst[low] != m['old_rel']:
            errors.append(f"dst collision: {m['new_rel']} <- {m['old_rel']} & {seen_dst[low]}")
        seen_dst[low] = m['old_rel']
        if os.path.exists(dst) and os.path.normcase(src) != os.path.normcase(dst):
            errors.append(f"dst exists: {m['new_rel']}")
    if errors:
        print('VALIDATION ERRORS:', len(errors))
        for e in errors[:50]:
            print(' ', e)
        sys.exit(1)
    print('validation ok')

    # save plan
    json.dump(mapping, open(os.path.join(OUT, 'applied_mapping.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    if dry:
        print('dry-run: nothing changed')
        return

    applied = []
    for m in mapping:
        src = os.path.join(BASE, m['old_rel'].replace('/', os.sep))
        dst = os.path.join(BASE, m['new_rel'].replace('/', os.sep))
        if os.path.normcase(src) == os.path.normcase(dst):
            applied.append((m, False))
            continue
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        os.rename(src, dst)
        applied.append((m, True))

    moved = sum(1 for _, ch in applied if ch)
    print('applied changes:', moved, '/', len(applied))

    # 回滚脚本（独立运行，从 applied_moves.csv 反向恢复）
    with open(os.path.join(OUT, 'applied_moves.csv'), 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['old_rel', 'new_rel'])
        for m, ch in applied:
            if ch:
                w.writerow([m['old_rel'], m['new_rel']])

    rollback_src = r'''# -*- coding: utf-8 -*-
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
'''
    open(os.path.join(OUT, '回滚.py'), 'w', encoding='utf-8').write(rollback_src)
    print('rollback script written')

if __name__ == '__main__':
    main()
