"""玩法生命周期切口：方便外部挂天气/色调/道具等，不改核。

配置（config.hooks）或 play(hooks=...) 注入：

  hooks:
    before_prompt:
      - examples.hooks_enrich:before_prompt   # module:func
      # - /abs/path/my_hooks.py:before_prompt
    after_image:
      - ...

约定：
  before_prompt(ctx) -> None | dict
    可就地改 ctx["prompt"] / ctx["negative"]，或返回
    {"prompt_append": ["阴天 18°C", "冷色调", "手持咖啡"], "prompt": "...", "negative": "..."}
  after_image(ctx) -> None | dict
    ctx 含 photo；可返回 {"photo": new_path} 替换路径。

失败默认吞掉并 WARN（开箱不因外挂挂掉）；设 TRAVEL_HOOKS_STRICT=1 则抛出。
"""
from __future__ import annotations

import importlib
import importlib.util
import os
import sys
import warnings
from collections.abc import Callable
from pathlib import Path
from typing import Any


HookFn = Callable[[dict], Any]


def _expand_env(text: str) -> str:
    """支持 ${VAR} 与 $VAR（缺省空串）。"""
    import re

    def repl(m):
        return os.environ.get(m.group(1) or m.group(2), "")

    return re.sub(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}|\$([A-Za-z_][A-Za-z0-9_]*)", repl, text)


def resolve_entry(entry: str | Callable | None) -> HookFn | None:
    """解析 entry：callable / 'module:func' / '/path/file.py:func'。"""
    if entry is None:
        return None
    if callable(entry):
        return entry
    text = _expand_env(str(entry).strip())
    if not text:
        return None
    if ":" not in text:
        raise ValueError(f"hook entry 需 module:func 或 path.py:func，得到: {text!r}")
    # Windows 盘符小心：只在最后一个 : 分割若左侧像路径
    mod_part, _, func_part = text.rpartition(":")
    if not mod_part or not func_part:
        raise ValueError(f"hook entry 无效: {text!r}")
    func_part = func_part.strip()
    path = Path(os.path.expanduser(mod_part))
    if path.suffix == ".py" or path.is_file():
        spec = importlib.util.spec_from_file_location(
            f"travel_hook_{path.stem}", path)
        if spec is None or spec.loader is None:
            raise ImportError(f"无法加载 hook 文件: {path}")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    else:
        mod = importlib.import_module(mod_part)
    fn = getattr(mod, func_part, None)
    if not callable(fn):
        raise AttributeError(f"hook {text!r} 不是可调用对象")
    return fn


def _entries_from_config(cfg: dict | None, name: str) -> list:
    sec = (cfg or {}).get("hooks") or {}
    raw = sec.get(name) or []
    if raw is None:
        return []
    if isinstance(raw, str) or callable(raw):
        return [raw]
    return list(raw)


def _strict() -> bool:
    return os.environ.get("TRAVEL_HOOKS_STRICT", "").strip() in ("1", "true", "yes")


def run_hooks(name: str, ctx: dict, *, cfg: dict | None = None,
              extra: list | None = None) -> dict:
    """按序跑 hooks；把返回的 dict 浅合并进 ctx（prompt_append 为 list 追加）。"""
    entries = list(extra or []) + _entries_from_config(cfg, name)
    for entry in entries:
        try:
            fn = resolve_entry(entry)
            if fn is None:
                continue
            out = fn(ctx)
        except Exception as e:
            msg = f"hook {name} ({entry!r}) 失败: {e}"
            if _strict():
                raise
            print(f"WARN {msg}", file=sys.stderr)
            warnings.warn(msg, stacklevel=2)
            continue
        if not out:
            continue
        if not isinstance(out, dict):
            continue
        for k, v in out.items():
            if k == "prompt_append":
                buf = ctx.setdefault("prompt_append", [])
                if isinstance(v, (list, tuple)):
                    buf.extend(str(x) for x in v if x)
                elif v:
                    buf.append(str(v))
            else:
                ctx[k] = v
    return ctx


def apply_prompt_appends(prompt: str, ctx: dict) -> str:
    """把 ctx['prompt_append'] 拼到 prompt 后。"""
    parts = [p for p in (ctx.get("prompt_append") or []) if p]
    if not parts:
        return prompt
    base = (ctx.get("prompt") if ctx.get("prompt") is not None else prompt) or ""
    return "。".join([base.rstrip("。")] + [p.strip("。") for p in parts])
