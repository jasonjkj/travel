"""玩法循环编排：报站 → 穿搭 → 工艺词表 → 自拍出图 → 相册。

开箱：无 key → 演示明信片 SVG（明确 DEMO）；有 imagepool.config.json + key → 真出图。
"""
import argparse
import json
import os
import sys
from pathlib import Path

from travel import album, character, config as config_mod, craft, hooks, mood, outfit, paths, route_state, templates
from travel.image_backend import (
    BackendError,
    ImagePoolBackend,
    SimpleBackend,
    find_imagepool_config,
    resolve_backend,
)



def _current_station():
    routes = route_state.load_routes()
    state = route_state.load_state()
    if state is None:
        state = route_state.random_init(routes)
    route_state.normalize_selfie(state)
    route_state._sync_route_idx(routes, state)
    return route_state.get_current(routes, state)


def checkin_brief(*, mood_provider=None, llm_client=None, pools_file=None,
                  cfg: dict | None = None) -> dict:
    cfg = cfg if cfg is not None else config_mod.load_config()
    station = _current_station()
    o = outfit.get_outfit(scene_ctx=station.get("spot", ""),
                          llm_client=llm_client, pools_file=pools_file)
    return {
        "station": station,
        "outfit": o,
        "mood": mood.resolve_mood(
            provider=mood_provider, cfg=cfg,
            ctx={"station": station, "outfit": o, "cfg": cfg}),
        "route": station.get("route_id", ""),
        "city": station.get("city", ""),
        "spot": station.get("spot", ""),
        "hook": station.get("hook", ""),
    }


def _backend_label(backend) -> str:
    if isinstance(backend, SimpleBackend):
        return "simple"
    if isinstance(backend, ImagePoolBackend):
        return "imagepool"
    return type(backend).__name__


def _backend_from_config(cfg: dict, out_dir: str | None, *, city: str = "", spot: str = ""):
    section = cfg.get("image") or {}
    kind = (section.get("backend") or "auto").lower()
    album_path = out_dir or str(paths.album_dir())
    demo = SimpleBackend(
        out_dir=album_path,
        title=f"{city} · {spot}".strip(" ·") or "travel · 演示明信片",
        subtitle="无出图 key → SVG 演示（非 CG）",
    )
    ip_cfg = find_imagepool_config(section.get("imagepool_config"))

    if kind == "simple":
        return demo
    if kind == "imagepool":
        return ImagePoolBackend(config_path=ip_cfg, out_dir=album_path)
    # auto
    if ip_cfg:
        try:
            return ImagePoolBackend(config_path=ip_cfg, out_dir=album_path)
        except BackendError:
            return demo
    try:
        b = resolve_backend()
    except Exception:
        return demo
    if isinstance(b, SimpleBackend):
        b.out_dir = Path(album_path)
        b.title = demo.title
        b.subtitle = demo.subtitle
        return b
    if isinstance(b, ImagePoolBackend):
        b.out_dir = album_path
    return b


