# -*- coding: utf-8 -*-
"""项目路径配置
OUT  = 本项目目录（脚本所在目录）
BASE = 素材目录（默认本项目 assets/，可用环境变量 PS_ASSETS_DIR 覆盖）
"""
import os

OUT = os.path.dirname(os.path.abspath(__file__))
BASE = os.environ.get('PS_ASSETS_DIR') or os.path.join(OUT, 'assets')
