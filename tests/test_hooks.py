# tests/test_hooks.py
"""before_prompt / after_image 切口。"""
from pathlib import Path

from travel import hooks, play


def test_before_prompt_append(tmp_path, monkeypatch):
    monkeypatch.setenv("TRAVEL_HOME", str(tmp_path))

    def enrich(ctx):
        return {"prompt_append": ["天气：小雨 18°C", "色调：冷青"], "extras": {"weather": "小雨"}}

    result = play.play(dry_run=True, hooks_before_prompt=enrich)
    assert "小雨 18°C" in result["prompt"]
    assert "冷青" in result["prompt"]
    assert result["extras"]["weather"] == "小雨"


def test_after_image_can_replace_photo(tmp_path, monkeypatch):
    monkeypatch.setenv("TRAVEL_HOME", str(tmp_path))
    alt = tmp_path / "alt.svg"
    alt.write_text("<svg/>", encoding="utf-8")

    def after(ctx):
        return {"photo": str(alt)}

    class Fake:
        def generate(self, *a, **k):
            p = tmp_path / "album" / "a.svg"
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("x", encoding="utf-8")
            return [str(p)]

    result = play.play(image_backend=Fake(), hooks_after_image=after)
    assert Path(result["photo"]) == alt.resolve() or result["photo"] == str(alt)


def test_resolve_file_entry(tmp_path):
    mod = tmp_path / "myhook.py"
    mod.write_text(
        "def before_prompt(ctx):\n    return {'prompt_append': ['道具：伞']}\n",
        encoding="utf-8",
    )
    fn = hooks.resolve_entry(f"{mod}:before_prompt")
    assert fn({"prompt": "a"})["prompt_append"] == ["道具：伞"]
