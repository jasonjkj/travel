"""旅行路线状态机（报站推进）—— 机制都在包内，调用方只设 TRAVEL_HOME。

状态文件: <TRAVEL_HOME>/travel-state.json（缺省 ~/.travel/travel-state.json）
路线数据: <TRAVEL_HOME>/routes/*.yaml（缺省回落包内置 travel/routes/）

接口（打印 JSON 到 stdout，返回码 0=成功 1=失败）:
  route-state.py current                # 当前站（route/city/spot/hook/position + 自拍余额）
  route-state.py advance                # 报当前站 + 推进（每日一城锁，路线结束自动接下一条）
  route-state.py switch [route_id]      # 切换路线（不传则随机）
  route-state.py daily                  # 今日是否已播报
  route-state.py mark-daily             # 标记今日已播报
  route-state.py inc-selfie             # 自拍计数 +1（上限 daily_quota）
  route-state.py reset-selfie           # 重置自拍计数
"""
import json
import os
import random
import sys
from datetime import date, datetime

from travel import config, contract, paths

TODAY = date.today().isoformat()


def quota() -> int:
    """每日自拍配额（daily_quota，缺省 2，兼容原 SELFIE_LIMIT）。"""
    return config.load_quota()


def load_routes():
    """加载所有路线 yaml（按文件名排序固定顺序），逐条做数据契约校验。"""
    try:
        import yaml
    except ImportError:
        print("error: PyYAML 未安装（pip3 install pyyaml）", file=sys.stderr)
        sys.exit(1)
    routes_dir = paths.routes_dir()
    files = sorted(routes_dir.glob("*.yaml"))
    if not files:
        print(f"error: 路线目录 {routes_dir} 下无 yaml 文件", file=sys.stderr)
        sys.exit(1)
    routes = []
    for f in files:
        with open(f, encoding="utf-8") as fp:
            data = yaml.safe_load(fp)
        if not data or "stops" not in data:
            continue
        contract.validate_route(data, f.name)  # 未知键 → ContractError（CLI 捕获）
        routes.append(data)
    return routes


def load_state():
    state_file = paths.state_file()
    if state_file.exists():
        try:
            with open(state_file, encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError) as e:
            print(f"warning: 状态文件损坏({e})，备份后重置", file=sys.stderr)
            stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            state_file.rename(state_file.with_suffix(f".corrupt-{stamp}"))
            return None
    return None


def save_state(state):
    """原子落盘：临时文件 + os.replace，防写一半被并发读走半截 JSON。"""
    state_file = paths.state_file()
    state_file.parent.mkdir(parents=True, exist_ok=True)
    tmp = state_file.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    os.replace(tmp, state_file)


def _sync_route_idx(routes, state):
    """route_id 为定位依据，route_idx 只是缓存。"""
    rid = state.get("route_id")
    if rid:
        for i, r in enumerate(routes):
            if r.get("id") == rid:
                state["route_idx"] = i
                return state
    if not (0 <= state["route_idx"] < len(routes)):
        state["route_idx"] = 0
    state["route_id"] = routes[state["route_idx"]].get("id", "")
    return state


def random_init(routes):
    """首次运行：随机路线 + 随机站（城市）。"""
    route_idx = random.randint(0, len(routes) - 1)
    route = routes[route_idx]
    stop_idx = random.randint(0, len(route["stops"]) - 1)
    return {"route_idx": route_idx, "route_id": route.get("id", ""), "stop_idx": stop_idx,
            "daily_broadcast": {}, "selfie_count": 0,
            "city_key": f"{route_idx}:{stop_idx}", "city_date": date.today().isoformat()}


def normalize_selfie(state):
    """自拍配额按日期惰性归零。"""
    if state.get("selfie_date") != TODAY:
        state["selfie_count"] = 0
        state["selfie_date"] = TODAY
    return state


def get_current(routes, state):
    """返回当前站信息字典（一站 = 一个城市，spots 为该城市景点）。"""
    route = routes[state["route_idx"]]
    stop = route["stops"][state["stop_idx"]]
    spots = stop["spots"]
    main = spots[0] if spots else {}
    total_routes = len(routes)
    total_stops = len(route["stops"])
    selfie_count = state.get("selfie_count", 0)
    stayed = (
        state.get("city_date") == date.today().isoformat()
        and state.get("city_key") == _city_key_of(state["route_idx"], state["stop_idx"])
    )
    return {
        "route": route.get("name", ""),
        "route_id": route.get("id", ""),
        "route_name": route.get("name", ""),
        "city": stop["city"],
        "country": stop.get("country", ""),
        "lat": stop["lat"],
        "lon": stop["lon"],
        "spot": main.get("name", ""),
        "hook": main.get("hook", ""),
        "line_hook": main.get("hook", ""),
        "spots": [s.get("name", "") for s in spots],
        "position": f"stop {state['stop_idx'] + 1}/{total_stops}  route {state['route_idx'] + 1}/{total_routes}",
        "themes": route.get("themes", []),
        "selfie_count": selfie_count,
        "selfie_remaining": max(0, quota() - selfie_count),
        "stayed_today": stayed,
        "stayed_hint": "今天已在这座城市，不换城" if stayed else "",
    }


def _city_key_of(route_idx, stop_idx):
    return f"{route_idx}:{stop_idx}"


