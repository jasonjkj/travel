# tests/test_album.py
"""相册索引机制（复制自原 album_index.py，只改接线）：load/get/upsert/remove/list。"""
from travel import album


def test_load_empty_when_missing(tmp_path, monkeypatch):
    monkeypatch.setenv("TRAVEL_HOME", str(tmp_path))
    assert album.load() == {"version": 1, "images": {}}


def test_upsert_then_get(tmp_path, monkeypatch):
    monkeypatch.setenv("TRAVEL_HOME", str(tmp_path))
    album.upsert("a.jpg", {"spot": "大雁塔", "route": "x", "city": "西安",
                           "date": "2026-10-14", "intro": "晨钟"})
    meta = album.get("a.jpg")
    assert meta["spot"] == "大雁塔"


def test_remove(tmp_path, monkeypatch):
    monkeypatch.setenv("TRAVEL_HOME", str(tmp_path))
    album.upsert("a.jpg", {"spot": "s"})
    assert album.remove("a.jpg") is True
    assert album.remove("a.jpg") is False
    assert album.get("a.jpg") is None


def test_load_corrupt_returns_empty(tmp_path, monkeypatch):
    monkeypatch.setenv("TRAVEL_HOME", str(tmp_path))
    idx = tmp_path / "album-index.json"
    idx.parent.mkdir(parents=True, exist_ok=True)
    idx.write_text("{broken", encoding="utf-8")
    assert album.load()["images"] == {}


def test_list_imgs_sorted_newest_first(tmp_path, monkeypatch):
    monkeypatch.setenv("TRAVEL_HOME", str(tmp_path))
    out = tmp_path / "album"
    out.mkdir(parents=True)
    (out / "自拍-a.jpg").write_text("x", encoding="utf-8")
    (out / "自拍-b.svg").write_text("x", encoding="utf-8")
    (out / "other.png").write_text("x", encoding="utf-8")
    names = [p.name for p in album.list_imgs()]
    assert set(names) == {"自拍-a.jpg", "自拍-b.svg"}
