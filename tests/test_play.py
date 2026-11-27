# tests/test_play.py
"""玩法循环：零配置闭环（出图+相册）与 dry-run。"""
import io
import json
from contextlib import redirect_stdout

from travel import album, play


def test_play_zero_config_closes_loop(tmp_path, monkeypatch):
    """零配置闭环：SimpleBackend 出图 + 随机情绪 + 内置模板 + 规则兜底穿搭 + 相册记录。"""
    monkeypatch.setenv("TRAVEL_HOME", str(tmp_path))

    class FakeBackend:
        def generate(self, prompt, *, size="portrait", n=1, negative="", refs=None):
            out = tmp_path / "album"
            out.mkdir(parents=True, exist_ok=True)
            f = out / "自拍-测试.svg"
            f.write_text(prompt, encoding="utf-8")
            return [str(f)]

    result = play.play(image_backend=FakeBackend(), mood_provider=lambda: "轻松")
    assert result["photo"]          # 有图
    assert result["station"]["spot"]  # 有当前站
    assert result["outfit"]["outfit"]  # 有穿搭
    assert result["mood"] == "轻松"
    assert album.load()["images"]   # 相册索引已落盘


def test_play_dry_run_no_photo(tmp_path, monkeypatch):
    monkeypatch.setenv("TRAVEL_HOME", str(tmp_path))
    result = play.play(dry_run=True)
    assert result["photo"] is None
    assert result["station"]["spot"]


def test_play_main_prints_json(tmp_path, monkeypatch):
    monkeypatch.setenv("TRAVEL_HOME", str(tmp_path))
    buf = io.StringIO()
    with redirect_stdout(buf):
        rc = play.main(["--dry-run"])
    assert rc == 0
    data = json.loads(buf.getvalue())
    assert "station" in data and "outfit" in data


def test_checkin_brief_returns_combo(tmp_path, monkeypatch):
    """组合产出 BFF：一次返回 station+outfit+mood+city/spot/hook，不推进不出图。"""
    monkeypatch.setenv("TRAVEL_HOME", str(tmp_path))
    result = play.checkin_brief(mood_provider=lambda: "轻松")
    assert result["station"]["spot"]
    assert result["outfit"]["outfit"]
    assert result["mood"] == "轻松"
    assert result["city"] == result["station"]["city"]
    assert result["spot"] == result["station"]["spot"]


def test_checkin_brief_main_prints_json(tmp_path, monkeypatch):
    monkeypatch.setenv("TRAVEL_HOME", str(tmp_path))
    buf = io.StringIO()
    with redirect_stdout(buf):
        rc = play.main(["--brief"])
    assert rc == 0
    data = json.loads(buf.getvalue())
    assert data["station"]["spot"]
    assert data["outfit"]["outfit"]
    assert "mood" in data
