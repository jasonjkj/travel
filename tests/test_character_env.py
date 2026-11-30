"""character 路径支持 ${HERMES_HOME} 展开。"""
from pathlib import Path

from travel import character


def test_portrait_expands_hermes_home(tmp_path, monkeypatch):
    face = tmp_path / "face.jpg"
    face.write_bytes(b"\xff\xd8\xff\xd9")
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    # 把脸放到 HERMES_HOME 下相对约定路径
    rel = tmp_path / "persona" / "assets" / "identity"
    rel.mkdir(parents=True)
    target = rel / "face.jpg"
    target.write_bytes(b"\xff\xd8\xff\xd9")
    out = character.load_portrait({
        "character": {
            "portrait": "${HERMES_HOME}/persona/assets/identity/face.jpg",
        }
    })
    assert out["source"] == "override"
    assert Path(out["portrait"]) == target.resolve()
