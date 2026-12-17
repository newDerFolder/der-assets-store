# -*- coding: utf-8 -*-
"""回滚游戏资源归类（gs_apply.py）：把归类的 197 张图片与 29 个音频移回 assets/游戏资源/gsdanmu/ 原路径，
并从保留副本复制还原 78 个被删除的重复文件；同时移除 audio_mapping.json / 整理映射表_音频.csv 中
AU015–AU043 这 29 条（old_rel 以 游戏资源/gsdanmu/ 开头）。
用法：python 回滚_游戏资源.py [--dry-run]"""
import os, sys, json, csv, shutil

OUT = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(OUT, 'assets')
GS_PREFIX = '游戏资源/gsdanmu/'
DRY = '--dry-run' in sys.argv


def main():
    moves = []  # (from_rel, to_rel) 相对 assets
    gm = json.load(open(os.path.join(OUT, 'gs_mapping.json'), encoding='utf-8'))['new_entries']
    for e in gm:
        if e['old_rel'].startswith(GS_PREFIX):
            moves.append((e['new_rel'], e['old_rel'][len(GS_PREFIX):]))
    adoc = json.load(open(os.path.join(OUT, 'audio_mapping.json'), encoding='utf-8'))
    aud_new = [e for e in adoc['new_entries'] if e.get('old_rel', '').startswith(GS_PREFIX)]
    for e in aud_new:
        moves.append((e['new_rel'], e['old_rel'][len(GS_PREFIX):]))

    restores = []
    with open(os.path.join(OUT, 'gs_dedup.csv'), encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            if r['原路径'].startswith('assets/' + GS_PREFIX):
                restores.append((r['保留文件'], GS_PREFIX + r['原路径'][len('assets/' + GS_PREFIX):], r['MD5']))

    n_move = sum(1 for a, b in moves if os.path.isfile(os.path.join(ASSETS, a.replace('/', os.sep)))
                 and not os.path.exists(os.path.join(ASSETS, b.replace('/', os.sep))))
    n_rest = sum(1 for src, dst, _ in restores if os.path.isfile(os.path.join(OUT, src.replace('/', os.sep)))
                 and not os.path.exists(os.path.join(ASSETS, dst.replace('/', os.sep))))
    print(f'可回滚移动 {n_move}/{len(moves)} 个，可还原重复副本 {n_rest}/{len(restores)} 个')
    if DRY:
        return

    for a, b in moves:
        sp = os.path.join(ASSETS, a.replace('/', os.sep))
        dp = os.path.join(ASSETS, b.replace('/', os.sep))
        if not os.path.isfile(sp):
            if os.path.isfile(dp):
                continue  # 已回滚
            raise FileNotFoundError(sp)
        if os.path.exists(dp):
            raise FileExistsError(dp)
        os.makedirs(os.path.dirname(dp), exist_ok=True)
        os.rename(sp, dp)

    for src, dst, h in restores:
        sp = os.path.join(OUT, src.replace('/', os.sep))
        dp = os.path.join(ASSETS, dst.replace('/', os.sep))
        if os.path.exists(dp):
            continue
        assert os.path.isfile(sp), sp
        os.makedirs(os.path.dirname(dp), exist_ok=True)
        shutil.copy2(sp, dp)

    # 移除 AU015–AU043 的音频映射条目
    drop_ids = {e['id'] for e in aud_new}
    adoc['new_entries'] = [e for e in adoc['new_entries'] if e['id'] not in drop_ids]
    json.dump(adoc, open(os.path.join(OUT, 'audio_mapping.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    acsv = os.path.join(OUT, '整理映射表_音频.csv')
    rows = list(csv.reader(open(acsv, encoding='utf-8-sig')))
    keep = [rows[0]] + [r for r in rows[1:] if r[0] not in drop_ids]
    with open(acsv, 'w', encoding='utf-8-sig', newline='') as f:
        csv.writer(f).writerows(keep)

    print('已回滚：移动回 gsdanmu', n_move, '个，还原重复副本', n_rest, '个，移除音频映射', len(drop_ids), '条')
    print('提示：可再运行 make_catalog_html.py 重新生成总览；gs_mapping.json / gs_dedup.csv / 整理映射表_游戏资源.csv 作为记录保留。')


if __name__ == '__main__':
    main()
