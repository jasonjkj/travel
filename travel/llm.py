"""LLM 注入：OpenAI 兼容 chat.completions，env 注入，缺省回退 None（调用方走规则兜底）。

env 键：TRAVEL_LLM_BASE_URL / TRAVEL_LLM_API_KEY / TRAVEL_LLM_MODEL。
未配 base_url 或 api_key → 返回 None，不抛错——内核缺后端不瘫。
调用形态参考原 ref-context.py（stdlib urllib 直调 + JSON 解析）。
"""
import json
import os
import urllib.request


def _env(name):
    return os.environ.get(name)


def chat(system: str, user: str, *, base_url=None, api_key=None, model=None,
         timeout=30) -> str | None:
    """调一次 chat.completions，返回 content 字符串；未配置/失败 → None。"""
    base_url = base_url or _env("TRAVEL_LLM_BASE_URL")
    api_key = api_key or _env("TRAVEL_LLM_API_KEY")
    model = model or _env("TRAVEL_LLM_MODEL") or "gpt-4o-mini"
    if not base_url or not api_key:
        return None
    url = base_url.rstrip("/") + "/chat/completions"
    body = {
        "model": model,
        "messages": [{"role": "system", "content": system},
                     {"role": "user", "content": user}],
        "temperature": 0.7,
    }
    req = urllib.request.Request(
        url, data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
        method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None
    try:
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        return None
