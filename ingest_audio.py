# -*- coding: utf-8 -*-
"""整合音频：C:/asset/音乐/原创/*.mp3 + assets/其他/音频/*.mp3 -> assets/音频/
同时更新 ingest_moves.csv（供 回滚_收纳.py 回滚）、生成 audio_mapping.json 与 整理映射表_音频.csv"""
import os, json, csv, hashlib, shutil, datetime, sys

OUT = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(OUT, 'assets')
AUDIO = os.path.join(ASSETS, '音频')
OLD_AUDIO = os.path.join(ASSETS, '其他', '音频')
MUSIC_SRC = r"C:\asset\音乐\原创"
DRY = '--dry-run' in sys.argv


def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''):
            h.update(c)
    return h.hexdigest()


OLD_DESC = {
    'shoji.mp3': ('shoji', '素材', '音频文件 shoji（素材根目录，保留原名）'),
    'shoji_1.mp3': ('shoji_1', '素材', '音频文件 shoji_1（素材根目录，保留原名）'),
    '左轮手枪.mp3': ('左轮手枪', '素材/other', '音效：左轮手枪（素材/other）'),
}
NEW_DESC = {
    'emoji2boss战.mp3': '原创配乐：emoji2 Boss 战',
    'emoji2主题曲.mp3': '原创配乐：emoji2 主题曲',
    'emoji2探索.mp3': '原创配乐：emoji2 探索',
    '在线主题曲.mp3': '原创配乐：在线主题曲',
    '战斗小队主题曲.mp3': '原创配乐：战斗小队 主题曲',
    '战斗小队森林.mp3': '原创配乐：战斗小队 森林场景',
    '战斗小队矿洞.mp3': '原创配乐：战斗小队 矿洞场景',
    '战斗小队致幻.mp3': '原创配乐：战斗小队 致幻场景',
    '暗轮新月主题曲.mp3': '原创配乐：暗轮新月 主题曲',
    '种植园与火枪_工业区.mp3': '原创配乐：种植园与火枪 工业区',
    '种植园与火枪_战斗.mp3': '原创配乐：种植园与火枪 战斗',
}

# 盘点
old_files = sorted(os.listdir(OLD_AUDIO)) if os.path.isdir(OLD_AUDIO) else []
new_files = sorted(os.listdir(MUSIC_SRC)) if os.path.isdir(MUSIC_SRC) else []
print('existing audio:', old_files)
print('music src:', len(new_files), new_files)
assert set(old_files) == set(OLD_DESC), old_files
assert set(new_files) == set(NEW_DESC), new_files

all_names = old_files + new_files
assert len(all_names) == len(set(all_names)), 'name collision'

# md5 去重检查
md5s = {}
for f in old_files:
    md5s.setdefault(md5(os.path.join(OLD_AUDIO, f)), []).append(f)
for f in new_files:
    md5s.setdefault(md5(os.path.join(MUSIC_SRC, f)), []).append(f)
dups = {k: v for k, v in md5s.items() if len(v) > 1}
assert not dups, dups
print('unique md5:', len(md5s))

if DRY:
    print('would move', len(old_files), 'existing +', len(new_files), 'new ->', AUDIO)
    sys.exit(0)

os.makedirs(AUDIO, exist_ok=True)
for f in old_files:
    src = os.path.join(OLD_AUDIO, f)
    dst = os.path.join(AUDIO, f)
    assert not os.path.exists(dst)
    os.rename(src, dst)
for f in new_files:
    src = os.path.join(MUSIC_SRC, f)
    dst = os.path.join(AUDIO, f)
    assert not os.path.exists(dst)
    os.rename(src, dst)

# 清理空目录
for d in (OLD_AUDIO, MUSIC_SRC, os.path.dirname(MUSIC_SRC)):
    try:
        if os.path.isdir(d) and not os.listdir(d):
            os.rmdir(d)
            print('removed empty dir', d)
    except OSError as e:
        print('warn rmdir', d, e)

# 更新 ingest_moves.csv
mv_path = os.path.join(OUT, 'ingest_moves.csv')
rows = list(csv.DictReader(open(mv_path, encoding='utf-8-sig')))
for r in rows:
    if r['new_path_repo'].startswith('assets/其他/音频/'):
        r['new_path_repo'] = 'assets/音频/' + os.path.basename(r['new_path_repo'])
        r['kind'] = 'audio'
for f in new_files:
    rows.append({'old_path_rel': '../音乐/原创/' + f, 'new_path_repo': 'assets/音频/' + f, 'kind': 'audio'})
with open(mv_path, 'w', encoding='utf-8-sig', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=['old_path_rel', 'new_path_repo', 'kind'])
    w.writeheader()
    w.writerows(rows)
print('ingest_moves rows ->', len(rows))

# 生成 audio_mapping.json
entries = []
def add(name, old_rel, source_group, desc, idx):
    p = os.path.join(AUDIO, name)
    assert os.path.isfile(p)
    mt = datetime.datetime.fromtimestamp(os.path.getmtime(p)).strftime('%Y-%m-%d %H:%M:%S')
    entries.append({
        'id': 'AU%03d' % idx, 'cat': '音频', 'name': os.path.splitext(name)[0], 'variant': '', 'seq': '',
        'new_fn': name, 'new_rel': '音频/' + name, 'old_rel': old_rel, 'desc': desc,
        'tags': ['音频', 'mp3', os.path.splitext(name)[0]], 'conf': 'high',
        'source_group': source_group, 'size_bytes': os.path.getsize(p), 'md5': md5(p),
        'date_guess': mt,
    })

idx = 0
for f in old_files:
    idx += 1
    name, sg, desc = OLD_DESC[f]
    old_rel = {'shoji.mp3': '素材/shoji.mp3', 'shoji_1.mp3': '素材/shoji_1.mp3', '左轮手枪.mp3': '素材/other/左轮手枪.mp3'}[f]
    add(f, old_rel, sg, desc, idx)
for f in new_files:
    idx += 1
    add(f, '音乐/原创/' + f, '音乐/原创', NEW_DESC[f], idx)

json.dump({'new_entries': entries}, open(os.path.join(OUT, 'audio_mapping.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# CSV
cols = ['编号', '原路径', '新路径', '分类', '新文件名', '名称', '修饰', '序号', '置信度', '描述', '标签', '原文件夹', '原文件名', '名称类型', '原提示', '宽', '高', '是否动图', '帧数', '大小字节', '推测日期', 'MD5']
with open(os.path.join(OUT, '整理映射表_音频.csv'), 'w', encoding='utf-8-sig', newline='') as fh:
    w = csv.writer(fh)
    w.writerow(cols)
    for e in entries:
        w.writerow([e['id'], e['old_rel'], 'assets/' + e['new_rel'], '音频', e['new_fn'], e['name'], '', '', 'high', e['desc'],
                    '|'.join(e['tags']), e['source_group'], e['new_fn'], '音频', '', '', '', False, 1,
                    e['size_bytes'], e['date_guess'], e['md5']])
print('audio entries', len(entries), 'total bytes', sum(e['size_bytes'] for e in entries))
for e in entries:
    print(e['id'], e['new_fn'], e['size_bytes'], e['date_guess'])
