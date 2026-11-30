#!/usr/bin/env python3
"""Skill 入口：setdefault TRAVEL_SKILL_ROOT，转发 console 子命令。

用法:
  python3 scripts/enter.py play [--dry-run] [--media] [--out-dir D]
  python3 scripts/enter.py route current|advance|...
  python3 scripts/enter.py outfit get-outfit|regen|status
  python3 scripts/enter.py dispatch "<原话>"
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

os.environ.setdefault("TRAVEL_SKILL_ROOT", str(_ROOT))


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__.strip(), file=sys.stderr)
        return 0 if argv and argv[0] in ("-h", "--help") else 1

    cmd, rest = argv[0], argv[1:]
    if cmd == "play":
        # Skill 默认打 MEDIA（可用 --no-media 关）
        if "--media" not in rest and "--no-media" not in rest and "--dry-run" not in rest and "--brief" not in rest:
            rest = ["--media", *rest]
        rest = [a for a in rest if a != "--no-media"]
        from travel.play import main as play_main
        return play_main(rest)
    if cmd == "route":
        from travel.route_state import main as route_main
        return route_main(rest)
    if cmd == "outfit":
        from travel.outfit import main as outfit_main
        return outfit_main(rest)
    if cmd in ("dispatch", "image-dispatch"):
        from travel.image_dispatch import main as dispatch_main
        return dispatch_main(rest)
    print(f"ERROR: unknown command {cmd!r}（play|route|outfit|dispatch）", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
