# tests/test_paths.py
"""TRAVEL_HOME 路径解析（同族 RT_HOME 先例）。"""
from pathlib import Path

from travel import paths


def test_home_uses_travel_home_env(tmp_path, monkeypatch):
    monkeypatch.setenv("TRAVEL_HOME", str(tmp_path / "data"))
    assert paths.home() == tmp_path / "data"


def test_home_defaults_to_home_dot_travel(monkeypatch):
    monkeypatch.delenv("TRAVEL_HOME", raising=False)
    assert paths.home() == Path.home() / ".travel"


def test_home_expands_tilde(monkeypatch):
    monkeypatch.setenv("TRAVEL_HOME", "~/foo")
    assert paths.home() == Path.home() / "foo"


def test_routes_dir_prefers_host_routes(tmp_path, monkeypatch):
    host = tmp_path / "data"
    (host / "routes").mkdir(parents=True)
    (host / "routes" / "a.yaml").write_text("id: a\nname: a\nstops: []\n", encoding="utf-8")
    monkeypatch.setenv("TRAVEL_HOME", str(host))
    assert paths.routes_dir() == host / "routes"


def test_routes_dir_falls_back_to_package_routes(monkeypatch, tmp_path):
    monkeypatch.setenv("TRAVEL_HOME", str(tmp_path / "empty"))
    # tmp_path/empty/routes 不存在 → 回落包内置
    assert paths.routes_dir().is_dir()
    assert paths.routes_dir().name == "routes"


def test_state_file_under_travel_home(tmp_path, monkeypatch):
    monkeypatch.setenv("TRAVEL_HOME", str(tmp_path))
    assert paths.state_file() == tmp_path / "travel-state.json"


def test_config_file_under_travel_home(tmp_path, monkeypatch):
    monkeypatch.setenv("TRAVEL_HOME", str(tmp_path))
    assert paths.config_file() == tmp_path / "config.yaml"
