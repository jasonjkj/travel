# tests/test_image_backend.py
"""ImageBackend 端口 + SimpleBackend 内置简单图 + ImagePoolBackend 默认适配器 + resolve_backend。"""
import builtins
import sys
import types
from pathlib import Path

from travel import image_backend as ib


def test_simple_backend_generates_svg_files(tmp_path):
    b = ib.SimpleBackend(out_dir=str(tmp_path))
    files = b.generate("test prompt", n=2)
    assert len(files) == 2
    for f in files:
        p = Path(f)
        assert p.exists()
        assert p.suffix == ".svg"
        assert "test prompt" in p.read_text(encoding="utf-8")


def test_simple_backend_size_portrait(tmp_path):
    b = ib.SimpleBackend(out_dir=str(tmp_path))
    f = b.generate("x", size="portrait")[0]
    assert 'width="720"' in Path(f).read_text(encoding="utf-8")


def test_simple_backend_escapes_xml(tmp_path):
    b = ib.SimpleBackend(out_dir=str(tmp_path))
    f = b.generate("<b> & x")[0]
    content = Path(f).read_text(encoding="utf-8")
    assert "&lt;b&gt;" in content


def test_resolve_backend_prefers_injected():
    class Fake:
        def generate(self, *a, **k):
            return ["fake.png"]

    assert ib.resolve_backend(Fake()) is not None


def test_resolve_backend_falls_back_to_simple_when_no_imagepool(monkeypatch):
    real_import = builtins.__import__

    def fake_import(name, *args, **kwargs):
        if name == "imagepool":
            raise ImportError("no imagepool for test")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", fake_import)
    backend = ib.resolve_backend()
    assert isinstance(backend, ib.SimpleBackend)


def test_image_pool_backend_calls_imagepool(monkeypatch, tmp_path):
    calls = {}

    def fake_load_config(config_path, runtime_path=None):
        calls["config"] = (config_path, runtime_path)
        return {"providers": [], "pool_order": []}

    def fake_generate(prompt, cfg, **kw):
        calls["gen"] = (prompt, kw)
        return {"urls": ["u1.png"]}

    fake = types.ModuleType("imagepool")
    fake.load_config = fake_load_config
    fake.generate = fake_generate
    monkeypatch.setitem(sys.modules, "imagepool", fake)

    cfg = tmp_path / "pool.json"
    cfg.write_text("{}", encoding="utf-8")
    b = ib.ImagePoolBackend(config_path=str(cfg))
    out = b.generate("hello", size="square", n=1)
    assert out == ["u1.png"]
    assert calls["gen"][0] == "hello"
    assert calls["gen"][1]["size"] == "square"


def test_image_pool_backend_requires_config(monkeypatch):
    fake = types.ModuleType("imagepool")
    monkeypatch.setitem(sys.modules, "imagepool", fake)
    try:
        ib.ImagePoolBackend()
        raise AssertionError("should have raised BackendError")
    except ib.BackendError:
        pass


def test_resolve_backend_falls_back_when_no_pool_config(monkeypatch, tmp_path):
    """imagepool 已装但无配置 → resolve_backend 回落 SimpleBackend（内核独立跑）。"""
    fake = types.ModuleType("imagepool")
    monkeypatch.setitem(sys.modules, "imagepool", fake)
    monkeypatch.delenv("TRAVEL_IMAGEPOOL_CONFIG", raising=False)
    backend = ib.resolve_backend()
    assert isinstance(backend, ib.SimpleBackend)


def test_image_pool_backend_error_propagates(monkeypatch, tmp_path):
    fake = types.ModuleType("imagepool")
    fake.load_config = lambda config_path, runtime_path=None: {"providers": []}
    fake.generate = lambda prompt, cfg, **kw: {"error": "provider exhausted"}
    monkeypatch.setitem(sys.modules, "imagepool", fake)

    cfg = tmp_path / "pool.json"
    cfg.write_text("{}", encoding="utf-8")
    b = ib.ImagePoolBackend(config_path=str(cfg))
    try:
        b.generate("x")
        raise AssertionError("should have raised BackendError")
    except ib.BackendError as e:
        assert "exhausted" in str(e)
