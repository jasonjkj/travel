"""路径解析：TRAVEL_SKILL_ROOT（Skill 根）+ TRAVEL_HOME（运行态）。

优先级：
  TRAVEL_HOME env 始终可强制指定运行态根。
  否则若有 Skill 根 → <skill>/cache 作为运行态（克隆即用）。
  否则 → ~/.travel。

Skill 根：TRAVEL_SKILL_ROOT env，或从本包向上找 SKILL.md。
"""
import os
from pathlib import Path

_PACKAGE_ROOT = Path(__file__).resolve().parent
_NEUTRAL_HOME = Path.home() / ".travel"


def skill_root() -> Path | None:
    """Skill 根：仅认 TRAVEL_SKILL_ROOT（enter.py setdefault）。

    不自动向上找 SKILL.md，避免 pytest/库调用误把源码仓根当运行态。
    """
    env = os.environ.get("TRAVEL_SKILL_ROOT")
    if env:
        return Path(os.path.expanduser(env)).resolve()
    return None



def home() -> Path:
    """运行态数据根：state / album / 宿主覆盖 routes。"""
    if os.environ.get("TRAVEL_HOME"):
        return Path(os.path.expanduser(os.environ["TRAVEL_HOME"]))
    root = skill_root()
    if root is not None:
        return root / "cache"
    return _NEUTRAL_HOME


def package_data_dir() -> Path:
    return _PACKAGE_ROOT / "data"


def routes_dir() -> Path:
    """路线目录：TRAVEL_HOME/routes 存在则优先；否则包内置 routes/。"""
    host = home() / "routes"
    if host.is_dir():
        return host
    return _PACKAGE_ROOT / "routes"


def state_file() -> Path:
    return home() / "travel-state.json"


def config_file() -> Path:
    """兼容旧调用：主配置候选路径（可能尚不存在）。"""
    env = os.environ.get("TRAVEL_CONFIG")
    if env:
        return Path(os.path.expanduser(env))
    root = skill_root()
    if root is not None:
        for name in ("config.yaml", "config.yml", "config.json"):
            p = root / name
            if p.is_file():
                return p
        return root / "config.yaml"
    p = home() / "config.yaml"
    return p


def outfit_state_file() -> Path:
    return home() / "outfit-state.json"


def album_index_file() -> Path:
    return home() / "album-index.json"


def album_dir() -> Path:
    return home() / "album"


def pools_file() -> Path:
    """穿搭池：宿主 TRAVEL_HOME/pools.yaml 优先，否则包内置。"""
    host = home() / "pools.yaml"
    if host.exists():
        return host
    return package_data_dir() / "outfit-themes.yaml"


def scenic_dir() -> Path:
    return home() / "scenic"


def scenic_config_file() -> Path:
    return home() / "scenic-sources.yaml"
