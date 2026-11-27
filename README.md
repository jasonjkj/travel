# travel

旅行玩法内核：一条「路线状态机 + 报站/推进玩法循环」的机制主干。**可独立运行**，不需要任何后端服务。

> 状态：路线引擎、出图端口与默认适配器、图类路由 handler 注入、参考图/情绪/LLM 注入点、
> 玩法循环均已实现。

---

## 1. 定位

**机制进包、内容注入**：

- **机制内置**：路线推进（每日一城锁 / 路线轮转）、图类意图分类、穿搭状态机、相册索引、玩法编排、
  真景图 provider 链（实现在 `imagepool.scenic`，本包 `travel.scenic` 仅透传）—— 全部可独立跑。
- **内容全部可注入**：出图后端、参考图、情绪、文案模板、LLM 都走注入点，缺省各有零配置兜底。
  包内不含任何图片、密钥、账号或外部服务地址。
- **依赖只有 stdlib + PyYAML**；`imagepool` 是可选 extra（装了才有真实出图与真景图检索）。
- 内置 11 条历史路线（北京 / 江南 / 巴蜀 / 丝绸之路 / 茶马古道 / 郑和 / 亚历山大 / 拿破仑 /
  麦哲伦 / 八十天 / 欧亚铁路）+ 1 套穿搭主题池，开箱即可跑。

因此 `pip install` 完直接 `travel-play --dry-run` 就能出报站 + 穿搭 + prompt，
出图走内置 `SimpleBackend`（纯 stdlib SVG），LLM / 穿搭缺省走规则兜底。

---

## 2. 安装

```bash
git clone https://github.com/jasonjkj/travel.git
cd travel
python -m pip install -e ".[dev]"
```

只装内核（Python ≥ 3.10 + `pyyaml`）就够跑通全部零配置路径。想要**真实出图**或**真景图检索**，
再装可选 extra：

```bash
python -m pip install -e ".[imagepool]"
```

