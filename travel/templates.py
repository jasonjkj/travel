"""文案/prompt 模板：宿主可整体覆盖；缺省内置旅行自拍模板。"""
DEFAULT_TEMPLATES = {
    "selfie_prompt": (
        "{persona}。"
        "场景：{city}·{spot}，氛围{mood}，穿着{outfit}。"
        "构图：{framing}。"
        "姿势：{pose}。"
        "风格：{style}"
    ),
    "hook_line": "到了{city}，在{spot}，{hook}",
}

_templates = dict(DEFAULT_TEMPLATES)


def set_templates(templates: dict) -> None:
    """整体覆盖模板表（传 {} 恢复默认）。"""
    global _templates
    _templates = templates or dict(DEFAULT_TEMPLATES)


def render(key: str, **kw) -> str:
    """按 key 渲染；未知占位保留原样；未知 key 返回空串。"""
    tmpl = _templates.get(key, "")
    out = tmpl
    for k, v in kw.items():
        out = out.replace("{" + k + "}", str(v))
    return out
