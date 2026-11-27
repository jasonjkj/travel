# tests/test_route_state.py
"""route_state 报站/推进/轮转单测（不碰真实 state，mock save_state 与 stdout）。

重点回归：
- current 跨天自动推进、当天不推进
- advance 每日一城锁、跨天放行、路线轮转
- daily_quota 配置生效（替代硬编码 SELFIE_LIMIT=2）
- load_routes 数据契约违规上抛 ContractError
"""
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

from travel import config, contract, paths
from travel import route_state as mod

TODAY = date.today().isoformat()
YESTERDAY = (date.today() - timedelta(days=1)).isoformat()


def make_routes():
    return [
        {"id": "r1", "name": "一线路", "themes": [], "stops": [
            {"city": "A1", "lat": 1, "lon": 1, "spots": [{"name": "s"}]},
            {"city": "A2", "lat": 1, "lon": 1, "spots": [{"name": "s"}]},
        ]},
        {"id": "r2", "name": "二线路", "themes": [], "stops": [
            {"city": "B1", "lat": 1, "lon": 1, "spots": [{"name": "s"}]},
        ]},
    ]


def base_state(route_idx=0, stop_idx=0, city_date=TODAY):
    return {"route_idx": route_idx,
            "route_id": make_routes()[route_idx]["id"],
            "stop_idx": stop_idx,
            "city_key": f"{route_idx}:{stop_idx}",
            "city_date": city_date,
            "daily_broadcast": {}}


class CurrentAutoAdvanceTest(unittest.TestCase):
    """current：跨天自动推进，当天不推进。"""

    def setUp(self):
        self.routes = make_routes()

    def _current(self, state):
        buf = io.StringIO()
        with redirect_stdout(buf), patch.object(mod, "save_state") as self.save:
            mod.cmd_current(self.routes, dict(state))
        return json.loads(buf.getvalue())

    def test_state_file_name(self):
        self.assertEqual(paths.state_file().name, "travel-state.json")

    def test_cross_day_current_advances_to_next_stop(self):
        state = base_state(route_idx=0, stop_idx=0, city_date=YESTERDAY)
        out = self._current(state)
        self.assertEqual(out["city"], "A2")
        self.assertEqual(out["position"].split()[1], "2/2")
        self.assertEqual(self.save.call_count, 1)
        saved = self.save.call_args[0][0]
        self.assertEqual(saved["stop_idx"], 1)
        self.assertEqual(saved["city_key"], "0:1")
        self.assertEqual(saved["city_date"], TODAY)

    def test_same_day_current_does_not_advance(self):
        state = base_state(route_idx=0, stop_idx=0, city_date=TODAY)
        out = self._current(state)
        self.assertEqual(out["city"], "A1")
        self.assertEqual(self.save.call_count, 0)

    def test_cross_day_current_rolls_route(self):
        state = base_state(route_idx=0, stop_idx=1, city_date=YESTERDAY)
        out = self._current(state)
        self.assertEqual(self.save.call_count, 1)
        saved = self.save.call_args[0][0]
        self.assertEqual(saved["route_idx"], 1)
        self.assertEqual(saved["route_id"], "r2")
        self.assertEqual(saved["stop_idx"], 0)
        self.assertEqual(saved["city_key"], "1:0")
        self.assertEqual(out["city"], "B1")


class AdvanceDailyLockTest(unittest.TestCase):
    """advance 每日一城锁。"""

    def setUp(self):
        self.routes = make_routes()

    def test_same_day_advance_blocked(self):
        state = base_state(route_idx=0, stop_idx=0, city_date=TODAY)
        res = mod.advance(self.routes, dict(state))
        self.assertTrue(res["stayed"])
        self.assertEqual(res["state"]["stop_idx"], 0)

    def test_next_day_advance_allowed(self):
        state = base_state(route_idx=0, stop_idx=0, city_date=YESTERDAY)
        res = mod.advance(self.routes, dict(state))
        self.assertFalse(res["stayed"])
        self.assertEqual(res["state"]["stop_idx"], 1)
        self.assertEqual(res["state"]["city_date"], TODAY)


class RouteRotationTest(unittest.TestCase):
    """advance 轮转。"""

    def setUp(self):
        self.routes = make_routes()

    def test_last_stop_advance_rolls_next_route(self):
        state = base_state(route_idx=0, stop_idx=1, city_date=YESTERDAY)
        res = mod.advance(self.routes, dict(state))
        self.assertEqual(res["state"]["route_idx"], 1)
        self.assertEqual(res["state"]["route_id"], "r2")
        self.assertEqual(res["state"]["stop_idx"], 0)

    def test_last_route_last_stop_wraps_to_first_route(self):
        state = base_state(route_idx=1, stop_idx=0, city_date=YESTERDAY)
        res = mod.advance(self.routes, dict(state))
        self.assertEqual(res["state"]["route_idx"], 0)
        self.assertEqual(res["state"]["route_id"], "r1")
        self.assertEqual(res["state"]["stop_idx"], 0)


class QuotaConfigTest(unittest.TestCase):
    """daily_quota 配置生效：get_current/inc-selfie 使用配置值而非硬编码 2。"""

    def setUp(self):
        self.routes = make_routes()

    def _inc(self, state, quota):
        buf = io.StringIO()
        with redirect_stdout(buf), \
             patch.object(config, "load_quota", return_value=quota), \
             patch.object(mod, "save_state"):
            mod.cmd_inc_selfie(dict(state))
        return json.loads(buf.getvalue())

    def test_custom_quota_used_in_inc_selfie(self):
        state = base_state()
        out = self._inc(state, quota=5)
        self.assertEqual(out["selfie_count"], 1)
        self.assertEqual(out["selfie_remaining"], 4)

    def test_remaining_reflects_custom_quota(self):
        state = {"selfie_count": 2}
        out = self._inc(state, quota=2)
        self.assertEqual(out["selfie_remaining"], 0)

    def test_quota_in_get_current(self):
        state = base_state()
        with patch.object(config, "load_quota", return_value=3):
            cur = mod.get_current(self.routes, state)
        self.assertEqual(cur["selfie_remaining"], 3)


class ContractIntegrationTest(unittest.TestCase):
    """load_routes 遇未知键 → ContractError 上抛（CLI 层捕获打印退出 1）。"""

    def test_load_routes_rejects_bad_yaml(self):
        with tempfile.TemporaryDirectory() as td:
            bad = Path(td) / "bad.yaml"
            bad.write_text(
                "id: x\nname: x\nbogus: 1\nstops:\n  - city: A\n    lat: 1\n    lon: 1\n"
                "    spots:\n      - name: s\n",
                encoding="utf-8")
            with patch.object(paths, "routes_dir", return_value=Path(td)):
                with self.assertRaises(contract.ContractError):
                    mod.load_routes()


if __name__ == "__main__":
    unittest.main()
