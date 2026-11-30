"""情绪槽：mood_provider > hooks.mood > 内置随机。

不绑任何宿主情绪系统；宿主用 config.hooks.mood 或 play(mood_provider=...) 接入。
"""
from __future__ import annotations

import os
import random
import sys

MOODS = ["轻松", "兴奋", "温柔", "专注", "惬意", "好奇", "沉稳"]


def _from_hook_result(out) -> str | None:
    if out is None:
        return None
    if isinstance(out, str) and out.strip():
        return out.strip()
    if isinstance(out, dict):
        m = out.get("mood") or out.get("value") or out.get("text")
        if isinstance(m, str) and m.strip():
            return m.strip()
    return None


def _strict() -> bool:
    return os.environ.get("TRAVEL_HOOKS_STRICT", "").strip() in ("1", "true", "yes")


def resolve_mood(*, provider=None, cfg: dict | None = None,
                 hooks_mood=None, ctx: dict | None = None) -> str:
    """解析心情。顺序：play(mood_provider) → hooks.mood → 随机。

    hooks.mood entry 可返回 str 或 {"mood": str}。
    """
    if provider is not None:
        m = provider()
        if isinstance(m, str) and m.strip():
            return m.strip()
        got = _from_hook_result(m)
        if got:
            return got

    from travel import hooks

    base_ctx = dict(ctx or {})
    extra = hooks_mood
    if extra is not None and not isinstance(extra, list):
        extra = [extra]
    cfg_mood = ((cfg or {}).get("hooks") or {}).get("mood") or []
    if isinstance(cfg_mood, (str,)) or callable(cfg_mood):
        cfg_mood = [cfg_mood]
    entries = list(extra or []) + list(cfg_mood)

    for entry in entries:
        try:
            fn = hooks.resolve_entry(entry)
            if fn is None:
                continue
            out = fn(base_ctx)
        except Exception as e:
            msg = f"hook mood ({entry!r}) 失败: {e}"
            if _strict():
                raise
            print(f"WARN {msg}", file=sys.stderr)
            continue
        got = _from_hook_result(out)
        if got:
            return got

    return random.choice(MOODS)


def roll_mood(provider=None) -> str:
    """兼容旧调用：仅 provider + 随机（不含 config.hooks.mood）。"""
    return resolve_mood(provider=provider)
