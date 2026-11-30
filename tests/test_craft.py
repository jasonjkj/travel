# tests/test_craft.py
"""pose / framing / persona 内置快照。"""
import random

from travel import craft


def test_load_persona_builtin():
    p = craft.load_persona({})
    assert p["name"]
    assert "旅人" in p["name"] or p["prompt"]


def test_roll_framing_selfie():
    r = random.Random(0)
    f = craft.roll_framing({"framing": {"provider": "builtin", "mode": "selfie"}}, rng=r)
    assert f and f["phrase"]


def test_roll_pose_has_phrase():
    r = random.Random(1)
    p = craft.roll_pose({"pose": {"provider": "builtin", "level": 1}}, rng=r)
    assert p and p["phrase"]


def test_play_prompt_includes_craft(tmp_path, monkeypatch):
    monkeypatch.setenv("TRAVEL_HOME", str(tmp_path))
    from travel import play
    result = play.play(dry_run=True)
    assert result["prompt"]
    # 厚默认：prompt 应带人设或构图/姿势之一
    assert result.get("framing") or result.get("pose") or "旅人" in result["prompt"]