> `travel[imagepool]` 会从 git 装 [`imagepool`](https://github.com/jasonjkj/imagepool) `v0.4.6`
> （该包要求 Python ≥ 3.11）。`pip install travel` 不带它——内核独立跑不依赖它。

安装后获得 4 个 console 入口（见 §3）。本包未发布到 PyPI，请从仓库安装。

---

## 3. 用法 / CLI

4 个 console 入口（`pyproject.toml` `[project.scripts]`；源码形态另有 `scripts/*.py` 薄壳，仅 route-state / image-dispatch / travel-play 有薄壳）：

| CLI | 说明 |
|---|---|
| `travel-route-state` | 路线状态机（报站推进），stdout 打 JSON |
| `travel-outfit` | 每日穿搭状态机，stdout 打 JSON |
| `travel-play` | 玩法循环（报站→穿搭→自拍→相册） |
| `travel-image-dispatch` | 图类意图分类 |

> **⚠️ 参数是手写解析，`travel-route-state` / `travel-outfit` / `travel-image-dispatch` 三个入口不支持 `--help`**（`--help` 会被当普通子命令/原话，rc=1）。**只有 `travel-play` 用 argparse，`--help` 正常（rc=0）**。下面是各入口的**精确参数**。

**`travel-route-state`** —— 子命令（无参数 → 用法到 stderr，rc=1）：

```bash
travel-route-state current          # 当前站（route/city/spot/hook/position + 自拍余额）
travel-route-state advance          # 报当前站 + 推进（每日一城锁，路线结束自动接下一条）
travel-route-state switch [route_id]# 切换路线（不传 route_id 则随机避当前；未知 id → rc=1）
travel-route-state daily            # 今日是否已播报（{"broadcast_today": bool, "today": ...}）
travel-route-state mark-daily       # 标记今日已播报
travel-route-state inc-selfie       # 自拍计数 +1（上限 daily_quota）
travel-route-state reset-selfie     # 重置自拍计数
```

**`travel-outfit`** —— 子命令（无参数/未知子命令 → 用法到 stderr，rc=1）：

```bash
travel-outfit get-outfit                             # 取当日当前时段穿搭（没有则生成并落盘）
travel-outfit get-outfit --slot day                  # 显式时段：day|night（缺省按北京时间自动判）
travel-outfit get-outfit --scene-ctx "三亚海边"       # 景点描述（场景标签 + 海边泳装分支）
travel-outfit regen                                  # 重新生成当前时段（fresh=True）
travel-outfit status                                 # 只读状态文件内容，不生成
```

**`travel-play`** —— 用 argparse（`--help` 正常）：

```bash
travel-play                  # 报站→穿搭→自拍→相册（零配置出图落 TRAVEL_HOME/album）
travel-play --dry-run        # 只报站+穿搭+拼 prompt，不出图（photo == null）
travel-play --out-dir D      # 出图落盘目录（缺省 TRAVEL_HOME/album）
travel-play --help           # rc=0
```

**`travel-image-dispatch`** —— 位置参数 `<原话>`（无参数 → ERROR + 提示到 stderr，rc=1）：

```bash
travel-image-dispatch "来张自拍"      # → INTENT: selfie / SELFIE_NEEDS_SPOT
travel-image-dispatch "素材库来3张"   # → INTENT: persona / COUNT: 3
travel-image-dispatch "拍个视频"      # → INTENT: selfie / NOT_IMAGE_VIDEO
```

无 handler 时只输出意图标记（不改任何资源）；命中返回 0，无匹配返回 1。

**源码形态（未安装包时）**：`scripts/` 下有三个兼容薄壳，`python3 scripts/*.py` 直接跑（自动把仓库根加进 `sys.path`；`travel-outfit` 无薄壳，用 console 入口）：

```bash
TRAVEL_HOME=~/.travel python3 scripts/route-state.py current
TRAVEL_HOME=~/.travel python3 scripts/route-state.py advance
TRAVEL_HOME=~/.travel python3 scripts/route-state.py inc-selfie
python3 scripts/image-dispatch.py "来张自拍"
TRAVEL_HOME=~/.travel python3 scripts/travel-play.py --dry-run
python3 scripts/travel-play.py --help
```

最小完整示例（数据根隔离到临时目录）：

```bash
export TRAVEL_HOME=/tmp/travel_smoke
travel-route-state current
travel-play --dry-run
travel-outfit get-outfit
travel-image-dispatch "来张自拍"
```

---

## 4. API / 模块参考

包对外模块（`import travel` 的 `__all__`）：`paths` / `config` / `contract` / `route_state` / `image_backend` / `image_dispatch` / `scenic`；玩法引擎另有 `pool` / `album` / `outfit` / `mood` / `refs` / `templates` / `llm` / `play`。

### 4.1 出图端口 / 后端注入契约（`travel.image_backend`）

**端口（核内抽象，不绑任何后端）**：

```python
class ImageBackend(Protocol):
    def generate(self, prompt: str, *, size: str = "portrait", n: int = 1,
                 negative: str = "", refs: dict | None = None) -> list[str]:
        ...  # 返回图片文件路径/URL 列表，长度 == n
```

**三级兜底入口**：

```python
def resolve_backend(backend: ImageBackend | None = None) -> ImageBackend:
    ...  # 注入 > ImagePool（配置可用时）> Simple（兜底）
```

优先级：**① 调用方显式注入的 `ImageBackend`（最优先）→ ② `ImagePoolBackend`（装了 imagepool 且有配置）→ ③ `SimpleBackend`（内置兜底，保证无后端也能跑通）**。

**默认适配器（包 imagepool）**：

```python
class ImagePoolBackend:
    def __init__(self, config_path: str | None = None,
                 runtime_path: str | None = None, out_dir: str = "."):
        ...  # config_path 缺省读 env TRAVEL_IMAGEPOOL_CONFIG；缺配置 → BackendError
    def generate(self, prompt, *, size="portrait", n=1, negative="", refs=None) -> list[str]:
        ...  # refs["images"] 透传给 imagepool.generate(images=...)
```

**内置简单图（纯 stdlib SVG，零配置兜底）**：

```python
class SimpleBackend:
    def __init__(self, out_dir: str | None = None):
        ...  # out_dir 缺省 ~/.travel/images
    def generate(self, prompt, *, size="portrait", n=1, negative="", refs=None) -> list[str]:
        ...  # 生成 simple-<时间戳>-<i>.svg，size ∈ portrait(720×1280)/square(1024²)/landscape(1280×720)
```

`ImagePoolBackend` 未装 imagepool 或缺配置时抛 `BackendError`，`resolve_backend` 会据此回落 `SimpleBackend`（内核缺后端不瘫）。

### 4.2 图类路由 / handler 注入契约（`travel.image_dispatch`）

```python
@dataclass
class IntentResult:
    intent: str                 # persona|album|model|portrait|real_selfie|selfie
    count: int = 1
    video: bool = False
    selfie_needs_spot: bool = False

def classify(text: str) -> IntentResult | None:
    ...  # 纯分类引擎：顺序敏感、词互斥；命中 → IntentResult；无匹配 → None

def dispatch(text: str, *, handlers: dict | None = None,
             spot_getter: Callable[[], dict] | None = None) -> int:
    ...  # 分类 → 调 handlers[intent](result)；无 handler → 只输出 INTENT 标记，返回 0/1
```

分类顺序（顺序敏感、词互斥）：**素材库 > 相册 > 模特 > 真人直发 > 肖像 > 真人(视频防护) > 自拍(视频防护)**。调用方注册 `handlers`（intent → callable）即可把骨架默认换成自己的动作；包内只留分类引擎，缺省不触碰任何外部资源。

### 4.3 玩法循环编排（`travel.play`）

```python
def play(*, image_backend=None, refs_provider=None, mood_provider=None,
         llm_client=None, out_dir=None, dry_run=False) -> dict:
    ...  # 返回 {station, outfit, mood, prompt, photo, album_meta}
```

流程：采集当前站 → 穿搭（`get_outfit`）→ 情绪（`roll_mood`）→ 参考图（`load_refs`）→ 拼 prompt → 出图（`backend.generate`）→ 相册记录（`album.upsert`）。**注入点缺省全兜底**，零配置可独立跑。

### 4.4 其他注入点

- `travel.refs.load_refs(provider=None) -> dict` —— provider 优先，缺省 `{}`（纯文生图，包内零图片引用）。
- `travel.mood.roll_mood(provider=None) -> str` —— provider 优先，缺省从 `MOODS` 随机。
- `travel.templates.render(key, **kw) -> str` / `set_templates(dict)` —— 缺省内置中性模板；`{name}` 占位符 replace 式替换。
- `travel.llm.chat(system, user, *, base_url=None, api_key=None, model=None, timeout=30) -> str | None` —— OpenAI 兼容 `chat.completions`；未配置/失败 → `None`（调用方走规则兜底）。
- `travel.outfit.get_outfit(slot=None, fresh=False, scene_ctx=None, *, llm_client=None, pools_file=None) -> dict` / `gen_by_model(scene_ctx=None, slot=None, timeout=30, llm_client=None) -> dict | None`。

### 4.5 routes YAML schema + 未知键报错契约（`travel.contract`）

路线数据由引擎**独家定义**，未知键直接报错（不做静默忽略）：

| 层级 | 必填（`*`） | 可选 |
|---|---|---|
| route | `id`* `name`* `stops`* | `themes` `desc` `continent_tags` |
| stop（`stops[]` 一项 = 一个城市） | `city`* `lat`* `lon`* `spots`* | `country` |
| spot（`spots[]` 一项） | `name`* | `lat` `lon` `hook` |

约束：`stops` 必须是非空列表；每个 stop 的 `spots` 必须是非空列表。

**报错契约**（`validate_route(data, name)` 违规抛 `ContractError`，CLI 层捕获 → stderr + rc=1）：

- 未知键 → `route[x.yaml] 含未知键: ['bogus']（允许: [...]）`（点出违规键名与位置）
- 缺必填 → `route[x.yaml] 缺必填键: ['id']`
- 结构非法 → `stops 必须是非空列表` / `spots 必须是非空列表` / `路线必须是 dict`

样本（内置 `travel/routes/beijing.yaml`）：

```yaml
id: beijing
name: 北京皇城线
themes: [城市, 古都, 山水, 中国]
desc: 一个北京抵得上十个朝代……
continent_tags: [亚洲]
stops:
  - city: 北京
    country: 中国
    lat: 39.916
    lon: 116.397
    spots:
      - name: 故宫
        lat: 39.916
        lon: 116.397
        hook: 皇城核心，红墙黄瓦……
```

内置 11 条路线：`alexander / bashu / beijing / eighty-days / eurasia-rail / jiangnan / magellan / napoleon / silk-road / tea-horse-road / zhenghe`。

### 4.6 真景图 provider 链（实现在 `imagepool.scenic`，本包薄壳透传）

> **真景图链在 `imagepool`**（与生图并列的「检索」通道），实现 = `imagepool/scenic/`。
> 本包 `travel.scenic` 只做兼容透传，`from travel.scenic import engine` 等旧调用点零改动可用；新代码请直接 `from imagepool.scenic import engine`。
> 配置缺省路径语义随之改变：`travel` 侧不再默认读 `$TRAVEL_HOME/scenic-sources.yaml`，调用方须经 env `SCENIC_CONFIG` / `IMAGEPOOL_SCENIC_CONFIG` 或显式 path 传配置。

**定位**：真景图抓取的**通用机制**（YAML 配置 → 按 chain 顺序跑 provider → 归一化候选 → 下载/验货/落库）。纯 stdlib + PyYAML（惰性）：**不翻译中英文、不读 .env、不碰任何外部资源**；英文查询 / 密钥 / 落库目录 / 抓取条数 / 验货 hook 全部由外层经配置与 ctx 注入。

**模块**：`imagepool.scenic.engine`（链式引擎）+ `imagepool.scenic.sources`（内置源）+ `imagepool.scenic.contract`（`Candidate` / 错误类型）；`travel.scenic` 仅为同名透传壳。

**配置（YAML，env `SCENIC_CONFIG` → `IMAGEPOOL_SCENIC_CONFIG` → 无默认；也可显式传 path）**：

```yaml
version: 1
chain: [pexels, bing, line_pool, persona]   # 主渠道 → fallback 顺序；不在 chain 的一律不调
limit: 5                                     # 每个源最多产候选条数（每次抓几条，外层可配）
storage:
  dir: "~/.travel/scenic"                    # 落库根（外层可配；<景点> 子目录即库）
providers:
  pexels:                                    # 内置源，见 sources.py
    enabled: true
    entry: builtin:pexels
    options: {orientation: landscape, per_page: 10}   # 密钥走 env PEXELS_API_KEY，不入配置
  my_oss:
    enabled: true
    entry: "/opt/xxx/scenic.py:fetch"        # 外部函数（使用者提供，路径延迟加载）
    options: {bucket: "travel"}
hooks:
  verify:                                    # 验货 hook（可选）：决定要不要落库
    enabled: true
    entry: "/opt/xxx/verify.py:verify"
    options: {}
```

**provider 契约**（内置源与外部函数完全等价）：

```python
def fetch(query: str, ctx: dict, opts: dict) -> list[str | dict]:
    ...  # 返回 URL/本地路径字符串，或 {"ref": ..., "local": bool}；抛异常 = 本渠道失败（引擎跳过）
```

`ctx` 只读：`spot / query / limit / cache_dir / scenic_root / last_path / line` 等（由调用方组装传入）。`opts` 来自 YAML `options`。

**entry 三种形态**：`builtin:<name>`（`sources.py` 内置 `bing`/`pexels`/`local_dir`）｜`<module>:<func>`｜`<路径.py>:<func>`（外部函数，importlib 延迟加载，不新增跨模块顶层 import）。

**验货 hook 契约**：`verify(path: str, ctx: dict) -> bool`。`True`=留（落库），`False`=丢（不落库，下载残件删除、本地共享源不删）。缺失/禁用/解析失败/调用异常 → **放行**（看不了就不验货；quality 过滤不是安全闸）。

**降级口径**：配置缺失/损坏 → 回默认内置链 `[bing, pexels]`（不 fail-closed 阻塞旅行链路）；单 provider 加载失败/抛异常 → stderr 一行 + 跳过；`download()` 大小闸门 + magic 校验，失败不留残件。

**调用**：

```python
from imagepool.scenic import engine        # 旧路径 travel.scenic 仍可透传

cfg = engine.load_config()                       # 或传 path
verify = engine.resolve_verify(cfg)              # 解析验货 hook（可 None）
for cand in engine.iter_candidates("West Lake", ctx, cfg):   # ctx 由调用方组装
    path, kept = engine.acquire(cand, dst, ctx, cfg=cfg, verify=verify)
    if kept:                                     # path 已落库
        break
```

### 4.7 景点介绍邀请规范（spot-intro）

**定位**：出图 / 报站后，由调用方的 agent 产出景点介绍邀请附在回复里——**不调用模型函数、无代码**；本规范是契约，告诉 agent 输入什么、输出什么。

**输入**（agent 手上已有，无需额外传参）：`spot`（景点名，必填）· `city`（地区）· `route`（线路）· `hook`（路线数据该站文案）。

**输出**（固定 4 段文本模板，直接作为回复的一部分，段间空行）：

```text
断桥残雪，许仙白娘子相遇处，西湖十景之一。

杭州是江南水乡、人间天堂，吴侬软语、茶山竹海。

苏堤春晓漫步、龙井问茶、湖上泛舟，是杭州人骨子里的浪漫。

想不想看看这里的烟雨江南？
```

**硬约束**：
- 4 段顺序固定：景点介绍 → 地区人情 → 风土人情 → 邀请语；每段 1 句
- 段间空行分隔（对应 `agent_utils.cjk.split_for_weixin` 语义）
- 全文 ≤ 400 字（留够聊天平台的单条消息余量）
- 内容由 agent 结合 `spot/city/route/hook` 现写：有人情味、邀请自然，别写成百科条目

---

## 5. 集成方式（注入点一览）

包不假设你用在哪：所有对外部世界的依赖都是注入点，不注入就有零配置兜底。

| 想改什么 | 注入方式 | 缺省行为 |
|---|---|---|
| 出图后端 | `play(image_backend=...)` 或 `resolve_backend(my_backend)` 整体替换 | `ImagePoolBackend`（装了 imagepool 且有配置）→ `SimpleBackend`（纯 stdlib SVG） |
| 参考图 | `play(refs_provider=...)` → `{portrait, real_face, persona_dir}` | `{}`（纯文生图） |
| 情绪 | `play(mood_provider=...)` | 从内置 `MOODS` 随机 |
| 文案模板 | `templates.set_templates({...})` | 内置中性模板 |
| LLM | `play(llm_client=...)` 或 env `TRAVEL_LLM_*` | `None` → 穿搭走规则池 |
| 图类动作 | `image_dispatch.dispatch(text, handlers={"selfie": my_fn, ...})` | 只输出 `INTENT:` 标记，不动任何资源 |
| 真景图 | 直接跑 `imagepool.scenic` 链（`travel.scenic` 透传） | 需自备 YAML 配置与落库目录 |

**数据全部落在 `TRAVEL_HOME`（缺省 `~/.travel`）**：`routes/` / `travel-state.json` /
`outfit-state.json` / `album-index.json` / `album/` / `config.yaml` / `pools.yaml`。
`routes/` 与 `pools.yaml` **优先读 `TRAVEL_HOME` 下的外部覆盖，否则回落包内置**。

平台相关的适配（消息格式、`MEDIA:` 之类的产出协议、去重游标）留在你自己的集成层，不要塞进内核。

---

## 6. 版本与发布

**改入口 / 契约 / 数据结构 → 必须 bump `version` + 打新 tag**。触发条件：
改 `[project.scripts]` 入口名或实现、改 CLI 子命令或参数、改 stdout JSON 键、
改 routes schema、改 `TRAVEL_HOME` 数据布局 —— 任一项都算破坏性变更。

```bash
# 1. 编辑 pyproject.toml 的 version（如 0.2.1 → 0.3.0）
# 2. 测试全绿后提交
python -m pytest -q
git add -A && git commit -m "feat(travel): <主题>"
# 3. tag 必须与 version 一致（别只打 tag 不 bump）
git tag -a v0.3.0 -m "travel v0.3.0"
git push origin main v0.3.0
```

用 `pip install "travel @ git+https://github.com/jasonjkj/travel.git@v0.3.0"` 锁版本消费。

---

## 7. env 变量表

| 变量 | 作用 | 缺省 / 回退 |
|---|---|---|
| `TRAVEL_HOME` | 数据根（`routes/` + 各 `*-state.json` + `album/` + `config.yaml` + `pools.yaml`） | `~/.travel` |
| `TRAVEL_LLM_BASE_URL` | 穿搭 LLM 的 OpenAI 兼容 base URL | 未设 → `chat()` 返回 `None` → 规则池兜底 |
| `TRAVEL_LLM_API_KEY` | 穿搭 LLM 的 api key | 未设 → 同上（规则兜底） |
| `TRAVEL_LLM_MODEL` | 穿搭 LLM 模型名 | `gpt-4o-mini` |
| `TRAVEL_IMAGEPOOL_CONFIG` | 真实出图后端（imagepool）主配置 JSON 路径 | 未设 / 未装 imagepool → 回落 `SimpleBackend` |
| `SCENIC_CONFIG` | scenic 链配置文件路径覆盖（实现迁到 `imagepool.scenic` 后本包不再有默认路径） | 未设 → 再读 `IMAGEPOOL_SCENIC_CONFIG`；都没有 → 引擎用默认内置链 |
| `PEXELS_API_KEY` | scenic pexels 源密钥（也可用 provider `options.api_key`） | 未设 → pexels 源返回空候选（跳过） |

> `daily_quota`（每日自拍配额）在 `$TRAVEL_HOME/config.yaml` 配置，缺省 2（兼容原 `SELFIE_LIMIT=2`）。

---

## 8. 测试

```bash
python -m pytest -q
# 只装内核：161 passed, 1 skipped（scenic 壳用例因缺 imagepool 跳过）
# 装了 travel[imagepool]：165 passed
```

覆盖：路线状态机（跨天推进 / 每日一城锁 / 轮转 / quota）、数据契约（未知键 / 缺必填 / 结构边界）、出图端口与三级兜底注入契约、图类分类与 handler 注入、穿搭状态机（LLM 兜底 / pool 兜底）、相册索引、玩法循环零配置闭环、scenic 透传壳冒烟（`tests/test_scenic.py`：同源校验 + `iter_candidates` 可跑，未装 imagepool 时跳过）、4 个 CLI 入口整链黑盒 e2e（`tests/test_e2e.py` + `tests/test_cli_flags.py`，数据根隔离到 `tmp_path`，剥掉全部 `TRAVEL_*` → 强制零配置）。

提交前至少跑一遍 `pytest` + 一个零配置入口冒烟（如 `TRAVEL_HOME=/tmp/t travel-play --dry-run`）。

---

## 9. 边界 / 已知缺口

- **三入口无 `--help`**：`travel-route-state` / `travel-outfit` / `travel-image-dispatch` 是手写参数解析，`--help` 被当普通子命令/原话 → rc=1。**这是现状不是缺陷**；只有 `travel-play`（argparse）有 `--help`。
- **LLM 回退规则**：`TRAVEL_LLM_BASE_URL` 或 `TRAVEL_LLM_API_KEY` 未设 → `llm.chat()` 直接返回 `None`；HTTP 异常 / 响应结构异常同样返回 `None`（**不抛错**）。上游（`gen_by_model` / `outfit.get_outfit`）遇 `None` 或输出非法 JSON → 回退规则池 `pool.roll()`。
- **出图回退规则**：注入后端 > `ImagePoolBackend`（装了 imagepool 且有 `config_path`/env）> `SimpleBackend`；`ImagePoolBackend.generate` 收到 imagepool 的 `{"error": ...}` → 抛 `BackendError`（由调用方决定是否回落）。
- **真出图 / LLM 生成需 provider/key 的项不纳入硬门槛**：默认走 `SimpleBackend`（纯 stdlib SVG）+ 规则兜底穿搭，硬门槛只认「无 key、无后端」也能绿的路径。
- **运行态文件不入库**：`travel-state.json` / `outfit-state.json` / `album-index.json` / `album/` 落在 `TRAVEL_HOME` 下，均 gitignored，双机各自持有。
- **真实后端未内置**：包内只有 `SimpleBackend`（SVG 占位）。要真图得装 `imagepool` 并注入，或自己实现 `ImageBackend` 协议。

---

## 10. 经验沉淀（2026-10-19 查证 + 决策口径）

### 图生图 provider 能力矩阵（imagepool 图生图源；实测/查证 2026-10-19）

| provider | 图生图 | 接口 / 参数 | 免费来源 | 接入状态 |
|---|---|---|---|---|
| **ark**（火山 Seedream 4.0/4.5/5.0） | ✅ 单/多图（≤14 张参考图） | `image` 字段（多图） | AFP 额度 / doubao 首 200 张 | ✅ imagepool 已接 |
| **sensenova**（日日新 U1.5 Lite） | ✅ 参考图编辑（图生图/重绘/风格迁移/人物保持） | `/v1/images/edits`，`images:[{image_url}]` | Token Plan 免费公测 **1500 次/5h** | ✅ imagepool v0.4.2 已接 |
| qwen（通义万相 wan2.5-i2i / wan2.6-image） | ✅ 官方支持（1–4 张多图输入） | 异步任务制（create task → poll） | ❌ **无免费 key**（阿里百炼付费） | ❌ 未接 |
| SCNet（scnet.cn） | ❌ | — | 免费只有官网在线试玩（Web 应用），`/v1/models` 无图像模型 | ❌ 配置已失效 |
| agnes（Agnes AI） | ❌ | 接口收 `image` 但免费档 **503 队列满** | 免费 20rpm 但队列常满 | ❌ 未接 |

> 出图模型在 imagepool（独立仓，不在本包内）；图生图 = `images=[参考图]`（多图 image-to-image），pool 归一化为 data URI 后仅保留支持图生图的 provider。

### 关键决策口径
- **验货 hook = 入库闸**：只对「外部新抓（URL 下载）」候选验货；缓存命中 / 本地兜底（persona/line_pool）免验；「看不了就不验货」（vision 不可用 → 放行）；图解码失败（ffprobe 读不出宽高）→ 丢。
- **通用翻译 API 放在 agent-utils**：`extras.translate` 单字段翻译；provider 三态（指定单个 / 列表优先级主+fallback / auto）；LLM provider 仅 OpenAI 兼容格式；request/response hook 内部固化、暂不对外、留扩展口。
- **批量出图 `count`**（配置 / `--count` 覆盖）：一次输出 N 张不重复图，逐张下载+验货，不足不凑数。
- **spot-intro 介绍邀请**：由调用方的 agent 按 §4.7 规范现写，不调模型函数。

### 踩坑清单
- **残缺图 magic 头能过但 ffprobe 解不了**：下载只验 magic+大小不够，verify 需先做可解码校验（解析出 `0,0` 或读不出宽高 = 坏图）。
- **免费翻译/图生图服务不稳**：MyMemory 匿名限流、Agnes 队列满、免费 provider 偶发 404/超时——靠 auto 容错（逐源试）+ 调用方回退（中文 / 兜底链），不把免费服务当硬依赖。
- **SCNet / 通义「免费」陷阱**：SCNet Qwen-Image 免费是官网在线试玩（非 API）；通义 wan2.5-i2i 官方支持图生图但需付费 key——查证时以 `/v1/models` 或官方 API 文档为准。
