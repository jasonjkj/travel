# tests/test_mood_hooks.py
"""hooks.mood：先于拼模板。"""
from travel import mood, play


def test_resolve_mood_provider_wins():
    assert mood.resolve_mood(provider=lambda: "温柔") == "温柔"


def test_resolve_mood_hook_before_random(tmp_path, monkeypatch):
    monkeypatch.setenv("TRAVEL_HOME", str(tmp_path))
    cfg = {"hooks": {"mood": [lambda ctx: {"mood": "专注"}]}}
    assert mood.resolve_mood(cfg=cfg) == "专注"


def test_play_embeds_hook_mood_in_prompt(tmp_path, monkeypatch):
    monkeypatch.setenv("TRAVEL_HOME", str(tmp_path))
    result = play.play(dry_run=True, hooks_mood=lambda ctx: "好奇")
    assert result["mood"] == "好奇"
    assert "好奇" in result["prompt"]


def test_config_hooks_mood(tmp_path, monkeypatch):
    monkeypatch.setenv("TRAVEL_HOME", str(tmp_path))
    cfg = {
        "hooks": {"mood": [lambda ctx: "沉稳"]},
        "character": {},
        "image": {"backend": "simple"},
    }
    result = play.play(dry_run=True, cfg=cfg)
    assert result["mood"] == "沉稳"
