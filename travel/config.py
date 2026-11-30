"""配置：分层深合并 + 填槽。

层（低 → 高）：DEFAULTS ← config.example.yaml ← 主配置 ← config.override/local
主配置候选：TRAVEL_CONFIG → Skill 根 config.yaml → TRAVEL_HOME/config.yaml
"""
from __future__ import annotations

import copy
import json
import os
from pathlib import Path

import yaml

from travel import paths

DEFAULT_QUOTA = 2

DEFAULTS: dict = {
    "daily_quota": DEFAULT_QUOTA,
    "image": {
        "backend": "auto",  # auto | simple | imagepool
        "imagepool_config": None,
    },
    # 默认角色：内置肖像图 + 人设文案；覆盖只改配置/文件，不接宿主 character.py
    "character": {
        "portrait": None,       # 覆盖肖像路径（jpg/png）；空 = 包内 default-portrait.jpg
        "portrait_dir": None,   # 或扫目录多张；也认 Skill 根 refs/
        "persona_file": None,   # 覆盖人设 yaml；空 = 包内 character/persona.yaml
    },
    # 兼容旧键（仍可读；新配置请用 character.*）
    "refs": {
        "provider": "builtin",
        "dir": "refs",
    },
    "persona": {
        "provider": "builtin",
        "file": None,
    },
    "pose": {
        "provider": "builtin",
        "file": None,
        "level": 1,
    },
    "framing": {
        "provider": "builtin",
        "file": None,
        "mode": "selfie",
    },
    # 外部切口（module:func 或 path.py:func）
    "hooks": {
        "mood": [],            # 先于拼模板；返回 str 或 {"mood": str}
        "before_prompt": [],
        "after_image": [],
    },
}


class ConfigError(Exception):
    pass


def deep_merge(base: dict, overlay: dict) -> dict:
    out = copy.deepcopy(base) if base else {}
    if not overlay:
        return out
    for key, val in overlay.items():
        if key in out and isinstance(out[key], dict) and isinstance(val, dict):
            out[key] = deep_merge(out[key], val)
        else:
            out[key] = copy.deepcopy(val)
    return out


def _first_existing(*candidates: Path | str | None) -> Path | None:
    for c in candidates:
        if not c:
            continue
        p = Path(os.path.expanduser(str(c)))
        if p.is_file():
            return p
    return None


def example_path() -> Path | None:
    root = paths.skill_root()
    if root is None:
        # 源码/可编辑安装：仓根与包并列
        pkg_parent = paths._PACKAGE_ROOT.parent
        return _first_existing(
            pkg_parent / "config.example.yaml",
            pkg_parent / "config.example.yml",
        )
    return _first_existing(
        root / "config.example.yaml",
        root / "config.example.yml",
    )


def primary_config_path(explicit: Path | str | None = None) -> Path:
    if explicit:
        return Path(os.path.expanduser(str(explicit)))
    env = os.environ.get("TRAVEL_CONFIG")
    if env:
        return Path(os.path.expanduser(env))
    root = paths.skill_root()
    if root is not None:
        found = _first_existing(
            root / "config.yaml",
            root / "config.yml",
            root / "config.json",
        )
        return found or (root / "config.yaml")
    return paths.home() / "config.yaml"


def override_path() -> Path | None:
    root = paths.skill_root()
    base = root if root is not None else paths.home()
    return _first_existing(
        base / "config.override.yaml",
        base / "config.override.yml",
        base / "config.local.yaml",
        base / "config.local.yml",
    )


def _parse(path: Path):
    text = path.read_text(encoding="utf-8")
    lower = str(path).lower()
    if lower.endswith((".yaml", ".yml")):
        data = yaml.safe_load(text)
    else:
        data = json.loads(text)
    return data if isinstance(data, dict) else None


def _try_layer(path: Path | None) -> dict:
    if path is None or not path.is_file():
        return {}
    try:
        return _parse(path) or {}
    except Exception:
        return {}


def load_config(path: Path | str | None = None) -> dict:
    """分层深合并。path 若给，只替换主配置层。"""
    cfg = copy.deepcopy(DEFAULTS)
    cfg = deep_merge(cfg, _try_layer(example_path()))
    cfg = deep_merge(cfg, _try_layer(primary_config_path(path)))
    cfg = deep_merge(cfg, _try_layer(override_path()))
    return cfg


def load_quota(config_file: Path | None = None) -> int:
    """读取 daily_quota。显式路径 = 旧行为（只读该文件）；否则走分层 load_config。"""
    if config_file is not None:
        file = Path(config_file)
        if not file.exists():
            return DEFAULT_QUOTA
        data = yaml.safe_load(file.read_text(encoding="utf-8")) or {}
        quota = data.get("daily_quota")
    else:
        quota = load_config().get("daily_quota")
    if quota is None:
        return DEFAULT_QUOTA
    if not isinstance(quota, int) or isinstance(quota, bool) or quota < 0:
        raise ConfigError(f"daily_quota 必须是非负整数，得到: {quota!r}")
    return quota
