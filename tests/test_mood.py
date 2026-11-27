# tests/test_mood.py
"""情绪槽：缺省随机，provider 优先。"""
from travel import mood


def test_default_in_moods():
    assert mood.roll_mood() in mood.MOODS


def test_provider_supplies():
    assert mood.roll_mood(lambda: "紧张") == "紧张"


def test_provider_empty_falls_back():
    assert mood.roll_mood(lambda: "") in mood.MOODS
