# der-assets-store

Pixel Studio 素材库 + 整理项目：统一分类命名的素材、分类映射表、预览、去重/回滚记录与整理报告。

## 素材库布局（`assets/`）

```
assets/
├── 角色\ 界面\ 武器装备\ 杂项道具\ 植物或建筑\ 特效或子弹\   2263 个（中文描述命名，前缀 角色_/界面_/武器_/道具_/植物建筑_/特效_）
├── 游戏资源\
│   └── gsdanmu\        585 个（原 gsdanmu\素材传输\sc，Godot 资源，保留原目录与文件名及 .import）
└── 其他\
    ├── 音频\            3 个（shoji.mp3、shoji_1.mp3、左轮手枪.mp3）
    └── 屏保\            3 个（win11图标 / win11娘 截图）
```

全部素材来自 `C:\asset\old`（Pixel Studio 2177 + 素材 86 新命名 + gsdanmu sc 585 + 其他 6），约 99 MB；原 `C:\asset\old` 已清空。

## 主要文件

| 文件 | 说明 |
|---|---|
| `分类总览.html` | 浏览器打开，按 6 类浏览 2263 张缩略图 + 新旧文件名 + 尺寸 + 时间（推测日期）+ 来源（原目录/项目）+ 描述，可搜索（含时间/来源）；红/黄框=低/中置信度；「原图」链接指向 `assets/...` |
| `整理映射表.csv` | Pixel Studio 2177 张的全量映射（UTF-8 BOM，Excel 可直接打开） |
| `整理映射表_追加.csv` | 追加收纳 86 张的映射（列相同） |
| `整理报告.md` | Pixel Studio 整理结果、校验、置信度、可选清理项 |
| `收纳报告.md` | gsdanmu / 素材 收纳结果、去重清单、校验与回滚 |
| `config.py` | 路径配置：`OUT`=本项目目录；`BASE`=项目内 `assets/`（可用环境变量 `PS_ASSETS_DIR` 覆盖） |
| `回滚_收纳.py` + `ingest_moves.csv` + `ingest_deleted.csv` | 撤销整个收纳动作：`python 回滚_收纳.py [--dry-run]` |
| `回滚.py` + `applied_moves.csv` | 撤销 Pixel Studio 2177 张的重命名：`python 回滚.py [--dry-run]` |

## 处理流程脚本

- Pixel Studio：`build_manifest.py` → `make_sheets.py` → `classify/` → `merge_preview.py` → `fix_names.py` → `make_preview_html.py` → `apply_rename.py`
- 其他文件夹收纳：`ingest_inventory.py`（盘点去重）→ `ingest_build_classify.py` + `ingest_sheets.py` / `ingest_zoom.py`（视觉识别）→ `ingest_apply.py`（搬迁/重命名/去重）→ `ingest_write_logs.py`（补写日志）
- 总览：`make_catalog_html.py`（合并生成 `分类总览.html`）、`make_ingest_csv.py`（生成 `整理映射表_追加.csv`）
