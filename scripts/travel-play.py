#!/usr/bin/env python3
"""travel-play.py — 玩法循环 CLI 薄壳：报站→穿搭→自拍→相册（零配置可独立跑）。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from travel.play import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
