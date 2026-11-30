# tests/test_config_slots.py
"""分层配置与填槽。"""
from travel import config


def test_load_config_defaults(tmp_path, monkeypatch):
    monkeypatch.setenv("TRAVEL_HOME", str(tmp_path))
    monkeypatch.delenv("TRAVEL_SKILL_ROOT", raising=False)
    monkeypatch.delenv("TRAVEL_CONFIG", raising=False)
    cfg = config.load_config()
    assert cfg["daily_quota"] == 2
    assert cfg["image"]["backend"] == "auto"
    assert cfg["pose"]["provider"] == "builtin"


def test_override_merges(tmp_path, monkeypatch):
    monkeypatch.setenv("TRAVEL_HOME", str(tmp_path))
    monkeypatch.delenv("TRAVEL_SKILL_ROOT", raising=False)
    (tmp_path / "config.yaml").write_text(
        "daily_quota: 5\nimage:\n  backend: simple\n", encoding="utf-8")
    cfg = config.load_config()
    assert cfg["daily_quota"] == 5
    assert cfg["image"]["backend"] == "simple"
    assert cfg["framing"]["provider"] == "builtin"  # 未覆盖的槽保留


def test_deep_merge_list_replace():
    base = {"a": {"x": 1}, "chain": [1, 2]}
    over = {"a": {"y": 2}, "chain": [9]}
    out = config.deep_merge(base, over)
    assert out["a"] == {"x": 1, "y": 2}
    assert out["chain"] == [9]
