"""图类意图分类引擎（中盒骨架）—— 机制进仓、动作注入。

关键词→意图的机械分类规则顺序敏感、词互斥（迁移自原宿主 image-dispatch.py）；
目标动作（自拍/相册/真人直发…）全部做成可注入 handler，宿主注册自己的实现；
仓内只留分类引擎 + 骨架默认（无 handler 时只输出意图标记，不触碰任何宿主资源）。

用法:
  image-dispatch.py <原话>       # 分类 → 调 handler / 输出 INTENT 标记
返回码: 0=命中  1=无匹配/参数缺失
"""
import re
import sys
from dataclasses import dataclass
from typing import Callable, Optional

TEXT = [
    "主人可说：真人照片/真人视频/我的照片 → 真人素材直发；素材库（可「几张」）→ 素材库直取；"
    "模特图 → 现抓模特图；肖像/官宣/定妆 → 官方肖像；自拍 → 生成自拍（需景点描述）；"
    "相册 → 翻看相册。",
]

_CN_NUM = {"一": 1, "两": 2, "二": 2, "三": 3, "四": 4, "五": 5,
           "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}


def parse_count(text: str) -> int:
    """解析数量：「3张/两张/几张/几个」。未指明 → 1；「几」→ 3；上限 9。"""
    m = re.search(r"(\d+)\s*[张个条段]", text)
    if m:
        return max(1, min(9, int(m.group(1))))
    m = re.search(r"([一两二三四五六七八九十])\s*[张个条段]", text)
    if m:
        return max(1, min(9, _CN_NUM.get(m.group(1), 1)))
    if "几" in text:
        return 3
    return 1


@dataclass
class IntentResult:
    intent: str
    count: int = 1
    video: bool = False
    selfie_needs_spot: bool = False


def _has(text, words):
    return any(w in text for w in words)


def classify(text: str) -> Optional[IntentResult]:
    """纯分类引擎：顺序敏感、词互斥。命中 → IntentResult；无匹配 → None。

    顺序（迁移原 dispatch 注释语义）:
      素材库 > 相册 > 模特 > 真人直发 > 肖像 > 真人(视频防护) > 自拍(视频防护)
    """
    # 素材库（最先判：否则「找几张素材库的视频」会被相册/真人直发截走）
    if "素材库" in text:
        return IntentResult("persona", count=parse_count(text))
    # 相册：明确相册词，或「找照片」检索（真人/模特专属意图不归相册）
    if _has(text, ("相册", "之前去过", "翻相册", "走过")) \
            or ("找照片" in text and "真人" not in text and "模特" not in text):
        return IntentResult("album")
    # 模特
    if "模特" in text:
        return IntentResult("model")
    # 真人直发（带「拍/生成」动作 = 真人自拍生成，走下方真人分支）
    if _has(text, ("真人照片", "真人视频", "我的照片")) \
            and not _has(text, ("拍", "生成")):
        return IntentResult("persona", count=parse_count(text))
    # 肖像/官宣/定妆
    if _has(text, ("肖像", "官宣", "定妆")):
        return IntentResult("portrait")
    # 真人能力（排在自拍前；带「视频」→ 非图类，交回主模型）
    if "真人" in text:
        if "视频" in text:
            return IntentResult("real_selfie", video=True)
        return IntentResult("real_selfie")
    # 动漫自拍生成（含长句；带「视频」→ 非图类）
    if ("自拍" in text or "CG" in text or "生成" in text
            or text.strip() in ("拍", "看看", "好") or text.startswith("拍")):
        if "视频" in text:
            return IntentResult("selfie", video=True)
        return IntentResult("selfie", selfie_needs_spot=True)
    return None


def dispatch(text: str, *, handlers: Optional[dict] = None,
             spot_getter: Optional[Callable[[], dict]] = None) -> int:
    """路由入口：分类 → 调 handlers[intent]；无 handler → 骨架默认输出 INTENT 标记。"""
    if not text:
        print("ERROR: 需要主人原话参数", file=sys.stderr)
        print(TEXT[0])
        return 1
    result = classify(text)
    if result is None:
        print(TEXT[0])
        return 1
    handler = (handlers or {}).get(result.intent)
    if handler is not None:
        return handler(result)
    # 骨架默认：只输出意图标记，等宿主注册动作
    print(f"INTENT: {result.intent}")
    if result.count > 1:
        print(f"COUNT: {result.count}")
    if result.video:
        print("NOT_IMAGE_VIDEO")
    if result.selfie_needs_spot:
        print("SELFIE_NEEDS_SPOT")
    print(TEXT[0])
    return 0


def main() -> int:
    if len(sys.argv) < 2:
        print("ERROR: 需要主人原话参数", file=sys.stderr)
        print(TEXT[0])
        return 1
    text = " ".join(sys.argv[1:])
    try:
        return dispatch(text)
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
