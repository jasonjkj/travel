#!/usr/bin/env python3
"""image-dispatch.py — 兼容原 CLI 薄壳，实现移入 travel 包。

参数同宿主侧原脚本：`image-dispatch.py <主人原话>`。
骨架默认只输出 INTENT 标记；宿主接线后注入 handlers 指向自己的出图动作。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from travel.image_dispatch import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
