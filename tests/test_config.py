# tests/test_config.py
"""daily_quota 配置加载（缺省 2，兼容 SELFIE_LIMIT）。"""
import pytest

from travel import config


def test_default_quota_when_no_config(tmp_path, monkeypatch):
    monkeypatch.setenv("TRAVEL_HOME", str(tmp_path / "nodata"))
    assert config.load_quota() == 2


def test_quota_from_config_yaml(tmp_path, monkeypatch):
    (tmp_path / "config.yaml").write_text("daily_quota: 3\n", encoding="utf-8")
    monkeypatch.setenv("TRAVEL_HOME", str(tmp_path))
    monkeypatch.delenv("TRAVEL_SKILL_ROOT", raising=False)
    monkeypatch.delenv("TRAVEL_CONFIG", raising=False)
    assert config.load_quota() == 3


def test_quota_default_when_key_missing(tmp_path, monkeypatch):
    (tmp_path / "config.yaml").write_text("other: 1\n", encoding="utf-8")
    monkeypatch.setenv("TRAVEL_HOME", str(tmp_path))
    monkeypatch.delenv("TRAVEL_SKILL_ROOT", raising=False)
    monkeypatch.delenv("TRAVEL_CONFIG", raising=False)
    assert config.load_quota() == 2


def test_quota_rejects_invalid(tmp_path, monkeypatch):
    (tmp_path / "config.yaml").write_text("daily_quota: -1\n", encoding="utf-8")
    monkeypatch.setenv("TRAVEL_HOME", str(tmp_path))
    monkeypatch.delenv("TRAVEL_SKILL_ROOT", raising=False)
    monkeypatch.delenv("TRAVEL_CONFIG", raising=False)
    with pytest.raises(config.ConfigError):
        config.load_quota()
