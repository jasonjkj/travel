# tests/test_enter.py
"""Skill enter 薄壳。"""
import importlib.util
import io
import json
import os
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path


def _load_enter():
    path = Path(__file__).resolve().parents[1] / "scripts" / "enter.py"
    spec = importlib.util.spec_from_file_location("travel_enter", path)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


def test_enter_play_dry_run(tmp_path, monkeypatch):
    root = Path(__file__).resolve().parents[1]
    monkeypatch.setenv("TRAVEL_SKILL_ROOT", str(root))
    monkeypatch.setenv("TRAVEL_HOME", str(tmp_path))
    enter_mod = _load_enter()
    buf = io.StringIO()
    err = io.StringIO()
    with redirect_stdout(buf), redirect_stderr(err):
        rc = enter_mod.main(["play", "--dry-run"])
    assert rc == 0
    data = json.loads(buf.getvalue())
    assert data["photo"] is None
    assert data["prompt"]
    assert os.environ.get("TRAVEL_SKILL_ROOT") == str(root)
