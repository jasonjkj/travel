# tests/test_contract.py
"""routes 数据契约：包内 11 条全过 + 未知键/缺必填拒绝。"""
import pytest

import yaml

from travel import contract
from travel import paths


@pytest.mark.parametrize("route_file",
                         sorted(paths._PACKAGE_ROOT.joinpath("routes").glob("*.yaml")))
def test_all_package_routes_validate(route_file):
    data = yaml.safe_load(route_file.read_text(encoding="utf-8"))
    contract.validate_route(data, route_file.name)  # 不抛即通过


def test_unknown_top_level_key_rejected():
    with pytest.raises(contract.ContractError):
        contract.validate_route({"id": "x", "name": "x", "stops": [], "bogus": 1}, "x.yaml")


def test_unknown_stop_key_rejected():
    with pytest.raises(contract.ContractError):
        contract.validate_route(
            {"id": "x", "name": "x",
             "stops": [{"city": "A", "lat": 1, "lon": 1, "spots": [{"name": "s"}], "bogus": 1}]},
            "x.yaml")


def test_unknown_spot_key_rejected():
    with pytest.raises(contract.ContractError):
        contract.validate_route(
            {"id": "x", "name": "x",
             "stops": [{"city": "A", "lat": 1, "lon": 1,
                        "spots": [{"name": "s", "bogus": 1}]}]},
            "x.yaml")


def test_missing_required_fields_rejected():
    with pytest.raises(contract.ContractError):
        contract.validate_route({"name": "x"}, "x.yaml")  # 缺 id/stops


# —— README「routes YAML schema」边界：逐层结构校验 ——

def _good_route():
    return {"id": "x", "name": "x",
            "stops": [{"city": "A", "lat": 1, "lon": 1, "spots": [{"name": "s"}]}]}


def test_accepts_optional_keys():
    """可选键（themes/desc/continent_tags/country/lat/lon/hook）全部合法。"""
    contract.validate_route({
        "id": "x", "name": "x", "themes": ["城市"], "desc": "d", "continent_tags": ["亚洲"],
        "stops": [{"city": "A", "country": "C", "lat": 1, "lon": 1,
                   "spots": [{"name": "s", "lat": 1, "lon": 1, "hook": "h"}]}]},
        "x.yaml")  # 不抛即通过


def test_rejects_non_dict_route():
    with pytest.raises(contract.ContractError):
        contract.validate_route(["not", "a", "dict"], "x.yaml")


def test_rejects_empty_stops():
    with pytest.raises(contract.ContractError):
        contract.validate_route({"id": "x", "name": "x", "stops": []}, "x.yaml")


def test_rejects_stops_not_list():
    with pytest.raises(contract.ContractError):
        contract.validate_route({"id": "x", "name": "x", "stops": "nope"}, "x.yaml")


def test_rejects_missing_stop_required():
    with pytest.raises(contract.ContractError):
        contract.validate_route(
            {"id": "x", "name": "x", "stops": [{"city": "A"}]}, "x.yaml")  # 缺 lat/lon/spots


def test_rejects_empty_spots():
    with pytest.raises(contract.ContractError):
        contract.validate_route(
            {"id": "x", "name": "x",
             "stops": [{"city": "A", "lat": 1, "lon": 1, "spots": []}]}, "x.yaml")


def test_rejects_missing_spot_name():
    with pytest.raises(contract.ContractError):
        contract.validate_route(
            {"id": "x", "name": "x",
             "stops": [{"city": "A", "lat": 1, "lon": 1,
                        "spots": [{"hook": "h"}]}]}, "x.yaml")  # 缺 name


def test_unknown_key_message_names_the_key():
    """未知键报错契约：错误信息必须点出违规键名与位置（README 写明）。"""
    with pytest.raises(contract.ContractError) as ei:
        contract.validate_route({**_good_route(), "bogus": 1}, "x.yaml")
    msg = str(ei.value)
    assert "bogus" in msg and "未知键" in msg and "route[x.yaml]" in msg
