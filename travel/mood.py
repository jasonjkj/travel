"""情绪槽：调用方注入固定；缺省随机（情绪只是风格槽，不绑任何外部情绪系统）。"""
import random

MOODS = ["轻松", "兴奋", "温柔", "专注", "惬意", "好奇", "沉稳"]


def roll_mood(provider=None) -> str:
    """取情绪词；provider 注入回调优先，返回空则随机（缺省）。"""
    if provider is not None:
        m = provider()
        if m:
            return m
    return random.choice(MOODS)
