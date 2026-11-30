# tests/test_refs.py
"""参考图：默认内置肖像；provider 回调优先。"""
from pathlib import Path

from travel import character, refs


def test_default_builtin_portrait():
    r = refs.load_refs()
    assert r.get("portrait")
    assert Path(r["portrait"]).is_file()
    assert Path(r["portrait"]).name.startswith("default-portrait.")


def test_provider_supplies():
    assert refs.load_refs(lambda: {"portrait": "p.jpg"}) == {"portrait": "p.jpg"}


def test_provider_empty_falls_back_to_builtin():
    r = refs.load_refs(lambda: {})
    assert Path(r["portrait"]).name.startswith("default-portrait.")


def test_character_portrait_override(tmp_path, monkeypatch):
    monkeypatch.setenv("TRAVEL_HOME", str(tmp_path))
    monkeypatch.delenv("TRAVEL_SKILL_ROOT", raising=False)
    face = tmp_path / "my.png"
    face.write_bytes(b"\x89PNG\r\n\x1a\n")
    cfg = {"character": {"portrait": str(face)}}
    ch = character.load_character(cfg)
    assert ch["portrait"] == str(face.resolve())
    assert ch["portrait_source"] == "override"
