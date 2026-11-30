#!/usr/bin/env python3
"""route-state.py — 兼容原 CLI 薄壳，实现移入 travel 包。

用法见 travel.route_state.__doc__。子命令 current|advance|switch|daily|mark-daily|inc-selfie|reset-selfie
与输出 JSON 结构同宿主侧原脚本，消费方零改动。
"""
import os
import sys

# 未安装包时，支持直接从仓根运行（PYTHONPATH=repo root）
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from travel.route_state import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
