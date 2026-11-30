"""旅行游戏内核 —— 可脱离宿主运行的独立游戏内核（机制进仓、内容注入）。

组成：
  paths           TRAVEL_HOME / TRAVEL_SKILL_ROOT 路径解析
  config          分层配置填槽（daily_quota / image / refs / persona / pose / framing）
  craft           pose/framing 词表加载
  character       默认肖像图 + 人设文案（config 可覆盖）
  hooks           before_prompt / after_image 外部切口
  contract        routes 数据契约（未知键报错）
  route_state     路线状态机（报站推进）
  image_backend   出图端口 + 默认适配器 + 内置简单图
  image_dispatch  图类分类引擎（规则表 + handler 注入）
  scenic          真景图 provider 链（配置→链→候选→验货落库）
"""

__all__ = [
    "paths", "config", "craft", "character", "hooks", "contract", "route_state",
    "image_backend", "image_dispatch", "scenic",
]
