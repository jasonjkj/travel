"""参考图注入：调用方提供 {portrait, real_face, persona_dir}；缺省 {} = 纯文生图（包内零图片引用）。"""


def load_refs(provider=None) -> dict:
    """取参考图映射；provider 注入回调优先，返回空则回落 {}（纯文生图）。"""
    if provider is not None:
        r = provider()
        if r:
            return r
    return {}
