"""默认角色：内置人设文案 + 默认肖像图；全部可由 config.character 覆盖。

不对接宿主 quemistress/character.py。宿主要换脸/换人设只改配置或文件。
"""
from __future__ import annotations

import os
from pathlib import Path

import yaml

from travel import paths

_IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".gif"}


def _load_yaml(path: Path) -> dict:
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return data if isinstance(data, dict) else {}


def _section(cfg: dict | None) -> dict:
    """character 为主；兼容旧键 persona / refs。"""
    cfg = cfg or {}
    sec = dict(cfg.get("character") or {})
    # 旧 persona.* → character
    old_p = cfg.get("persona") or {}
    if old_p.get("provider") and "provider" not in sec:
        sec["provider"] = old_p["provider"]
    if old_p.get("file") and not sec.get("persona_file"):
        sec["persona_file"] = old_p["file"]
    # 旧 refs.dir / portrait
    old_r = cfg.get("refs") or {}
    if old_r.get("dir") and not sec.get("portrait_dir"):
        sec["portrait_dir"] = old_r["dir"]
    if old_r.get("provider") == "dir" and not sec.get("portrait"):
        sec.setdefault("provider", "override")
    return sec


def _expand_env(text: str) -> str:
    """支持 ${VAR} / $VAR（与 hooks 同口径；缺省空串）。"""
    import re

    def repl(m: re.Match) -> str:
        return os.environ.get(m.group(1) or m.group(2), "")

    return re.sub(r"\$\{([^}]+)\}|\$([A-Za-z_][A-Za-z0-9_]*)", repl, text)


def _resolve_path(raw: str | None, *, default: Path | None = None) -> Path | None:
    if not raw:
        return default
    expanded = _expand_env(os.path.expanduser(str(raw)))
    if not expanded:
        return default
    p = Path(expanded)
    if p.is_absolute():
        return p
    root = paths.skill_root() or paths.home()
    return root / p


def default_portrait_path() -> Path:
    """包内默认脸：优先 jpg（官方肖像拷贝），其次 png 占位。"""
    base = paths.package_data_dir() / "character"
    for name in ("default-portrait.jpg", "default-portrait.jpeg", "default-portrait.png"):
        p = base / name
        if p.is_file():
            return p
    return base / "default-portrait.jpg"


def default_persona_path() -> Path:
    return paths.package_data_dir() / "character" / "persona.yaml"


def load_persona(cfg: dict | None = None) -> dict:
    """人设文案；persona_file 覆盖内置。"""
    sec = _section(cfg)
    # 兼容 craft 旧调用：persona.provider=file
    old_p = (cfg or {}).get("persona") or {}
    if (old_p.get("provider") == "file") and old_p.get("file"):
        path = Path(os.path.expanduser(str(old_p["file"])))
    elif sec.get("persona_file"):
        path = _resolve_path(sec.get("persona_file"))
    else:
        # 兼容旧 data/persona.yaml
        legacy = paths.package_data_dir() / "persona.yaml"
        path = default_persona_path() if default_persona_path().is_file() else legacy
    if path is None or not path.is_file():
        return {"name": "旅人", "prompt": "", "style": "", "negative": ""}
    data = _load_yaml(path)
    return {
        "name": data.get("name") or "旅人",
        "prompt": (data.get("prompt") or "").strip(),
        "style": (data.get("style") or "").strip(),
        "negative": (data.get("negative") or "").strip(),
    }


def _collect_images(dir_path: Path) -> list[str]:
    if not dir_path.is_dir():
        return []
    return sorted(
        str(p.resolve())
        for p in dir_path.iterdir()
        if p.is_file() and p.suffix.lower() in _IMAGE_EXT
    )


def load_portrait(cfg: dict | None = None) -> dict:
    """肖像/参考图。覆盖优先级：character.portrait 文件 > portrait_dir 目录 > 内置默认图。"""
    sec = _section(cfg)
    # 单文件覆盖
    if sec.get("portrait"):
        p = _resolve_path(sec["portrait"])
        if p is not None and p.is_file():
            return {"portrait": str(p.resolve()), "images": [str(p.resolve())], "source": "override"}
    # 目录覆盖（多张）
    if sec.get("portrait_dir"):
        d = _resolve_path(sec["portrait_dir"])
        imgs = _collect_images(d) if d else []
        if imgs:
            return {"portrait": imgs[0], "images": imgs, "source": "dir"}
    # Skill 根 / 运行态 refs/（约定覆盖目录，不改 config 也能丢图）
    for base in filter(None, [paths.skill_root(), paths.home()]):
        imgs = _collect_images(Path(base) / "refs")
        if imgs:
            return {"portrait": imgs[0], "images": imgs, "source": "refs"}
    # 内置默认图
    builtin = default_portrait_path()
    if builtin.is_file():
        return {
            "portrait": str(builtin.resolve()),
            "images": [str(builtin.resolve())],
            "source": "builtin",
        }
    return {}


def load_character(cfg: dict | None = None) -> dict:
    """角色整包：人设 + 肖像。"""
    persona = load_persona(cfg)
    portrait = load_portrait(cfg)
    return {
        **persona,
        "portrait": portrait.get("portrait"),
        "images": portrait.get("images") or [],
        "portrait_source": portrait.get("source"),
    }
