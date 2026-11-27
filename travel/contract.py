"""routes 数据契约：字段由引擎独家定义，未知键报错（「未知键=PackError」哲学）。"""
ROUTE_KEYS = {"id", "name", "themes", "desc", "continent_tags", "stops"}
STOP_KEYS = {"city", "country", "lat", "lon", "spots"}
SPOT_KEYS = {"name", "lat", "lon", "hook"}
ROUTE_REQUIRED = {"id", "name", "stops"}
STOP_REQUIRED = {"city", "lat", "lon", "spots"}
SPOT_REQUIRED = {"name"}


class ContractError(Exception):
    pass


def _unknown(keys, allowed, where):
    bad = keys - allowed
    if bad:
        raise ContractError(f"{where} 含未知键: {sorted(bad)}（允许: {sorted(allowed)}）")


def _missing(keys, required, where):
    miss = required - keys
    if miss:
        raise ContractError(f"{where} 缺必填键: {sorted(miss)}")


def validate_route(data: dict, name: str = "?") -> None:
    """校验单条路线；违规抛 ContractError。"""
    if not isinstance(data, dict):
        raise ContractError(f"{name}: 路线必须是 dict")
    where = f"route[{name}]"
    _unknown(set(data.keys()), ROUTE_KEYS, where)
    _missing(set(data.keys()), ROUTE_REQUIRED, where)
    stops = data["stops"]
    if not isinstance(stops, list) or not stops:
        raise ContractError(f"{where}: stops 必须是非空列表")
    for i, stop in enumerate(stops):
        swhere = f"{where}.stops[{i}]"
        _unknown(set(stop.keys()), STOP_KEYS, swhere)
        _missing(set(stop.keys()), STOP_REQUIRED, swhere)
        spots = stop["spots"]
        if not isinstance(spots, list) or not spots:
            raise ContractError(f"{swhere}: spots 必须是非空列表")
        for j, spot in enumerate(spots):
            pwhere = f"{swhere}.spots[{j}]"
            _unknown(set(spot.keys()), SPOT_KEYS, pwhere)
            _missing(set(spot.keys()), SPOT_REQUIRED, pwhere)
