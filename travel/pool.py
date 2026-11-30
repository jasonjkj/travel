#!/usr/bin/env python3
"""outfit_pool.py — 穿搭池公共模块（单真源）。

outfit-state.py 与 selfie-gen.py 共用本模块的 load_pools()/roll()，
消除池子抽取逻辑两份拷贝漂移的风险（2026-09-14 抽公共模块根治）。

scene_ctx（景点描述）已生效维度：景点类型（海边→泳装 50% 权重）；季节/时段由调用方/模型路径各自处理。
"""
import os
import random
import time

try:
    import yaml
except ImportError:  # PyYAML 缺失时回退空池（调用方自行兜底）
    yaml = None

from travel import paths

# 北京时/时段判定单真源：NIGHT_HOUR + UTC+8 手算只此一份，杜绝双份拷贝漂移（改边界只改这里）。
NIGHT_HOUR = 18  # 北京时间 ≥18 点 = night（睡衣）


def beijing_now():
    """北京时间 (UTC+8) 的 (date_str, hour)；不依赖本地时区（WSL 可能 UTC）。"""
    t = time.gmtime(time.time() + 8 * 3600)
    return time.strftime("%Y-%m-%d", t), t.tm_hour


def beijing_hour():
    return beijing_now()[1]


def slot_now(hour=None):
    """按时段判定 day/night；hour 缺省取北京时间当前小时。"""
    hour = beijing_hour() if hour is None else hour
    return "night" if hour >= NIGHT_HOUR else "day"


def load_pools(pools_file=None):
    """读穿搭池 yaml（缺省 paths.pools_file()：宿主覆盖优先，回落包内置）；缺失/损坏/PyYAML 缺失 → {}"""
    if yaml is None:
        return {}
    path = pools_file or str(paths.pools_file())
    try:
        with open(path, encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        return data or {}
    except (OSError, yaml.YAMLError):
        return {}


# —— 季节判定（北半球，单真源）——
_SEASON_OF_MONTH = {1: "春", 2: "春", 3: "春", 4: "夏", 5: "夏", 6: "夏",
                    7: "秋", 8: "秋", 9: "秋", 10: "冬", 11: "冬", 12: "冬"}


def season_of(month):
    """月份(1-12) → 季节。"""
    return _SEASON_OF_MONTH.get(month, "春")


def season_now():
    """当前北京月份 → 季节。"""
    return season_of(int(beijing_now()[0][5:7]))


# —— 景点类型识别（关键词规则，未命中→通用）——
_SCENE_RULES = [
    (("海", "沙滩", "泳池", "岛", "海边", "海滩"), "海边"),
    (("雪", "冰川", "高原", "雪山", "滑雪"), "雪原"),
    (("古镇", "老街", "水乡", "古城", "镇"), "古镇"),
]


def scene_type(spot):
    """景点描述 → 海边/雪原/古镇/通用。"""
    if not spot:
        return "通用"
    for kws, label in _SCENE_RULES:
        if any(k in spot for k in kws):
            return label
    return "通用"


def roll(pools, slot="day", scene_ctx=None):
    """穿搭大转盘：day=日装（连衣裙整装 或 上下装组合），night=薄透睡装；palette 按 slot 分组。

    scene_ctx: 场景上下文（景点描述）；当前已生效的维度=景点类型（海边→泳装）。
    """
    palettes = pools.get("palettes", {}) or {}
    if isinstance(palettes, list):  # 旧平列表兼容
        pal_group = palettes
    else:
        pal_group = palettes.get(slot) or palettes.get("day") or []
    if slot == "night":
        outfits = (pools.get("night", {}) or {}).get("outfits", []) or []
        outfit = random.choice(outfits) if outfits else "丝质薄透吊带睡裙"
        # night 露骨度不高于 medium（薄透+高露被风控 400）
        return {"outfit": outfit,
                "palette": random.choice(pal_group) if pal_group else "",
                "reveal": "medium"}
    d = pools.get("day", {}) or {}
    # 海边场景：50% 概率抽泳装整装（泳装池唯一触发口）
    if scene_ctx and scene_type(scene_ctx) == "海边":
        swim = d.get("swimwear", []) or []
        if swim and random.random() < 0.5:
            return {"outfit": random.choice(swim),
                    "palette": random.choice(pal_group) if pal_group else "",
                    "reveal": "medium"}
    tops = d.get("tops", []) or []
    bottoms = d.get("bottoms", []) or []
    patterns = d.get("patterns", []) or []
    headwear = d.get("headwear", []) or []
    dresses = d.get("dresses", []) or []
    footwear = d.get("footwear", []) or []
    accessories = d.get("accessories", []) or []
    if dresses and random.random() < 0.3:
        outfit = random.choice(dresses)
    else:
        pattern = random.choice(patterns) if patterns else "纯色"
        top = random.choice(tops) if tops else "吊带上衣"
        bottom = random.choice(bottoms) if bottoms else "长裙"
        outfit = "%s；上衣：%s，下装：%s" % (pattern, top, bottom)
    head = random.choice(headwear) if headwear else ""
    if head:
        outfit += "，戴" + head
    acc = random.choice(accessories) if accessories else ""
    if acc:
        outfit += "，配" + acc
    shoe = random.choice(footwear) if footwear else ""
    if shoe:
        outfit += "，穿" + shoe
    return {"outfit": outfit,
            "palette": random.choice(pal_group) if pal_group else "",
            "reveal": "medium"}
