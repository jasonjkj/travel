"""参考图：委托 character 默认肖像 + 配置覆盖；provider 回调仍优先。"""
from __future__ import annotations

from travel import character


def load_refs(provider=None, cfg: dict | None = None) -> dict:
    if provider is not None:
        r = provider()
        if r:
            return r
    ch = character.load_portrait(cfg)
    if not ch:
        return {}
    return {"portrait": ch["portrait"], "images": ch.get("images") or []}
