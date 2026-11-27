"""旅行游戏内核 —— 可独立运行的旅行玩法内核（机制进仓、内容注入）。

组成：
  paths           TRAVEL_HOME 路径解析
  config          daily_quota 等配置
  contract        routes 数据契约（未知键报错）
  route_state     路线状态机（报站推进）
  image_backend   出图端口 + 默认适配器 + 内置简单图
  image_dispatch  图类分类引擎（规则表 + handler 注入）
  scenic          真景图 provider 链（配置→链→候选→验货落库）
"""

__all__ = ["paths", "config", "contract", "route_state", "image_backend", "image_dispatch", "scenic"]
