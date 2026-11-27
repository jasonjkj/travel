"""路径解析：TRAVEL_HOME 环境变量优先，缺省回落 ~/.travel。

TRAVEL_HOME = 旅游数据根目录，部署时指向既有数据目录即可平滑接管：
  routes/           路线数据（外部覆盖优先，缺省回落包内置默认数据）
  travel-state.json 运行态存档
  config.yaml       配置（daily_quota 等）
"""
import os
from pathlib import Path

_PACKAGE_ROOT = Path(__file__).resolve().parent


def home() -> Path:
    """数据根：TRAVEL_HOME env 优先（expanduser），缺省 ~/.travel。"""
    return Path(os.path.expanduser(os.environ.get("TRAVEL_HOME") or "~/.travel"))


def routes_dir() -> Path:
    """路线目录：TRAVEL_HOME/routes 存在则优先（外部覆盖）；否则回落包内置 routes/。"""
    host = home() / "routes"
    if host.is_dir():
        return host
    return _PACKAGE_ROOT / "routes"


def state_file() -> Path:
    return home() / "travel-state.json"


def config_file() -> Path:
    return home() / "config.yaml"


def outfit_state_file() -> Path:
    return home() / "outfit-state.json"


def album_index_file() -> Path:
    return home() / "album-index.json"


def album_dir() -> Path:
    """出图落盘目录：TRAVEL_HOME/album。"""
    return home() / "album"


def pools_file() -> Path:
    """穿搭池数据：TRAVEL_HOME/pools.yaml 优先，缺省回落包内置 data/outfit-themes.yaml。"""
    host = home() / "pools.yaml"
    if host.exists():
        return host
    return _PACKAGE_ROOT / "data" / "outfit-themes.yaml"


def scenic_dir() -> Path:
    """真景图落库根：TRAVEL_HOME/scenic。"""
    return home() / "scenic"


def scenic_config_file() -> Path:
    """scenic provider 链配置：TRAVEL_HOME/scenic-sources.yaml。"""
    return home() / "scenic-sources.yaml"
