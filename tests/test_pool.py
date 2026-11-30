# tests/test_pool.py
"""穿搭池机制（复制自原 outfit_pool.py，只改接线）：北京时/时段/季节/景点类型 + 兜底 roll。"""
from travel import pool


def test_beijing_now_shape():
    d, h = pool.beijing_now()
    assert len(d) == 10 and 0 <= h <= 23


def test_slot_now_boundary():
    assert pool.slot_now(17) == "day"
    assert pool.slot_now(18) == "night"
    assert pool.slot_now(23) == "night"


def test_season_of():
    assert pool.season_of(1) == "春"
    assert pool.season_of(7) == "秋"   # 北半球 7 月入秋（单真源规则）


def test_scene_type():
    assert pool.scene_type("三亚海滩") == "海边"
    assert pool.scene_type("玉龙雪山") == "雪原"
    assert pool.scene_type("周庄古镇") == "古镇"
    assert pool.scene_type("随便走走") == "通用"
    assert pool.scene_type("") == "通用"


def test_load_pools_default_has_day_and_palettes():
    data = pool.load_pools()
    assert "day" in data
    assert "palettes" in data or isinstance(data.get("palettes"), list)


def test_load_pools_missing_file_returns_empty(tmp_path):
    assert pool.load_pools(str(tmp_path / "nope.yaml")) == {}


def test_roll_returns_theme_shape():
    out = pool.roll(pool.load_pools(), slot="day")
    assert "outfit" in out and "palette" in out and "reveal" in out


def test_roll_night_returns_sleepwear_shape():
    out = pool.roll(pool.load_pools(), slot="night")
    assert "outfit" in out and out["reveal"] == "medium"
