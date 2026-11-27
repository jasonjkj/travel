"""文案/prompt 模板：调用方可整体覆盖；缺省内置中性模板（replace 式渲染，文本含花括号不炸）。"""
DEFAULT_TEMPLATES = {
    "selfie_prompt": "一张在{spot}的自拍照，{mood}的氛围，{outfit}",
    "hook_line": "到了{city}，在{spot}，{hook}",
}

_templates = dict(DEFAULT_TEMPLATES)


def set_templates(templates: dict) -> None:
    """整体覆盖模板表（传 {} 恢复默认）。"""
    global _templates
    _templates = templates or dict(DEFAULT_TEMPLATES)


def render(key: str, **kw) -> str:
    """按 key 渲染模板；{name} 占位符用 kw 替换；未知 key 返回空串。"""
    tmpl = _templates.get(key, "")
    out = tmpl
    for k, v in kw.items():
        out = out.replace("{" + k + "}", str(v))
    return out
