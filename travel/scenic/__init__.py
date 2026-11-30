"""scenic — 真景图 provider 链（兼容透传壳）。

真源已迁 `imagepool/scenic`（imagepool 的「检索」通道）；本包仅兼容透传，
保持 `from travel.scenic import engine` 等旧调用点零改动可用。
"""

from imagepool.scenic import (
    Candidate,
    ConfigError,
    ProviderError,
    ScenicError,
    engine,
    sources,
)

__all__ = [
    "Candidate",
    "ConfigError",
    "ProviderError",
    "ScenicError",
    "engine",
    "sources",
]
