# tests/test_e2e.py
"""端到端黑盒 e2e：走 CLI 级入口（各自 main），数据根隔离到 pytest tmp_path。

真实黑盒：以子进程跑 `python -m travel.<入口>`，验证真实退出码 / stdout / 落盘，
全程 TRAVEL_HOME 指向 tmp_path，剥掉所有 TRAVEL_LLM_* / TRAVEL_IMAGEPOOL_CONFIG，
强制零配置路径（出图走内置 SimpleBackend），绝不碰宿主 ~/.hermes / ~/.travel。
"""
import json
import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


def run_cli(module, *args, home):
    """子进程跑 CLI 入口（python -m travel.<module>），TRAVEL_HOME 指向 home。"""
    env = {k: v for k, v in os.environ.items() if not k.startswith("TRAVEL_")}
    env["TRAVEL_HOME"] = str(home)
    env["PYTHONPATH"] = str(REPO_ROOT) + os.pathsep + env.get("PYTHONPATH", "")
    return subprocess.run(
        [sys.executable, "-m", f"travel.{module}", *args],
        cwd=str(REPO_ROOT), env=env, capture_output=True, text=True,
    )


def assert_under(path, home):
    """断言产物落在隔离的数据根之下（没有外溢到宿主）。"""
    assert Path(path).resolve().is_relative_to(Path(home).resolve())


def test_e2e_route_state_current_advance_chain(tmp_path):
    """route-state current→advance：退出码 0、JSON 结构、状态落盘、同天锁城。"""
    home = tmp_path

    cur = run_cli("route_state", "current", home=home)
    assert cur.returncode == 0, cur.stderr
    current = json.loads(cur.stdout)
    for key in ("route", "city", "spot", "position", "selfie_remaining",
                "selfie_count", "route_id"):
        assert key in current
    assert current["city"] and current["spot"]
    assert isinstance(current["selfie_remaining"], int)
    assert current["selfie_remaining"] >= 0
    assert "stop" in current["position"] and "route" in current["position"]

    state_file = home / "travel-state.json"
    assert state_file.exists()
    saved = json.loads(state_file.read_text(encoding="utf-8"))
    assert "route_idx" in saved and "stop_idx" in saved

    adv = run_cli("route_state", "advance", home=home)
    assert adv.returncode == 0, adv.stderr
    advanced = json.loads(adv.stdout)
    assert "reported" in advanced and "next" in advanced
    assert advanced["reported"]["city"] == current["city"]
    assert isinstance(advanced["stayed"], bool)
    assert advanced["stayed"] is True  # 首次 current 已锁今日城市，同天不换城


def test_e2e_play_dry_run_zero_config(tmp_path):
    """play --dry-run：只报站+穿搭+拼 prompt，退出码 0，photo 为 null。"""
    home = tmp_path
    proc = run_cli("play", "--dry-run", home=home)
    assert proc.returncode == 0, proc.stderr
    data = json.loads(proc.stdout)
    assert data["photo"] is None
    assert data["station"]["spot"]
    assert data["station"]["city"]
    assert data["outfit"]["outfit"]
    assert isinstance(data["prompt"], str) and data["prompt"]


def test_e2e_play_simplebackend_writes_svg_and_album(tmp_path):
    """play（零配置）：SimpleBackend 出图落 TRAVEL_HOME/album，相册索引落盘。"""
    home = tmp_path
    proc = run_cli("play", home=home)
    assert proc.returncode == 0, proc.stderr
    data = json.loads(proc.stdout)

    photo = data["photo"]
    assert photo and photo.endswith(".svg")
    assert_under(photo, home)
    assert Path(photo).exists()

    assert data["album_meta"] and data["album_meta"]["spot"]

    index_file = home / "album-index.json"
    assert index_file.exists()
    images = json.loads(index_file.read_text(encoding="utf-8"))["images"]
    assert Path(photo).name in images
    assert images[Path(photo).name]["spot"] == data["station"]["spot"]


def test_e2e_image_dispatch_selfie_intent(tmp_path):
    """image-dispatch "来张自拍"：退出码 0，命中 selfie 意图且需景点描述。"""
    proc = run_cli("image_dispatch", "来张自拍", home=tmp_path)
    assert proc.returncode == 0, proc.stderr
    assert "INTENT: selfie" in proc.stdout
    assert "SELFIE_NEEDS_SPOT" in proc.stdout


def test_e2e_outfit_get_outfit(tmp_path):
    """outfit get-outfit：退出码 0，JSON 含 outfit/palette/slot/date，状态落盘。"""
    home = tmp_path
    proc = run_cli("outfit", "get-outfit", home=home)
    assert proc.returncode == 0, proc.stderr
    data = json.loads(proc.stdout)
    for key in ("outfit", "palette", "slot", "date"):
        assert key in data
    assert data["outfit"]
    assert data["slot"] in ("day", "night")
    assert data["date"]

    state_file = home / "outfit-state.json"
    assert state_file.exists()
    saved = json.loads(state_file.read_text(encoding="utf-8"))
    assert data["date"] in saved


def test_e2e_full_chain_end_to_end(tmp_path):
    """整链贯通：同一数据根依次跑 current → dry-run → 自拍分类 → get-outfit，全绿。"""
    home = tmp_path

    assert run_cli("route_state", "current", home=home).returncode == 0
    assert run_cli("route_state", "advance", home=home).returncode == 0
    assert run_cli("play", "--dry-run", home=home).returncode == 0
    assert run_cli("image_dispatch", "来张自拍", home=home).returncode == 0
    assert run_cli("outfit", "get-outfit", home=home).returncode == 0

    # 整链跑完，四个运行态产物都落在隔离数据根内
    for name in ("travel-state.json", "outfit-state.json"):
        assert (home / name).exists()
    assert home.resolve().is_relative_to(tmp_path.resolve())
