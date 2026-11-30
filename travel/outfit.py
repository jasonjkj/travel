#!/usr/bin/env python3
"""outfit.py — 每日穿搭状态机（今天穿什么，真源）。

设计（复制自原 outfit-state.py，只改接线）：
  每天 2 套，按北京时间：白天日装（day），天黑（≥18:00）睡衣（night）。
  当日当时段第一次被取用时生成一次并落盘，同一天同时段内反复取 → 同一套（不再变）。

接口（stdout 打 JSON）:
  outfit.py get-outfit [--slot day|night] [--scene-ctx <景点>]  # 取当日当前时段穿搭；没有则生成并落盘
  outfit.py regen                          # 重新生成当前时段
  outfit.py status                         # 只读状态文件内容，不生成

状态文件: <TRAVEL_HOME>/outfit-state.json（runtime，不入库）
池子真源: travel.pool（load_pools/roll 公共模块）
生成链: LLM 生成（注入 llm_client，主路径，六维缺补+色板自洽）→ pool.roll 兜底
北京时间: UTC+8 手算（WSL 本地时区可能是 UTC，不能直接 localtime）

用法示例:
  python3 outfit.py get-outfit                       # 出图前取当日穿搭
  python3 outfit.py regen                            # 换一身
返回码: 0=成功 1=失败
"""
import fcntl
import json
import json as _json
import os
import random as _random
import re as _re
import sys
import time

from travel import llm, paths, pool


def _parse_json(text):
    """模型输出 → dict；去 ```json 包裹、截取首个 {...}；失败返回 None。"""
    if not text:
        return None
    m = _re.search(r"\{.*\}", text, _re.S)
    if not m:
        return None
    try:
        return _json.loads(m.group(0))
    except _json.JSONDecodeError:
        return None


# 六维字段 → 池子键（缺维补抽用）；pattern/tops/bottoms 缺失也兜底
_SIX_FIELDS = (
    ("pattern", "patterns"), ("tops", "tops"), ("bottoms", "bottoms"),
    ("headwear", "headwear"), ("accessories", "accessories"), ("shoes", "footwear"),
)

# system prompt：场景贴合强约束 + JSON schema + 维度关联（色板×光线自洽）
_GEN_SYSTEM = (
    "你是一位穿搭造型师，根据场景信息为一套日常穿搭选服装与配色。\n"
    "硬性要求：\n"
    "1. 只输出一个合法 JSON，字段齐全、不得缺失，格式："
    "{\"tops\":\"上衣\",\"bottoms\":\"下装\",\"pattern\":\"花色\","
    "\"headwear\":\"头饰或空\",\"accessories\":\"配饰或空\",\"shoes\":\"鞋\","
    "\"palette\":\"主=颜色;辅=颜色;点缀=颜色\"}\n"
    "2. 六维齐全：上衣/下装/花色/头饰/配饰/鞋都要给出具体物件（可空时给空串）。\n"
    "3. 必须严格贴合场景信息：\n"
    "   - 季节决定厚薄：冬季禁吊带短裙薄衣，夏季禁厚重；\n"
    "   - 时段决定光线与色板：白天=自然光、亮色系色板；夜晚=暗调氛围光（月光/灯光/烛光）、衣服必须薄透（薄纱/透光/真丝/缎面，品类不限）；\n"
    "   - 景点类型决定风格：海边=泳装/清凉，雪原=保暖，古镇=改良旗袍，通用=自由。\n"
    "4. 色板必须与光线氛围自洽，不得出现白天配夜景色板。\n"
    "5. 露而不露：可性感但留一层挡法（薄纱/光影），不得露点。\n"
    "只输出 JSON，不要解释。"
)


def gen_by_model(scene_ctx=None, slot=None, timeout=30, llm_client=None):
    """LLM 生成穿搭。返回 theme dict；任何失败返回 None（调用方回退函数池）。

    scene_ctx: 景点描述（spot），用于提取景点类型标签；季节/时段由代码自算。
    slot: 显式时段 day|night（缺省=按北京时间自动判）；透传 user prompt 与 palette 兜底分组。
    llm_client: 注入 callable(system, user) -> str|None；缺省 travel.llm.chat（env 注入）。
    """
    call = llm_client or llm.chat
    slot = slot or pool.slot_now()
    season = pool.season_now()
    stype = pool.scene_type(scene_ctx or "")
    user = "场景信息：季节=%s；时段=%s；景点类型=%s\n请生成一套穿搭 JSON。" % (
        season, slot, stype)
    text = call(_GEN_SYSTEM, user)
    if not text:
        return None
    data = _parse_json(text)
    if not data or not isinstance(data, dict):
        return None
    return _build_theme(data, slot=slot)


