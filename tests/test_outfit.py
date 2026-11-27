# tests/test_outfit.py
"""穿搭状态机（复制自原 outfit-state.py，改接线）：每日 2 套 / 时段判定 / LLM 兜底 / CLI。"""
import json

from travel import outfit


def _base_env(tmp_path, monkeypatch):
    monkeypatch.setenv("TRAVEL_HOME", str(tmp_path))


def test_slot_day_vs_night(tmp_path, monkeypatch):
    _base_env(tmp_path, monkeypatch)
    assert outfit.pool.slot_now(9) == "day"
    assert outfit.pool.slot_now(20) == "night"


def test_get_outfit_reuses_same_day(tmp_path, monkeypatch):
    _base_env(tmp_path, monkeypatch)
    a = outfit.get_outfit(slot="day")
    b = outfit.get_outfit(slot="day")
    assert a["outfit"] == b["outfit"]
    assert a["fresh"] is True and b["fresh"] is False
    assert a["slot"] == "day"
    assert a["date"] == outfit.pool.beijing_now()[0]


def test_get_outfit_regenerate_forces_new(tmp_path, monkeypatch):
    _base_env(tmp_path, monkeypatch)
    a = outfit.get_outfit(slot="day")
    b = outfit.get_outfit(slot="day", fresh=True)
    assert b["fresh"] is True


def test_get_outfit_llm_failure_falls_back_to_pool(tmp_path, monkeypatch):
    _base_env(tmp_path, monkeypatch)

    def bad_llm(system, user):
        return None

    out = outfit.get_outfit(slot="day", llm_client=bad_llm)
    assert "outfit" in out and out["reveal"] == "medium"


def test_get_outfit_llm_success_used(tmp_path, monkeypatch):
    _base_env(tmp_path, monkeypatch)

    def fake_llm(system, user):
        return '{"tops":"白衬衫","bottoms":"牛仔裤","pattern":"纯色","headwear":"","accessories":"","shoes":"帆布鞋","palette":"主=白;辅=蓝;点缀=红"}'

    out = outfit.get_outfit(slot="day", llm_client=fake_llm)
    assert "白衬衫" in out["outfit"]
    assert out["palette"] == "主=白;辅=蓝;点缀=红"


def test_status_prints_state(tmp_path, monkeypatch, capsys):
    _base_env(tmp_path, monkeypatch)
    outfit.get_outfit(slot="day")
    assert outfit.main(["status"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data


def test_cli_unknown_cmd_returns_1(capsys):
    assert outfit.main(["bogus"]) == 1
