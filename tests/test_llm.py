# tests/test_llm.py
"""LLM 注入：OpenAI 兼容 + env + 缺省 None 回退。"""
import json

from travel import llm


def test_chat_returns_none_when_not_configured(monkeypatch):
    monkeypatch.delenv("TRAVEL_LLM_BASE_URL", raising=False)
    monkeypatch.delenv("TRAVEL_LLM_API_KEY", raising=False)
    assert llm.chat("system", "user") is None


def test_chat_parses_content(monkeypatch):
    captured = {}

    class FakeResp:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            return json.dumps({"choices": [{"message": {"content": "你好"}}]}).encode()

    def fake_urlopen(req, timeout=30):
        captured["body"] = json.loads(req.data.decode())
        captured["url"] = req.full_url
        captured["auth"] = req.get_header("Authorization")
        return FakeResp()

    monkeypatch.setattr(llm.urllib.request, "urlopen", fake_urlopen)
    out = llm.chat("sys", "usr", base_url="https://x/v1", api_key="k", model="m1")
    assert out == "你好"
    assert captured["body"]["model"] == "m1"
    assert captured["url"] == "https://x/v1/chat/completions"
    assert captured["auth"] == "Bearer k"


def test_chat_returns_none_on_http_error(monkeypatch):
    class Boom(Exception):
        pass

    def fake_urlopen(req, timeout=30):
        raise Boom("500")

    monkeypatch.setattr(llm.urllib.request, "urlopen", fake_urlopen)
    assert llm.chat("sys", "usr", base_url="https://x/v1", api_key="k") is None


def test_chat_env_injection(monkeypatch):
    monkeypatch.setenv("TRAVEL_LLM_BASE_URL", "https://env/v1")
    monkeypatch.setenv("TRAVEL_LLM_API_KEY", "envkey")
    monkeypatch.setenv("TRAVEL_LLM_MODEL", "env-model")
    captured = {}

    class FakeResp:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            return json.dumps({"choices": [{"message": {"content": "ok"}}]}).encode()

    def fake_urlopen(req, timeout=30):
        captured["body"] = json.loads(req.data.decode())
        return FakeResp()

    monkeypatch.setattr(llm.urllib.request, "urlopen", fake_urlopen)
    assert llm.chat("sys", "usr") == "ok"
    assert captured["body"]["model"] == "env-model"
