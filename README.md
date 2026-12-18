# der-assets-store

Pixel Studio 素材库 + 整理项目：统一分类命名的素材、分类映射表、预览、去重/回滚记录与整理报告。

## 素材库布局（`assets/`）

```
assets/
├── 角色\ 界面\ 武器装备\ 杂项道具\ 植物或建筑\ 特效或子弹\   2460 个（中文描述命名，前缀 角色_/界面_/武器_/道具_/植物建筑_/特效_；含 gsdanmu 归类 197 张）
├── 音频\                 43 个（mp3，保留原名：shoji/shoji_1/左轮手枪 + 11 首原创配乐 + gsdanmu 29 个）
├── 游戏资源\
│   └── gsdanmu\        338 个（仅 Godot 工程元数据 .import/.translation/.csv/.tscn/.tres/.shader 等；图片/音频媒体已去重归类移出，见 收纳报告.md 第九节）
└── 其他\
    └── 屏保\            3 个（win11图标 / win11娘 截图）
```

全部素材来自 `C:\asset\old`（Pixel Studio 2177 + 素材 86 新命名 + gsdanmu sc 585 + 其他 6）、`C:\asset\音乐\原创`（11 首原创配乐）与 `C:\godotProject\gsDanmu`（增补 57 个文件 + 归类自 `游戏资源\gsdanmu` 的 226 个唯一媒体），共 2844 个文件、约 107 MB；原 `C:\asset\old`、`C:\asset\音乐` 已清空（`C:\asset\old\Pixel Studio` 空目录被当前会话占用，关闭后可删）；`C:\godotProject\gsDanmu` 仅作为只读来源，未做任何改动（`sc/op.ogv` 310 MB 视频未入库）。

## 主要文件

| 文件 | 说明 |
|---|---|
| `index.html` | 网页端入口（GitHub Pages 首页），按 6 类图片 + 音频分类浏览 2503 个素材（2460 图 + 43 音频）：缩略图/播放器 + 新旧文件名 + 尺寸 + 时间（推测日期）+ 来源（原目录/项目）+ 描述；支持多关键词搜索（`/` 快捷聚焦）、分类/置信度/来源筛选、按名称/时间/大小排序、点击缩略图大图预览（←/→ 切换、Esc 关闭）、深浅色主题切换、音频互斥播放、一键折叠/展开、回到顶部；顶部与页脚带个人主页 / 工作室 / GitHub / 邮箱链接按钮；红/黄框=低/中置信度；gsdanmu 游戏资源的唯一内容已去重归类到六大分类与音频（197 图 + 29 音频，可搜索 `gsDanmu`） |
| `make_catalog_html.py` 顶部 `SITE_LINKS` | 页面外部链接配置（个人主页 `newderfolder.github.io`、工作室 `func-range.github.io`、GitHub、邮箱），改这里后重新运行脚本即可更新 `index.html` |
| `整理映射表.csv` | Pixel Studio 2177 张的全量映射（UTF-8 BOM，Excel 可直接打开） |
| `整理映射表_追加.csv` | 追加收纳 86 张的映射（列相同） |
| `整理映射表_游戏资源.csv` | gsdanmu 游戏资源归类的 197 张图片映射（编号 GM001–GM197，列同上） |
| `整理映射表_音频.csv` | 43 个音频的映射（编号 AU001–AU043，列同上） |
| `整理报告.md` | Pixel Studio 整理结果、校验、置信度、可选清理项 |
| `收纳报告.md` | gsdanmu / 素材 收纳结果、去重清单、校验与回滚 |
| `gs_dedup.csv` | 游戏资源归类时删除的 78 个重复副本（与已有素材相同 67 + 组内重复 11，含保留文件与 md5） |
| `回滚_游戏资源.py` + `gs_mapping.json` + `gs_dedup.csv` | 撤销游戏资源归类：`python 回滚_游戏资源.py [--dry-run]` |
| `config.py` | 路径配置：`OUT`=本项目目录；`BASE`=项目内 `assets/`（可用环境变量 `PS_ASSETS_DIR` 覆盖） |
| `回滚_收纳.py` + `ingest_moves.csv` + `ingest_deleted.csv` | 撤销整个收纳动作：`python 回滚_收纳.py [--dry-run]` |
| `回滚.py` + `applied_moves.csv` | 撤销 Pixel Studio 2177 张的重命名：`python 回滚.py [--dry-run]` |

## 处理流程脚本

- Pixel Studio：`build_manifest.py` → `make_sheets.py` → `classify/` → `merge_preview.py` → `fix_names.py` → `make_preview_html.py` → `apply_rename.py`
- 其他文件夹收纳：`ingest_inventory.py`（盘点去重）→ `ingest_build_classify.py` + `ingest_sheets.py` / `ingest_zoom.py`（视觉识别）→ `ingest_apply.py`（搬迁/重命名/去重）→ `ingest_write_logs.py`（补写日志）
- 音频整合：`ingest_audio.py`（`C:\asset\音乐\原创` 11 首 + 原 `assets/其他/音频` 3 个 → `assets/音频/`，更新 `ingest_moves.csv`、生成 `audio_mapping.json` / `整理映射表_音频.csv`）
- 总览：`make_catalog_html.py`（合并生成网页端 `index.html`）、`make_ingest_csv.py`（生成 `整理映射表_追加.csv`）
- gsDanmu 工程增补：`sync_gsdanmu_project.py`（从 `C:\godotProject\gsDanmu` **只读复制**新增素材到 `assets/游戏资源/gsdanmu/`，已存在的不覆盖，幂等，支持 `--dry-run`，生成 `gsdanmu_project_sync.json`；已归类/去重的文件不再复制）
- 游戏资源归类：`gs_prep.py`（md5 去重 + 联系表 `gs_sheets/`）→ `gs_classify.py`（视觉分类 → `gs_classify.json`）→ `gs_apply.py`（移动到六大分类/音频、删除重复副本，生成 `gs_mapping.json` / `整理映射表_游戏资源.csv` / `gs_dedup.csv`，并追加音频映射 AU015–AU043）