def play(*, image_backend=None, refs_provider=None, mood_provider=None,
         llm_client=None, out_dir=None, dry_run=False, cfg: dict | None = None,
         hooks_mood=None, hooks_before_prompt=None, hooks_after_image=None) -> dict:
    """hooks_*：额外 callable 或 entry 列表（先于同名 config.hooks）。

    心情顺序：mood_provider → hooks.mood → 随机；再拼模板；再 before_prompt。
    """
    cfg = cfg if cfg is not None else config_mod.load_config()

    station = _current_station()
    spot = station.get("spot", "")
    city = station.get("city", "")
    hook = station.get("hook", "")

    if image_backend is not None:
        backend = image_backend
    else:
        backend = _backend_from_config(cfg, out_dir, city=city, spot=spot)

    o = outfit.get_outfit(scene_ctx=spot, llm_client=llm_client)
    ch = character.load_character(cfg)
    if refs_provider is not None:
        refs_map = refs_provider() or {}
    else:
        refs_map = (
            {"portrait": ch["portrait"], "images": ch.get("images") or []}
            if ch.get("portrait") else {}
        )
    framing = craft.roll_framing(cfg)
    pose = craft.roll_pose(cfg, shot_id=(framing or {}).get("id"))

    mood_word = mood.resolve_mood(
        provider=mood_provider,
        cfg=cfg,
        hooks_mood=hooks_mood,
        ctx={"station": station, "outfit": o, "character": ch, "cfg": cfg},
    )

    prompt = templates.render(
        "selfie_prompt",
        persona=ch.get("prompt") or ch.get("name") or "旅人",
        style=ch.get("style") or "生活感旅行自拍",
        spot=spot,
        city=city,
        mood=mood_word,
        outfit=o.get("outfit", ""),
        framing=(framing or {}).get("phrase") or "半身自然构图",
        pose=(pose or {}).get("phrase") or "自然站姿",
    )
    neg = ch.get("negative") or ""
    if framing and framing.get("negative"):
        neg = (neg + "；" + framing["negative"]).strip("；")

    ctx = {
        "station": station,
        "outfit": o,
        "mood": mood_word,
        "character": ch,
        "framing": framing,
        "pose": pose,
        "prompt": prompt,
        "negative": neg,
        "refs": refs_map,
        "prompt_append": [],
        "extras": {},
        "cfg": cfg,
        "dry_run": dry_run,
    }
    extra_before = hooks_before_prompt
    if extra_before is not None and not isinstance(extra_before, list):
        extra_before = [extra_before]
    hooks.run_hooks("before_prompt", ctx, cfg=cfg, extra=extra_before)
    prompt = hooks.apply_prompt_appends(ctx.get("prompt") or prompt, ctx)
    neg = ctx.get("negative") if ctx.get("negative") is not None else neg
    extras = ctx.get("extras") or {}

    photo = None
    image_note = None
    label = _backend_label(backend)
    if not dry_run:
        try:
            files = backend.generate(
                prompt, refs=refs_map or None, size="portrait", n=1, negative=neg)
        except Exception as e:
            if isinstance(backend, SimpleBackend):
                raise
            album_path = out_dir or str(paths.album_dir())
            demo = SimpleBackend(
                out_dir=album_path,
                title=f"{city} · {spot}".strip(" ·") or "travel · 演示明信片",
                subtitle=f"出图失败已降级 DEMO：{e}",
            )
            files = demo.generate(prompt, size="portrait", n=1, negative=neg)
            label = "simple"
            image_note = f"imagepool 失败，已降级演示 SVG：{e}"
            print(f"WARN {image_note}", file=sys.stderr)
        else:
            if label == "simple":
                image_note = (
                    "演示模式（SVG）。真出图：cp examples/imagepool.config.json "
                    "imagepool.config.json → 填 model → export ARK_API_KEY=..."
                )
                print(f"WARN {image_note}", file=sys.stderr)
        photo = files[0] if files else None
        if photo:
            ctx["photo"] = photo
            extra_after = hooks_after_image
            if extra_after is not None and not isinstance(extra_after, list):
                extra_after = [extra_after]
            hooks.run_hooks("after_image", ctx, cfg=cfg, extra=extra_after)
            photo = ctx.get("photo") or photo
            meta = {"spot": spot, "route": station.get("route_id", ""),
                    "city": city, "date": route_state.TODAY,
                    "intro": templates.render("hook_line", city=city, spot=spot, hook=hook)}
            album.upsert(Path(photo).name, meta)

    return {
        "station": station,
        "outfit": o,
        "mood": mood_word,
        "persona": ch.get("name"),
        "portrait": ch.get("portrait"),
        "portrait_source": ch.get("portrait_source"),
        "framing": (framing or {}).get("id"),
        "pose": (pose or {}).get("id"),
        "prompt": prompt,
        "extras": extras or None,
        "photo": photo,
        "image_backend": label if not dry_run else None,
        "image_note": image_note,
        "album_meta": {"spot": spot, "route": station.get("route_id", ""),
                       "city": city, "date": route_state.TODAY} if photo else None,
    }


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    p = argparse.ArgumentParser(description="旅行玩法循环：报站→穿搭→自拍→相册")
    p.add_argument("--brief", action="store_true", help="只报站组合产出（station+outfit+mood），不推进不出图")
    p.add_argument("--dry-run", action="store_true", help="只报站+穿搭+拼 prompt，不出图")
    p.add_argument("--out-dir", default=None, help="出图落盘目录（缺省 TRAVEL_HOME/album）")
    p.add_argument("--media", action="store_true",
                   help="出图成功时额外打印 MEDIA:<绝对路径>（Skill/网关协议）")
    args = p.parse_args(argv)
    try:
        result = checkin_brief() if args.brief else play(dry_run=args.dry_run, out_dir=args.out_dir)
    except SystemExit:
        raise
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if args.media and result.get("photo"):
        print(f"MEDIA:{os.path.abspath(result['photo'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
