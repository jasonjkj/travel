# tests/test_refs.py
"""参考图注入：缺省纯文生图，provider 优先。"""
from travel import refs


def test_default_empty():
    assert refs.load_refs() == {}


def test_provider_supplies():
    assert refs.load_refs(lambda: {"portrait": "p.jpg"}) == {"portrait": "p.jpg"}


def test_provider_empty_falls_back():
    assert refs.load_refs(lambda: {}) == {}
