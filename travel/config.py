"""配置：daily_quota（每日自拍配额，兼容原 SELFIE_LIMIT=2 语义）。"""
from pathlib import Path

import yaml

from travel import paths

DEFAULT_QUOTA = 2


class ConfigError(Exception):
    pass


def load_quota(config_file: Path | None = None) -> int:
    """读取 daily_quota：TRAVEL_HOME/config.yaml 可选；缺省 2。非负整数校验。"""
    file = Path(config_file) if config_file else paths.config_file()
    if not file.exists():
        return DEFAULT_QUOTA
    data = yaml.safe_load(file.read_text(encoding="utf-8")) or {}
    quota = data.get("daily_quota")
    if quota is None:
        return DEFAULT_QUOTA
    if not isinstance(quota, int) or isinstance(quota, bool) or quota < 0:
        raise ConfigError(f"daily_quota 必须是非负整数，得到: {quota!r}")
    return quota
