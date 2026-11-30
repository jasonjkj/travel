"""玩法工艺数据：pose / framing / persona（builtin 快照，可 file 覆盖）。"""
from __future__ import annotations

import os
import random
from pathlib import Path

import yaml

from travel import paths


def _load_yaml(path: Path) -> dict:
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return data if isinstance(data, dict) else {}


def _resolve_data_file(cfg_section: dict, builtin_name: str) -> Path:
    provider = (cfg_section or {}).get("provider") or "builtin"
    if provider == "file":
        raw = (cfg_section or {}).get("file")
        if not raw:
            raise FileNotFoundError("pose/framing/persona provider=file 但未设 file")
        return Path(os.path.expanduser(str(raw)))
    return paths.package_data_dir() / builtin_name


def load_persona(cfg: dict | None = None) -> dict:
    """兼容入口：真源改走 travel.character（默认图+文案，可配置覆盖）。"""
    from travel import character
    return character.load_persona(cfg)


def roll_framing(cfg: dict | None = None, *, rng: random.Random | None = None) -> dict | None:
    """抽一条景别；返回 {id,name,phrase,negative,face} 或 None。"""
    section = (cfg or {}).get("framing") or {}
    path = _resolve_data_file(section, "framing-pool.yaml")
    if not path.is_file():
        return None
    data = _load_yaml(path)
    shots = list(data.get("shots") or [])
    mode = section.get("mode") or "selfie"
    filtered = [s for s in shots if mode in (s.get("modes") or [mode])]
    pool = filtered or shots
    if not pool:
        return None
    r = rng or random
    s = r.choice(pool)
    return {
        "id": s.get("id"),
        "name": s.get("name"),
        "phrase": (s.get("phrase") or "").strip(),
        "negative": (s.get("negative") or "").strip(),
        "face": s.get("face"),
    }


def roll_pose(cfg: dict | None = None, *, shot_id: str | None = None,
              rng: random.Random | None = None) -> dict | None:
    """抽一条姿势短语；优先匹配 shot + level，否则同 level 任意。"""
    section = (cfg or {}).get("pose") or {}
    path = _resolve_data_file(section, "pose-pool.yaml")
    if not path.is_file():
        return None
    data = _load_yaml(path)
    poses = list(data.get("poses") or [])
    level = section.get("level", 1)
    try:
        level = int(level)
    except (TypeError, ValueError):
        level = 1
    leveled = [p for p in poses if int(p.get("level") or 1) <= level]
    pool = leveled or poses
    if shot_id:
        matched = [p for p in pool if shot_id in (p.get("shots") or [])]
        if matched:
            pool = matched
    # 只要有 phrase 的
    pool = [p for p in pool if (p.get("phrase") or "").strip()]
    if not pool:
        return None
    r = rng or random
    p = r.choice(pool)
    return {
        "id": p.get("id"),
        "name": p.get("name"),
        "phrase": (p.get("phrase") or "").strip(),
        "slot": p.get("slot"),
    }
