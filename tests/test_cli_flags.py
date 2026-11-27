# tests/test_cli_flags.py
"""4 个 console 入口的参数面（README「用法 / CLI」写明的那份）。

真实黑盒：子进程跑 `python -m travel.<入口>`，TRAVEL_HOME 隔离到 pytest tmp_path，
剥掉所有 TRAVEL_LLM_* / TRAVEL_IMAGEPOOL_CONFIG → 强制零配置路径。
重点钉住 README 的「精确 flags」+ AGENTS.md 的「三入口无 --help」现状。
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]


def run_cli(module, *args, home):
    env = {k: v for k, v in os.environ.items() if not k.startswith("TRAVEL_")}
    env["TRAVEL_HOME"] = str(home)
    env["PYTHONPATH"] = str(REPO_ROOT) + os.pathsep + env.get("PYTHONPATH", "")
    return subprocess.run(
        [sys.executable, "-m", f"travel.{module}", *args],
        cwd=str(REPO_ROOT), env=env, capture_output=True, text=True,
    )


# ---------------------------------------------------------------------------
# travel-route-state  current|advance|switch [route_id]|daily|mark-daily|inc-selfie|reset-selfie
# ---------------------------------------------------------------------------

def test_route_state_no_args_usage_rc1(tmp_path):
    p = run_cli("route_state", home=tmp_path)
    assert p.returncode == 1
    assert "current" in p.stderr and "advance" in p.stderr


def test_route_state_unknown_subcommand_rc1(tmp_path):
    p = run_cli("route_state", "bogus", home=tmp_path)
    assert p.returncode == 1
    assert "未知命令" in p.stderr


def test_route_state_current_rc0_json(tmp_path):
    p = run_cli("route_state", "current", home=tmp_path)
    assert p.returncode == 0, p.stderr
    data = json.loads(p.stdout)
    assert data["city"] and data["route_id"]


def test_route_state_advance_rc0_json(tmp_path):
    p = run_cli("route_state", "advance", home=tmp_path)
    assert p.returncode == 0, p.stderr
    data = json.loads(p.stdout)
    assert "reported" in data and "next" in data


def test_route_state_switch_known_route_rc0(tmp_path):
    cur = json.loads(run_cli("route_state", "current", home=tmp_path).stdout)
    target = "beijing" if cur["route_id"] != "beijing" else "jiangnan"
    p = run_cli("route_state", "switch", target, home=tmp_path)
    assert p.returncode == 0, p.stderr
    assert json.loads(p.stdout)["route_id"] == target


def test_route_state_switch_random_no_id_rc0(tmp_path):
    run_cli("route_state", "current", home=tmp_path)
    p = run_cli("route_state", "switch", home=tmp_path)
    assert p.returncode == 0, p.stderr
    assert json.loads(p.stdout)["route_id"]


def test_route_state_switch_unknown_route_rc1(tmp_path):
    p = run_cli("route_state", "switch", "no-such-route", home=tmp_path)
    assert p.returncode == 1
    assert "不存在" in p.stderr


def test_route_state_daily_then_mark_daily(tmp_path):
    d1 = run_cli("route_state", "daily", home=tmp_path)
    assert d1.returncode == 0 and json.loads(d1.stdout)["broadcast_today"] is False
    m = run_cli("route_state", "mark-daily", home=tmp_path)
    assert m.returncode == 0 and json.loads(m.stdout)["marked"]
    d2 = run_cli("route_state", "daily", home=tmp_path)
    assert json.loads(d2.stdout)["broadcast_today"] is True


def test_route_state_inc_then_reset_selfie(tmp_path):
    run_cli("route_state", "current", home=tmp_path)
    i = run_cli("route_state", "inc-selfie", home=tmp_path)
    assert i.returncode == 0 and json.loads(i.stdout)["selfie_count"] == 1
    r = run_cli("route_state", "reset-selfie", home=tmp_path)
    assert r.returncode == 0 and json.loads(r.stdout)["selfie_count"] == 0


# ---------------------------------------------------------------------------
# travel-image-dispatch  <原话>
# ---------------------------------------------------------------------------

def test_image_dispatch_no_args_rc1(tmp_path):
    p = run_cli("image_dispatch", home=tmp_path)
    assert p.returncode == 1
    assert "ERROR" in p.stderr


def test_image_dispatch_selfie_intent_rc0(tmp_path):
    p = run_cli("image_dispatch", "来张自拍", home=tmp_path)
    assert p.returncode == 0
    assert "INTENT: selfie" in p.stdout and "SELFIE_NEEDS_SPOT" in p.stdout


def test_image_dispatch_persona_count_rc0(tmp_path):
    p = run_cli("image_dispatch", "素材库来3张", home=tmp_path)
    assert p.returncode == 0
    assert "INTENT: persona" in p.stdout and "COUNT: 3" in p.stdout


def test_image_dispatch_video_flag_rc0(tmp_path):
    p = run_cli("image_dispatch", "拍个视频", home=tmp_path)
    assert p.returncode == 0
    assert "NOT_IMAGE_VIDEO" in p.stdout


def test_image_dispatch_no_match_rc1(tmp_path):
    p = run_cli("image_dispatch", "今天天气怎么样", home=tmp_path)
    assert p.returncode == 1


# ---------------------------------------------------------------------------
# travel-outfit  get-outfit [--slot day|night] [--scene-ctx <景点>] | regen | status
# ---------------------------------------------------------------------------

def test_outfit_no_args_usage_rc1(tmp_path):
    p = run_cli("outfit", home=tmp_path)
    assert p.returncode == 1
    assert "get-outfit" in p.stderr


def test_outfit_unknown_subcommand_rc1(tmp_path):
    p = run_cli("outfit", "bogus", home=tmp_path)
    assert p.returncode == 1


def test_outfit_get_outfit_default_rc0(tmp_path):
    p = run_cli("outfit", "get-outfit", home=tmp_path)
    assert p.returncode == 0, p.stderr
    data = json.loads(p.stdout)
    assert data["slot"] in ("day", "night") and data["outfit"]


def test_outfit_get_outfit_slot_day(tmp_path):
    p = run_cli("outfit", "get-outfit", "--slot", "day", home=tmp_path)
    assert p.returncode == 0
    assert json.loads(p.stdout)["slot"] == "day"


def test_outfit_get_outfit_slot_night(tmp_path):
    p = run_cli("outfit", "get-outfit", "--slot", "night", home=tmp_path)
    assert p.returncode == 0
    assert json.loads(p.stdout)["slot"] == "night"


def test_outfit_get_outfit_scene_ctx_rc0(tmp_path):
    p = run_cli("outfit", "get-outfit", "--slot", "day",
                "--scene-ctx", "三亚海边", home=tmp_path)
    assert p.returncode == 0
    assert json.loads(p.stdout)["outfit"]


def test_outfit_regen_forces_fresh(tmp_path):
    run_cli("outfit", "get-outfit", "--slot", "day", home=tmp_path)
    p = run_cli("outfit", "regen", "--slot", "day", home=tmp_path)
    assert p.returncode == 0
    assert json.loads(p.stdout)["fresh"] is True


def test_outfit_status_rc0_json(tmp_path):
    run_cli("outfit", "get-outfit", home=tmp_path)
    p = run_cli("outfit", "status", home=tmp_path)
    assert p.returncode == 0
    assert isinstance(json.loads(p.stdout), dict)


# ---------------------------------------------------------------------------
# travel-play  [--dry-run] [--out-dir D]（唯一带 argparse --help 的入口）
# ---------------------------------------------------------------------------

def test_play_help_rc0(tmp_path):
    p = run_cli("play", "--help", home=tmp_path)
    assert p.returncode == 0
    assert "--dry-run" in p.stdout and "--out-dir" in p.stdout


def test_play_dry_run_no_photo_rc0(tmp_path):
    p = run_cli("play", "--dry-run", home=tmp_path)
    assert p.returncode == 0, p.stderr
    data = json.loads(p.stdout)
    assert data["photo"] is None and data["prompt"]


def test_play_out_dir_rc0(tmp_path):
    out = tmp_path / "shots"
    p = run_cli("play", "--out-dir", str(out), home=tmp_path)
    assert p.returncode == 0, p.stderr
    photo = json.loads(p.stdout)["photo"]
    assert photo and photo.endswith(".svg")
    assert Path(photo).resolve().is_relative_to(out.resolve())


# ---------------------------------------------------------------------------
# 三入口「无 --help」现状（AGENTS.md §三② 注）：--help 被当普通子命令/原话 → rc=1
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("module", ["route_state", "image_dispatch", "outfit"])
def test_handwritten_clis_have_no_help_flag(tmp_path, module):
    p = run_cli(module, "--help", home=tmp_path)
    assert p.returncode == 1, f"{module} 不应支持 --help（现状）：{p.stdout}"
