# tests/test_templates.py
"""文案模板：缺省内置渲染 + 可覆盖。"""
from travel import templates


def test_render_default():
    out = templates.render("selfie_prompt", spot="大雁塔", mood="轻松", outfit="长裙")
    assert "大雁塔" in out and "轻松" in out and "长裙" in out


def test_render_missing_key_empty():
    assert templates.render("nonexistent", x=1) == ""


def test_render_survives_braces_in_text():
    out = templates.render("selfie_prompt", spot="山{x}", mood="a", outfit="b")
    assert "山{x}" in out


def test_override_templates():
    templates.set_templates({"selfie_prompt": "在{spot}拍一张"})
    try:
        assert templates.render("selfie_prompt", spot="敦煌") == "在敦煌拍一张"
    finally:
        templates.set_templates({})
