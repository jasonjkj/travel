"""出图端口 + 默认适配器（「内置 + 外部」：内核可独立跑，宿主可注入替换）。

三级兜底（resolve_backend）:
  1. 宿主显式注入的 ImageBackend（外部扩展，最优先）
  2. ImagePoolBackend（包 imagepool；配置路径可用时）
  3. SimpleBackend（演示明信片 SVG，保证无 key 也能跑通并看懂是演示）
"""
from __future__ import annotations

import os
import textwrap
from datetime import datetime
from pathlib import Path
from typing import Optional, Protocol


class BackendError(Exception):
    pass


class ImageBackend(Protocol):
    """出图调用契约。返回图片文件路径/URL 列表，长度 == n。"""

    def generate(self, prompt: str, *, size: str = "portrait", n: int = 1,
                 negative: str = "", refs: Optional[dict] = None) -> list[str]:
        ...


def _size_px(size: str) -> tuple[int, int]:
    return {"portrait": (720, 1280), "square": (1024, 1024),
            "landscape": (1280, 720)}.get(size, (720, 1280))


def _escape(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _wrap_lines(text: str, width: int = 18, max_lines: int = 10) -> list[str]:
    raw = " ".join((text or "").split())
    if not raw:
        return ["（无 prompt）"]
    lines = textwrap.wrap(raw, width=width) or [raw]
    if len(lines) > max_lines:
        lines = lines[: max_lines - 1] + [lines[max_lines - 1][: max(1, width - 1)] + "…"]
    return lines


def _svg(w: int, h: int, prompt: str, i: int, n: int, *, title: str = "",
         subtitle: str = "") -> str:
    """演示明信片：标明 DEMO，避免被当成坏掉的真图。"""
    title = title or "travel · 演示明信片"
    subtitle = subtitle or "无出图 key → SVG 占位（非 CG）"
    body_lines = _wrap_lines(prompt, width=20 if w < 900 else 28, max_lines=12)
    line_h = max(28, w // 28)
    start_y = int(h * 0.38)
    body = "\n".join(
        f'  <text x="50%" y="{start_y + idx * line_h}" text-anchor="middle" '
        f'font-size="{max(18, w // 32)}" fill="#1f2937" font-family="sans-serif">'
        f'{_escape(line)}</text>'
        for idx, line in enumerate(body_lines)
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}">\n'
        f'  <defs>\n'
        f'    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">\n'
        f'      <stop offset="0%" stop-color="#dbeafe"/>\n'
        f'      <stop offset="100%" stop-color="#fce7f3"/>\n'
        f'    </linearGradient>\n'
        f'  </defs>\n'
        f'  <rect width="100%" height="100%" fill="url(#bg)"/>\n'
        f'  <rect x="24" y="24" width="{w - 48}" height="{h - 48}" rx="18" '
        f'fill="#fffaf5" fill-opacity="0.88" stroke="#94a3b8" stroke-width="2"/>\n'
        f'  <text x="50%" y="92" text-anchor="middle" font-size="{max(28, w // 18)}" '
        f'font-weight="700" fill="#0f172a" font-family="sans-serif">{_escape(title)}</text>\n'
        f'  <text x="50%" y="132" text-anchor="middle" font-size="{max(18, w // 36)}" '
        f'fill="#b45309" font-family="sans-serif">{_escape(subtitle)}</text>\n'
        f'{body}\n'
        f'  <text x="50%" y="{h - 72}" text-anchor="middle" font-size="{max(16, w // 40)}" '
        f'fill="#64748b" font-family="sans-serif">'
        f'DEMO {i}/{n} · 设 ARK_API_KEY + imagepool.config.json 可真出图</text>\n'
        f'</svg>\n'
    )


class SimpleBackend:
    """演示明信片 SVG：无 provider key 时的开箱产物（明确标 DEMO）。"""

    def __init__(self, out_dir: Optional[str] = None, *, title: str = "",
                 subtitle: str = ""):
        self.out_dir = Path(out_dir) if out_dir else Path.home() / ".travel" / "images"
        self.title = title
        self.subtitle = subtitle

    def generate(self, prompt: str, *, size: str = "portrait", n: int = 1,
                 negative: str = "", refs: Optional[dict] = None) -> list[str]:
        self.out_dir.mkdir(parents=True, exist_ok=True)
        w, h = _size_px(size)
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        files = []
        for i in range(n):
            p = self.out_dir / f"simple-{stamp}-{i}.svg"
            p.write_text(
                _svg(w, h, prompt, i + 1, n, title=self.title, subtitle=self.subtitle),
                encoding="utf-8",
            )
            files.append(str(p))
        return files


def find_imagepool_config(explicit: str | None = None) -> str | None:
    """解析 imagepool 主配置路径；显式 > env > Skill/运行态约定文件名。"""
    if explicit:
        p = Path(os.path.expanduser(str(explicit)))
        if not p.is_absolute():
            bases = []
            root = None
            try:
                from travel import paths
                root = paths.skill_root()
                bases.append(paths.home())
                if root is not None:
                    bases.insert(0, root)
                    bases.append(root.parent)
            except Exception:
                pass
            bases.append(Path.cwd())
            for base in bases:
                cand = Path(base) / p
                if cand.is_file():
                    return str(cand.resolve())
        if p.is_file():
            return str(p.resolve())
        return str(p)

    env = os.environ.get("TRAVEL_IMAGEPOOL_CONFIG")
    if env:
        ep = Path(os.path.expanduser(env))
        # 兼容旧契约：env 已设即采用（文件可稍后创建；缺失由 generate 报错）
        return str(ep.resolve() if ep.exists() else ep)

    try:
        from travel import paths
        candidates = []
        root = paths.skill_root()
        if root is not None:
            candidates += [root / "imagepool.config.json", root / "config" / "imagepool.json"]
        candidates += [
            paths.home() / "imagepool.config.json",
            Path.cwd() / "imagepool.config.json",
        ]
        for c in candidates:
            if c.is_file():
                return str(c.resolve())
    except Exception:
        pass
    return None


class ImagePoolBackend:
    """真实后端：imagepool。缺配置 → BackendError（上层可回落 Simple）。"""

    name = "imagepool"

    def __init__(self, config_path: Optional[str] = None, runtime_path: Optional[str] = None,
                 out_dir: str = "."):
        try:
            import imagepool  # noqa: F401
        except ImportError:
            raise BackendError("imagepool 未安装；请 pip install imagepool，或注入自定义 ImageBackend")
        self.config_path = find_imagepool_config(config_path)
        if not self.config_path:
            raise BackendError(
                "缺少 imagepool 配置（imagepool.config.json / TRAVEL_IMAGEPOOL_CONFIG）；"
                "开箱可先看 examples/imagepool.config.json，或走 SimpleBackend 演示")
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
        return SimpleBackend()
