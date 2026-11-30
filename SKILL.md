---
name: travel
description: >-
  Use when running the travel game kernel: station check-in, daily outfit,
  CG travel selfie loop, album. Not for real-person stock photos (use realphoto).
  Not for host-only WeChat copy rules — those stay in travel-checkin.
---

# travel —— 旅行游戏内核 Skill

可 `pip install`，或整仓克隆进 `skills/travel/`。机制在 Core；内容用 config 填槽覆盖。

## 开箱（三行）

```bash
pip install -e "."
cp config.example.yaml config.yaml          # 可选；无文件也能跑
python3 scripts/enter.py play               # 立刻出图 + MEDIA:
```

| 你有没有 key | 你会得到 |
|---|---|
| **没有** | 明信片风 **SVG 演示**（标 DEMO），玩法/厚 prompt 完整；`image_backend=simple` |
| **有** | `cp examples/imagepool.config.json imagepool.config.json` → 改 `model` → `export ARK_API_KEY=...` → 再 `play` → **真 CG** |

`enter.py` 会 `setdefault TRAVEL_SKILL_ROOT`。无 key 不算失败，stderr 会 `WARN` 提醒升级路径。

## 其它入口

```bash
python3 scripts/enter.py play --dry-run     # 只看站/穿搭/prompt
python3 scripts/enter.py route current
python3 scripts/enter.py outfit get-outfit
```

已装 console：`travel-play` / `travel-route-state` / `travel-outfit` / `travel-image-dispatch`。

## 输出

- JSON（含 `prompt` / `framing` / `pose` / `image_backend` / `image_note`）
- 默认 `--media`：成功时追加 `MEDIA:<绝对路径>`

## 何时用

| 场景 | |
|---|---|
| 旅行报站 / 推进 / 穿搭 / 旅行自拍循环 | ✅ |
| 真人素材库 / 抓模特 | ❌ → realphoto |
| 知秋微信话术与 resident | ❌ → 宿主 travel-checkin |

## 配置

`DEFAULTS` ← `config.example.yaml` ← `config.yaml` ← `config.override.yaml`

| 项 | 说明 |
|---|---|
| `image.backend` | `auto`（推荐）/ `simple` / `imagepool` |
| `imagepool.config.json` | 仓根约定文件；或 `TRAVEL_IMAGEPOOL_CONFIG` |
| `character.portrait` | 覆盖默认脸图；不设则用包内 `default-portrait.jpg` |
| `character.persona_file` | 覆盖默认人设 yaml |
| `refs/` | 丢 jpg/png 也可当覆盖脸（无需改 config） |
| `TRAVEL_HOME` | 强制运行态（测试用 `/tmp/...`） |

**不接**宿主 `quemistress/character.py`；换角色只改 `character.*` 覆盖。

## 外部切口（hooks）

```yaml
hooks:
  mood:
    - /path/to/travel_mood_hook.py:mood    # 先于拼模板
  before_prompt:
    - examples.hooks_enrich:before_prompt
  after_image: []
```

| 钩子 | 时机 | 约定 |
|---|---|---|
| `mood` | 拼模板前 | 返回 `str` 或 `{"mood": str}` |
| `before_prompt` | 拼完模板后、出图前 | `prompt_append` / 改 `prompt` |
| `after_image` | 出图后 | 可返回 `photo` |

代码：`play(..., mood_provider=fn)` 或 `hooks_mood=` / `hooks_before_prompt=`。

夜晚穿搭：≥18:00（北京）走 `night` 薄透睡装池（已内置）。
