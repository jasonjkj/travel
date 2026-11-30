"""示例：before_prompt 追加天气/色调/道具（外部可复制改）。

config.yaml:

  hooks:
    before_prompt:
      - examples.hooks_enrich:before_prompt

或绝对路径：
  - /path/to/hooks_enrich.py:before_prompt
"""
from __future__ import annotations


def before_prompt(ctx: dict) -> dict:
    """演示切口：按 slot 给一点氛围；真实天气可在这里调 API。"""
    outfit = ctx.get("outfit") or {}
    slot = outfit.get("slot") or "day"
    weather = "清爽晴日 22°C" if slot == "day" else "夜风微凉 16°C"
    tone = "自然暖色日光" if slot == "day" else "冷月光与室内暖灯"
    prop = "手持一杯咖啡" if slot == "day" else "床头一盏小灯"
    return {
        "prompt_append": [
            f"天气：{weather}",
            f"色调：{tone}",
            f"道具：{prop}",
        ],
        "extras": {"weather": weather, "tone": tone, "prop": prop},
    }


def after_image(ctx: dict) -> None:
    """出图后切口占位（水印/压缩等可挂这里）。"""
    return None
