# -*- coding: utf-8 -*-
"""生成 整理映射表_追加.csv（新增收纳的 86 张，列与 整理映射表.csv 一致）"""
import os, json, csv

OUT = os.path.dirname(os.path.abspath(__file__))
entries = json.load(open(os.path.join(OUT, 'ingest_mapping.json'), encoding='utf-8'))['new_entries']
cols = ['编号', '原路径', '新路径', '分类', '新文件名', '名称', '修饰', '序号', '置信度', '描述', '标签', '原文件夹', '原文件名', '名称类型', '原提示', '宽', '高', '是否动图', '帧数', '大小字节', '推测日期', 'MD5']
with open(os.path.join(OUT, '整理映射表_追加.csv'), 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f)
    w.writerow(cols)
    for e in entries:
        old_folder = e['source_group']
        old_fn = os.path.basename(e['old_rel'])
        tags = '|'.join(e['tags']) if isinstance(e['tags'], list) else e['tags']
        w.writerow([
            e['id'], e['old_rel'], 'assets/' + e['new_rel'], e['cat'], e['new_fn'], e['name'], e['variant'], e['seq'],
            e['conf'], e['desc'], tags, old_folder, old_fn, '散图', '',
            e.get('width', ''), e.get('height', ''), e.get('is_animated', False), e.get('n_frames', 1),
            e.get('size_bytes', ''), e.get('date_guess', ''), e['md5'],
        ])
print('wrote 整理映射表_追加.csv', len(entries))
