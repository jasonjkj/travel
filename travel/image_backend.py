"""出图端口 + 默认适配器（「内置 + 外部」：内核可独立跑，调用方可注入替换）。

三级兜底（resolve_backend）:
  1. 调用方显式注入的 ImageBackend（外部扩展，最优先）
  2. ImagePoolBackend（包 imagepool，可选依赖；装了即用，机制通用零集成耦合）
  3. SimpleBackend（内置简单图，纯 stdlib 生成 SVG 占位图，保证无后端也能跑通）
"""
import os
from datetime import datetime
from pathlib import Path
from typing import Optional, Protocol


class BackendError(Exception):
    pass


class ImageBackend(Protocol):
    """出图调用契约（核内端口，不绑任何具体后端）。返回图片文件路径/URL 列表，长度 == n。"""

    def generate(self, prompt: str, *, size: str = "portrait", n: int = 1,
                 negative: str = "", refs: Optional[dict] = None) -> list[str]:
        ...


def _size_px(size: str) -> tuple[int, int]:
    return {"portrait": (720, 1280), "square": (1024, 1024),
            "landscape": (1280, 720)}.get(size, (720, 1280))


def _escape(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _svg(w: int, h: int, prompt: str, i: int, n: int) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}">\n'
        f'  <rect width="100%" height="100%" fill="#f3f4f6"/>\n'
        f'  <text x="50%" y="50%" text-anchor="middle" font-size="{w // 18}" '
        f'fill="#374151" font-family="sans-serif">{_escape(prompt)}</text>\n'
        f'  <text x="50%" y="62%" text-anchor="middle" font-size="{w // 40}" '
        f'fill="#9ca3af" font-family="sans-serif">simple {i}/{n}</text>\n'
        f'</svg>\n'
    )


class SimpleBackend:
    """内置简单图：纯 stdlib 生成 SVG 占位图，保证内核可独立跑通出图环节。"""

    def __init__(self, out_dir: Optional[str] = None):
        self.out_dir = Path(out_dir) if out_dir else Path.home() / ".travel" / "images"

    def generate(self, prompt: str, *, size: str = "portrait", n: int = 1,
                 negative: str = "", refs: Optional[dict] = None) -> list[str]:
        self.out_dir.mkdir(parents=True, exist_ok=True)
        w, h = _size_px(size)
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        files = []
        for i in range(n):
            p = self.out_dir / f"simple-{stamp}-{i}.svg"
            p.write_text(_svg(w, h, prompt, i + 1, n), encoding="utf-8")
            files.append(str(p))
        return files


class ImagePoolBackend:
    """默认真实后端：包 imagepool（可选依赖），需要调用方提供配置路径。

    config_path：imagepool 主配置 JSON（由调用方注入，或用 env TRAVEL_IMAGEPOOL_CONFIG）。
    缺配置 → BackendError（resolve_backend 会回落 SimpleBackend，保证内核可独立跑）。
    """

    def __init__(self, config_path: Optional[str] = None, runtime_path: Optional[str] = None,
                 out_dir: str = "."):
        try:
            import imagepool  # noqa: F401
        except ImportError:
            raise BackendError("imagepool 未安装；请 pip install imagepool，或注入自定义 ImageBackend")
        self.config_path = config_path or os.environ.get("TRAVEL_IMAGEPOOL_CONFIG")
        if not self.config_path:
            raise BackendError(
                "缺少 imagepool 配置（config_path 或 env TRAVEL_IMAGEPOOL_CONFIG）；"
                "零配置请用 SimpleBackend 或注入自定义 ImageBackend")
        self.runtime_path = runtime_path
        self.out_dir = out_dir

    def generate(self, prompt: str, *, size: str = "portrait", n: int = 1,
                 negative: str = "", refs: Optional[dict] = None) -> list[str]:
        import imagepool
        cfg = imagepool.load_config(self.config_path, self.runtime_path)
        images = (refs or {}).get("images")
        result = imagepool.generate(prompt, cfg, out_dir=self.out_dir, size=size,
                                    n=n, negative=negative, images=images)
        if "error" in result:
            raise BackendError(result["error"])
        return list(result.get("urls", []))


def resolve_backend(backend: Optional[ImageBackend] = None) -> ImageBackend:
    """注入 > ImagePool（配置可用时）> Simple（兜底）。"""
    if backend is not None:
        return backend
    try:
        import imagepool  # noqa: F401
    except ImportError:
        return SimpleBackend()
    try:
        return ImagePoolBackend()
    except BackendError:
        # imagepool 已装但无配置 → 回落内置简单图（内核缺后端不瘫）
        return SimpleBackend()
