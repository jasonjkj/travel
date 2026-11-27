"""玩法循环编排（大盒·独立游戏内核）：报站 → 穿搭 → 自拍出图 → 相册记录。

零配置可独立跑：SimpleBackend 内置简单图 + 随机情绪 + 内置中性模板 + 规则兜底穿搭。
调用方可通过注入点整体替换：image_backend / refs_provider / mood_provider / llm_client。
玩法流程参考原 selfie-gen.py：状态采集（穿搭/人设/景别）→ 拼 prompt → 出图 → 相册落盘。
"""
import argparse
import json
import sys
from pathlib import Path

from travel import album, mood, outfit, paths, refs, route_state, templates
from travel.image_backend import SimpleBackend


def _current_station():
    """读当前站（route_state 机制内嵌，不调 CLI）。旅行未开始 → 随机起点。"""
    routes = route_state.load_routes()
    state = route_state.load_state()
    if state is None:
        state = route_state.random_init(routes)
    route_state.normalize_selfie(state)
    route_state._sync_route_idx(routes, state)
    return route_state.get_current(routes, state)


def checkin_brief(*, mood_provider=None, llm_client=None, pools_file=None) -> dict:
    """报站组合产出（BFF 接口）：当前站 + 当日穿搭 + 情绪，一步返回。

    上层的 selfie-invite / location 拦截器等调用方调一次拿全上下文，
    套自家话术模板即可——调用方不用自己拼两步，也不用 import 包内部模块。
    """
    station = _current_station()
    o = outfit.get_outfit(scene_ctx=station.get("spot", ""),
                          llm_client=llm_client, pools_file=pools_file)
    return {
        "station": station,
        "outfit": o,
        "mood": mood.roll_mood(mood_provider),
        "route": station.get("route_id", ""),
        "city": station.get("city", ""),
        "spot": station.get("spot", ""),
        "hook": station.get("hook", ""),
    }


def play(*, image_backend=None, refs_provider=None, mood_provider=None,
         llm_client=None, out_dir=None, dry_run=False) -> dict:
    """跑一个玩法循环，返回本轮产出 dict。注入点缺省全兜底。

    零配置独立跑：内置 SimpleBackend 出图落 TRAVEL_HOME/album（与相册索引一致）。
    调用方注入 image_backend（如 ImagePoolBackend）可整体替换出图后端。
    """
    if image_backend is not None:
        backend = image_backend
    else:
        backend = SimpleBackend(out_dir=out_dir or str(paths.album_dir()))
    station = _current_station()
    spot = station.get("spot", "")
    city = station.get("city", "")
    hook = station.get("hook", "")

    o = outfit.get_outfit(scene_ctx=spot, llm_client=llm_client)
    mood_word = mood.roll_mood(mood_provider)
    refs_map = refs.load_refs(refs_provider)

    prompt = templates.render(
        "selfie_prompt", spot=spot, city=city, mood=mood_word, outfit=o.get("outfit", ""))

    photo = None
    if not dry_run:
        files = backend.generate(prompt, refs=refs_map or None, size="portrait", n=1)
        photo = files[0] if files else None
        if photo:
            meta = {"spot": spot, "route": station.get("route_id", ""),
                    "city": city, "date": route_state.TODAY,
                    "intro": templates.render("hook_line", city=city, spot=spot, hook=hook)}
            album.upsert(Path(photo).name, meta)

    return {
        "station": station,
        "outfit": o,
        "mood": mood_word,
        "prompt": prompt,
        "photo": photo,
        "album_meta": {"spot": spot, "route": station.get("route_id", ""),
                       "city": city, "date": route_state.TODAY} if photo else None,
    }


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    p = argparse.ArgumentParser(description="旅行玩法循环：报站→穿搭→自拍→相册")
    p.add_argument("--brief", action="store_true", help="只报站组合产出（station+outfit+mood），不推进不出图")
    p.add_argument("--dry-run", action="store_true", help="只报站+穿搭+拼 prompt，不出图")
    p.add_argument("--out-dir", default=None, help="出图落盘目录（缺省 TRAVEL_HOME/album）")
    args = p.parse_args(argv)
    try:
        result = checkin_brief() if args.brief else play(dry_run=args.dry_run, out_dir=args.out_dir)
    except SystemExit:
        raise
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
