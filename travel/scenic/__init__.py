"""scenic — 真景图 provider 链（兼容透传壳）。

实现在 `imagepool/scenic`（imagepool 的「检索」通道）；本包仅透传，保持
`from travel.scenic import engine` 这类调用点零改动可用。

需要 imagepool：`pip install "travel[imagepool]"`。
"""

try:
    from imagepool.scenic import (
        Candidate,
        ConfigError,
        ProviderError,
        ScenicError,
        engine,
        sources,
    )
except ModuleNotFoundError as exc:  # 未装 optional extra
    raise ModuleNotFoundError(
        'travel.scenic 需要 imagepool：pip install "travel[imagepool]"'
    ) from exc

__all__ = [
    "Candidate",
    "ConfigError",
    "ProviderError",
    "ScenicError",
    "engine",
    "sources",
]
