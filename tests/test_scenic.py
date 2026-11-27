"""travel.scenic 兼容壳冒烟（实现在 imagepool/scenic，引擎细节用例在 imagepool 侧）。

imagepool 是 optional extra：没装就跳过（`pip install "travel[imagepool]"` 后可跑）。
"""
import pytest

ip_scenic = pytest.importorskip("imagepool.scenic", reason="需要 optional extra: travel[imagepool]")
import travel.scenic as scenic  # noqa: E402


def test_modules_same_source():
    assert scenic.engine is ip_scenic.engine
    assert scenic.sources is ip_scenic.sources


def test_contract_same_source():
    assert scenic.Candidate is ip_scenic.Candidate
    assert scenic.ConfigError is ip_scenic.ConfigError
    assert scenic.ProviderError is ip_scenic.ProviderError
    assert scenic.ScenicError is ip_scenic.ScenicError


def test_all_exports_unchanged():
    assert sorted(scenic.__all__) == sorted(
        ["Candidate", "ConfigError", "ProviderError", "ScenicError", "engine", "sources"])


def test_iter_candidates_usable(monkeypatch):
    # 假 provider 走内置表注入，跑通「壳 → 引擎实现 → 候选归一化」一段
    monkeypatch.setitem(scenic.engine._BUILTINS, "fake",
                        lambda q, c, o: ["http://x.example/1.jpg",
                                         {"ref": "/tmp/x.jpg", "local": True}])
    cfg = {"chain": ["fake"], "providers": {"fake": {"entry": "builtin:fake"}}}
    cands = list(scenic.engine.iter_candidates("q", {}, cfg))
    assert [c.ref for c in cands] == ["http://x.example/1.jpg", "/tmp/x.jpg"]
    assert cands[1].local is True and cands[1].source == "fake"