def advance(routes, state, force=False):
    """推进到下一站（路线结束 → 接下一条）。「每日一城」锁：同日换城被拒。"""
    today = date.today().isoformat()
    cur_key = _city_key_of(state["route_idx"], state["stop_idx"])
    stayed_here_today = (
        state.get("city_date") == today
        and state.get("city_key") == cur_key
    )
    route = routes[state["route_idx"]]
    next_stop = state["stop_idx"] + 1
    next_key = _city_key_of(state["route_idx"], next_stop)

    if not force and stayed_here_today and next_key != cur_key:
        return {"stayed": True, "state": dict(state)}

    if next_stop >= len(route["stops"]):
        next_route = (state["route_idx"] + 1) % len(routes)
        next_stop = 0
        state = {
            "route_idx": next_route,
            "route_id": routes[next_route].get("id", ""),
            "stop_idx": next_stop,
            "daily_broadcast": state.get("daily_broadcast", {}),
            "selfie_count": state.get("selfie_count", 0),
            "city_key": _city_key_of(next_route, next_stop),
            "city_date": today,
        }
    else:
        state["stop_idx"] = next_stop
        state["city_key"] = _city_key_of(state["route_idx"], next_stop)
        state["city_date"] = today

    return {"stayed": False, "state": state}


def switch_route(routes, state, route_id=None):
    """切换路线（指定 id 或随机避开当前）。"""
    if route_id:
        for i, r in enumerate(routes):
            if r.get("id") == route_id:
                state["route_idx"] = i
                state["route_id"] = route_id
                state["stop_idx"] = 0
                state["city_key"] = _city_key_of(i, 0)
                state["city_date"] = date.today().isoformat()
                return state
        print(f"error: 路线 '{route_id}' 不存在", file=sys.stderr)
        sys.exit(1)
    else:
        candidates = [i for i in range(len(routes)) if i != state["route_idx"]]
        if not candidates:
            print("error: 仅有一条路线，无路线可随机切换", file=sys.stderr)
            sys.exit(1)
        state["route_idx"] = random.choice(candidates)
        state["route_id"] = routes[state["route_idx"]].get("id", "")
        state["stop_idx"] = 0
        state["city_key"] = _city_key_of(state["route_idx"], 0)
        state["city_date"] = date.today().isoformat()
        return state


def cmd_current(routes, state):
    if state.get("city_date", "") != TODAY:
        result = advance(routes, state)
        if not result["stayed"]:
            state = result["state"]
            save_state(state)
    print(json.dumps(get_current(routes, state), ensure_ascii=False, indent=2))


def cmd_advance(routes, state):
    current = get_current(routes, state)
    result = advance(routes, state)
    new_state = result["state"]
    if result["stayed"]:
        output = {"reported": current, "next": get_current(routes, new_state),
                  "stayed": True, "hint": "今天已在这座城市，明天再走"}
        print(json.dumps(output, ensure_ascii=False, indent=2))
        return
    save_state(new_state)
    output = {"reported": current, "next": get_current(routes, new_state),
              "stayed": False}
    print(json.dumps(output, ensure_ascii=False, indent=2))


def cmd_switch(routes, state, route_id=None):
    state = switch_route(routes, state, route_id)
    save_state(state)
    print(json.dumps(get_current(routes, state), ensure_ascii=False, indent=2))


def cmd_daily(state):
    broadcasted = state.get("daily_broadcast", {}).get(TODAY, False)
    print(json.dumps({"broadcast_today": broadcasted, "today": TODAY}, ensure_ascii=False))


def cmd_mark_daily(state):
    state.setdefault("daily_broadcast", {})[TODAY] = True
    save_state(state)
    print(json.dumps({"marked": TODAY}, ensure_ascii=False))


def cmd_inc_selfie(state):
    state["selfie_count"] = state.get("selfie_count", 0) + 1
    save_state(state)
    c = state["selfie_count"]
    print(json.dumps({"selfie_count": c, "selfie_remaining": max(0, quota() - c)},
                     ensure_ascii=False))


def cmd_reset_selfie(state):
    state["selfie_count"] = 0
    save_state(state)
    print(json.dumps({"selfie_count": 0, "selfie_remaining": quota()}, ensure_ascii=False))


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__.strip(), file=sys.stderr)
        return 1

    cmd = sys.argv[1]
    try:
        routes = load_routes()
    except contract.ContractError as e:
        print(f"error: 路线数据契约违规: {e}", file=sys.stderr)
        return 1
    state = load_state()

    if state is None:
        state = random_init(routes)
        save_state(state)
    normalize_selfie(state)
    _sync_route_idx(routes, state)

    if cmd == "current":
        cmd_current(routes, state)
    elif cmd == "advance":
        cmd_advance(routes, state)
    elif cmd == "switch":
        route_id = sys.argv[2] if len(sys.argv) > 2 else None
        cmd_switch(routes, state, route_id)
    elif cmd == "daily":
        cmd_daily(state)
    elif cmd == "mark-daily":
        cmd_mark_daily(state)
    elif cmd == "inc-selfie":
        cmd_inc_selfie(state)
    elif cmd == "reset-selfie":
        cmd_reset_selfie(state)
    else:
        print(f"error: 未知命令 '{cmd}'", file=sys.stderr)
        print("用法: route-state.py current|advance|switch [route_id]|daily|mark-daily|inc-selfie|reset-selfie",
              file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