def _build_theme(data, slot=None):
    """JSON dict → theme；缺维从池子补抽；拼 outfit 文案。slot 决定 palette 兜底分组。"""
    pools = pool.load_pools()
    day = pools.get("day", {}) or {}
    for field, pool_key in _SIX_FIELDS:
        val = str(data.get(field) or "").strip()
        if not val:
            choices = day.get(pool_key, []) or []
            nonempty = [x for x in choices if x]
            if nonempty:
                val = _random.choice(nonempty)
            data[field] = val
    pattern = data.get("pattern") or "纯色"
    top = data.get("tops") or "吊带上衣"
    bottom = data.get("bottoms") or "长裙"
    outfit = "%s；上衣：%s，下装：%s" % (pattern, top, bottom)
    head = data.get("headwear") or ""
    if head:
        outfit += "，戴" + head
    acc = data.get("accessories") or ""
    if acc:
        outfit += "，配" + acc
    shoe = data.get("shoes") or ""
    if shoe:
        outfit += "，穿" + shoe
    palette = str(data.get("palette") or "").strip()
    # 色板 × 时段自洽校验（night 不强制暗色，只验存在；day 组冲突由池子分组兜底）
    if not palette:
        pal = pools.get("palettes", {}) or {}
        # isinstance 判断必须先于 pal.get：旧格式 palettes 是平列表（list），无 .get，
        # 顺序颠倒会在 pal.get() 抛 AttributeError 并穿透 gen_by_model → 出图链中断
        if isinstance(pal, list):
            group = pal
        else:
            group = pal.get(slot or pool.slot_now()) or pal.get("day") or []
        palette = _random.choice(group) if group else ""
    return {"outfit": outfit, "palette": palette, "reveal": "medium"}


def load_state():
    try:
        with open(paths.outfit_state_file(), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return {}


def save_state(state):
    state_file = paths.outfit_state_file()
    os.makedirs(os.path.dirname(state_file), exist_ok=True)
    tmp = str(state_file) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    os.replace(tmp, state_file)


def get_outfit(slot=None, fresh=False, scene_ctx=None, *, llm_client=None, pools_file=None):
    """当日时段穿搭：有（且当日）直接回；没有/跨天 → 生成落盘。fresh=True 强制重生成。
    scene_ctx（景点描述）：透传 gen_by_model 场景标签与 roll 海边泳装分支。
    llm_client: 注入 callable(system, user)->str|None；缺省 travel.llm.chat。
    pools_file: 穿搭池 yaml 路径（缺省 paths.pools_file()）。"""
    today, hour = pool.beijing_now()
    slot = slot or pool.slot_now(hour)
    # flock 罩读改写（RMW）：并发首次取穿搭时防 last-writer-wins，保证「同日同时段同套」
    state_file = paths.outfit_state_file()
    lock_path = str(state_file) + ".lock"
    os.makedirs(os.path.dirname(state_file), exist_ok=True)
    with open(lock_path, "w", encoding="utf-8") as lf:
        fcntl.flock(lf, fcntl.LOCK_EX)
        try:
            state = load_state()
            cur = state.get(today, {}).get(slot)
            if cur and not fresh:
                out = dict(cur)
                out.update({"slot": slot, "date": today, "fresh": False})
                return out
            new = gen_by_model(scene_ctx, slot=slot, llm_client=llm_client)
            if not new:
                new = pool.roll(pool.load_pools(pools_file), slot, scene_ctx)
            state.setdefault(today, {})[slot] = new
            # 只保留最近 7 天，防状态文件无限增长
            days = sorted(state.keys())
            for k in days[:-7]:
                del state[k]
            save_state(state)
            out = dict(new)
            out.update({"slot": slot, "date": today, "fresh": True})
            return out
        finally:
            fcntl.flock(lf, fcntl.LOCK_UN)


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] not in ("get-outfit", "regen", "status"):
        print(__doc__.strip(), file=sys.stderr)
        return 1
    if args[0] == "status":
        print(json.dumps(load_state(), ensure_ascii=False, indent=2))
        return 0
    slot = None
    if "--slot" in args:
        i = args.index("--slot")
        if i + 1 < len(args) and args[i + 1] in ("day", "night"):
            slot = args[i + 1]
    scene_ctx = None
    if "--scene-ctx" in args:
        i = args.index("--scene-ctx")
        if i + 1 < len(args):
            scene_ctx = args[i + 1]
    out = get_outfit(slot, fresh=(args[0] == "regen"), scene_ctx=scene_ctx)
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
