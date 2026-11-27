#!/usr/bin/env python3
"""album.py — 相册元数据单文件索引（唯一读写口）。

索引: <TRAVEL_HOME>/album-index.json
  { "version": 1, "images": { "<图片文件名>.jpg": {spot,route,city,date,intro} } }

设计（复制自原 album_index.py，只改接线）:
  - 写入走 flock（读-改-写全程）+ 临时文件 os.replace 原子替换，防并发丢更新
  - 文件缺失/损坏 → 当空索引（不阻塞出图）
  - 路径每次求值（TRAVEL_HOME 可变，不走模块级常量）
"""
import fcntl
import json
import os
from pathlib import Path

from travel import paths


def _out_dir():
    return str(paths.album_dir())


def _index_path():
    return str(paths.album_index_file())


def _lock_path():
    return _index_path() + ".lock"


def _empty():
    return {"version": 1, "images": {}}


def load():
    """读索引；缺失/损坏返回空结构。"""
    try:
        with open(_index_path(), encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict) and isinstance(data.get("images"), dict):
            data.setdefault("version", 1)
            return data
    except (OSError, ValueError):
        pass
    return _empty()


def get(name):
    """按图片文件名取元数据；无则 None。"""
    return load()["images"].get(name)


def upsert(name, meta):
    """写入/覆盖一张图的元数据（flock 罩读-改-写，原子落盘）。"""
    try:
        os.makedirs(_out_dir(), exist_ok=True)
        with open(_lock_path(), "w", encoding="utf-8") as lf:
            fcntl.flock(lf, fcntl.LOCK_EX)
            try:
                data = load()
                data["images"][name] = meta
                _save(data)
            finally:
                fcntl.flock(lf, fcntl.LOCK_UN)
    except OSError:
        # 锁/写盘失败 best-effort：不阻塞出图
        pass


def remove(name):
    """移除一条图的元数据（flock 罩读-改-写，原子落盘）；不存在返回 False。

    只动索引不动图片文件——文件搬迁/删除由调用方负责。
    """
    try:
        with open(_lock_path(), "w", encoding="utf-8") as lf:
            fcntl.flock(lf, fcntl.LOCK_EX)
            try:
                data = load()
                if name not in data["images"]:
                    return False
                data["images"].pop(name)
                _save(data)
                return True
            finally:
                fcntl.flock(lf, fcntl.LOCK_UN)
    except OSError:
        return False


def _save(data):
    tmp = _index_path() + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, _index_path())


def list_imgs(prefixes=("自拍-",)):
    """列出已收录图片（修改时间倒序）；收录 = 落盘目录内匹配前缀的图片文件。"""
    out = Path(_out_dir())
    if not out.is_dir():
        return []
    imgs = [p for p in out.iterdir()
            if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".svg", ".webp")
            and p.name.startswith(prefixes)]
    imgs.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return imgs
