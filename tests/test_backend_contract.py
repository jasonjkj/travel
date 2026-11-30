# tests/test_backend_contract.py
"""出图后端注入契约（README「API/模块参考」写明的那份）：
  ImageBackend 端口签名 / SimpleBackend / ImagePoolBackend / resolve_backend 三级兜底
  + play 注入点把 refs 透传给出图后端。

全部离线、确定性：imagepool 一律用假模块替身，绝不触网、绝不碰宿主 ~/.travel。
"""
import builtins
import inspect
import sys
import types
from pathlib import Path

import pytest

from travel import image_backend as ib
from travel import play


class _FakeBackend:
    """记录调用参数的注入型后端替身。"""

    def __init__(self):
        self.calls = []

    def generate(self, prompt, *, size="portrait", n=1, negative="", refs=None):
        self.calls.append({"prompt": prompt, "size": size, "n": n,
                           "negative": negative, "refs": refs})
        return [f"fake-{i}.png" for i in range(n)]


# —— 端口签名（README「端口/契约」必须与真实代码一致）——

def test_image_backend_port_signature():
    """端口 generate 的形参名/种类/默认值 = 契约文档所写。"""
    params = inspect.signature(ib.ImageBackend.generate).parameters
    assert list(params) == ["self", "prompt", "size", "n", "negative", "refs"]
    assert params["prompt"].kind == inspect.Parameter.POSITIONAL_OR_KEYWORD
    for name in ("size", "n", "negative", "refs"):
        assert params[name].kind == inspect.Parameter.KEYWORD_ONLY, name
    assert params["size"].default == "portrait"
    assert params["n"].default == 1
    assert params["negative"].default == ""
    assert params["refs"].default is None


def test_concrete_backends_match_port_signature():
    """两个内置后端都能按契约全 kwargs 调用（端口被实现，不只是抽象）。"""
    for cls in (ib.SimpleBackend, ib.ImagePoolBackend):
        params = inspect.signature(cls.generate).parameters
        assert list(params) == ["self", "prompt", "size", "n", "negative", "refs"], cls


def test_simple_backend_full_kwargs_call(tmp_path):
    files = ib.SimpleBackend(out_dir=str(tmp_path)).generate(
        "p", size="square", n=2, negative="blur", refs={"images": ["a.jpg"]})
    assert len(files) == 2


# —— SimpleBackend：内置兜底（无后端也能跑）——

def test_simple_backend_returns_n_files(tmp_path):
    files = ib.SimpleBackend(out_dir=str(tmp_path)).generate("p", n=3)
    assert len(files) == 3
    assert all(Path(f).suffix == ".svg" for f in files)


def test_simple_backend_size_map(tmp_path):
    b = ib.SimpleBackend(out_dir=str(tmp_path))
    square = Path(b.generate("p", size="square")[0]).read_text(encoding="utf-8")
    landscape = Path(b.generate("p", size="landscape")[0]).read_text(encoding="utf-8")
    assert 'width="1024"' in square and 'height="1024"' in square
    assert 'width="1280"' in landscape and 'height="720"' in landscape


def test_simple_backend_default_out_dir_under_home_dot_travel():
    """缺省落 ~/.travel/images（与 TRAVEL_HOME 缺省一致）。"""
    assert ib.SimpleBackend().out_dir == Path.home() / ".travel" / "images"


# —— resolve_backend：注入 > ImagePool（配置可用）> Simple（兜底）——

def test_resolve_backend_returns_injected_identically():
    fake = _FakeBackend()
    assert ib.resolve_backend(fake) is fake


def test_resolve_backend_env_config_gives_imagepool_backend(monkeypatch, tmp_path):
    """装了 imagepool + 有 TRAVEL_IMAGEPOOL_CONFIG → 走 ImagePoolBackend。"""
    monkeypatch.setitem(sys.modules, "imagepool", types.ModuleType("imagepool"))
    cfg = tmp_path / "pool.json"
    cfg.write_text("{}", encoding="utf-8")
    monkeypatch.setenv("TRAVEL_IMAGEPOOL_CONFIG", str(cfg))
    backend = ib.resolve_backend()
    assert isinstance(backend, ib.ImagePoolBackend)
    assert backend.config_path == str(cfg)


def test_resolve_backend_no_imagepool_gives_simple(monkeypatch):
    real_import = builtins.__import__

    def fake_import(name, *args, **kwargs):
        if name == "imagepool":
            raise ImportError("no imagepool for test")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", fake_import)
    assert isinstance(ib.resolve_backend(), ib.SimpleBackend)


# —— ImagePoolBackend：包 imagepool 的默认适配器 ——

def test_imagepool_backend_env_config_path(monkeypatch, tmp_path):
    monkeypatch.setitem(sys.modules, "imagepool", types.ModuleType("imagepool"))
    monkeypatch.setenv("TRAVEL_IMAGEPOOL_CONFIG", str(tmp_path / "c.json"))
    assert ib.ImagePoolBackend().config_path == str(tmp_path / "c.json")


def test_imagepool_backend_raises_without_imagepool(monkeypatch):
    real_import = builtins.__import__

    def fake_import(name, *args, **kwargs):
        if name == "imagepool":
            raise ImportError("nope")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", fake_import)
    with pytest.raises(ib.BackendError):
        ib.ImagePoolBackend()


def test_imagepool_backend_forwards_refs_images_and_negative(monkeypatch, tmp_path):
    seen = {}
    fake = types.ModuleType("imagepool")
    fake.load_config = lambda config_path, runtime_path=None: {}
    fake.generate = lambda prompt, cfg, **kw: (seen.update(kw), {"urls": ["u.png"]})[1]
    monkeypatch.setitem(sys.modules, "imagepool", fake)

    cfg = tmp_path / "pool.json"
    cfg.write_text("{}", encoding="utf-8")
    out = ib.ImagePoolBackend(config_path=str(cfg)).generate(
        "p", size="portrait", n=2, negative="blur", refs={"images": ["a.jpg"]})
    assert out == ["u.png"]
    assert seen["images"] == ["a.jpg"]
    assert seen["negative"] == "blur"
    assert seen["n"] == 2


# —— 注入点贯通：play 把 refs_provider 的结果透传给出图后端 ——

def test_play_injects_refs_into_backend(tmp_path, monkeypatch):
    monkeypatch.setenv("TRAVEL_HOME", str(tmp_path))
    fake = _FakeBackend()
    play.play(image_backend=fake, refs_provider=lambda: {"portrait": "p.jpg"})
    assert fake.calls[-1]["refs"] == {"portrait": "p.jpg"}


def test_play_injects_llm_into_outfit(tmp_path, monkeypatch):
    """llm_client 注入点贯通：play 透传给穿搭生成（模型输出被采用）。"""
    monkeypatch.setenv("TRAVEL_HOME", str(tmp_path))

    def fake_llm(system, user):
        return ('{"tops":"白衬衫","bottoms":"牛仔裤","pattern":"纯色",'
                '"headwear":"","accessories":"","shoes":"帆布鞋",'
                '"palette":"主=白;辅=蓝;点缀=红"}')

    result = play.play(image_backend=_FakeBackend(), llm_client=fake_llm, dry_run=True)
    assert "白衬衫" in result["outfit"]["outfit"]
