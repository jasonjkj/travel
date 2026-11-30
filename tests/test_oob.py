# tests/test_oob.py
"""开箱：无 key 也能 play；产物标明 DEMO；能发现 imagepool.config.json。"""
from pathlib import Path

from travel import image_backend as ib
from travel import play


def test_simple_svg_marks_demo(tmp_path):
    b = ib.SimpleBackend(out_dir=str(tmp_path), title="杭州 · 西湖", subtitle="无出图 key → SVG 演示（非 CG）")
    f = Path(b.generate("在西湖的旅行自拍")[0])
    text = f.read_text(encoding="utf-8")
    assert "DEMO" in text
    assert "西湖" in text
    assert "非 CG" in text or "演示" in text


def test_find_imagepool_config_in_home(tmp_path, monkeypatch):
    monkeypatch.setenv("TRAVEL_HOME", str(tmp_path))
    monkeypatch.delenv("TRAVEL_SKILL_ROOT", raising=False)
    monkeypatch.delenv("TRAVEL_IMAGEPOOL_CONFIG", raising=False)
    cfg = tmp_path / "imagepool.config.json"
    cfg.write_text('{"pool_order":[],"providers":[]}', encoding="utf-8")
    assert ib.find_imagepool_config() == str(cfg.resolve())


def test_play_oob_reports_simple(tmp_path, monkeypatch):
    monkeypatch.setenv("TRAVEL_HOME", str(tmp_path))
    monkeypatch.delenv("TRAVEL_IMAGEPOOL_CONFIG", raising=False)
    monkeypatch.delenv("TRAVEL_SKILL_ROOT", raising=False)
    result = play.play()
    assert result["photo"]
    assert result["image_backend"] == "simple"
    assert result["image_note"]
    assert Path(result["photo"]).suffix == ".svg"
    assert "DEMO" in Path(result["photo"]).read_text(encoding="utf-8")
