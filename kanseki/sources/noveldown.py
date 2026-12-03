# -*- coding: utf-8 -*-
"""noveldown 桥接适配器（原 novel-down，dev-toolkit archive/novel-down @20ed66dd 并入）。

能力：规则驱动的拉取引擎（161 条站点规则，其中文库型古籍站：虚阁网 / 汉典古籍；
ctext.org 为 Cloudflare 存根）。引擎与规则整树收进 guji_puller/noveldown/，
依赖 requests/bs4/soupsieve（独立 requirements，见 noveldown/requirements.txt），
不进 kanseki 主线零依赖。

桥接形态：**子进程**调用 `python -m noveldown.cli fetch <url> --formats txt`
（进程隔离，noveldown 依赖不进 kanseki 解释器），产物 txt 按章拆条。

许可：MIT（全哥 siwpan，原仓 https://gitee.com/siwpan/novel-down 退役归档）。
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

from . import cache_dir, split_paragraphs, write_entries

NOVELDOWN_DIR = Path(__file__).resolve().parent.parent.parent / "noveldown"
MISSING_DEPS_HINT = (
    "[noveldown] 缺依赖。请先安装：pip install -r noveldown/requirements.txt"
    "（requests / beautifulsoup4 / soupsieve）")


def _deps_ok() -> bool:
    for mod in ("requests", "bs4", "soupsieve"):
        try:
            __import__(mod)
        except ImportError:
            return False
    return True


# ---------------------------------------------------------------- fetch

def fetch(book: dict, kanseki_dir: Path) -> Path:
    if not NOVELDOWN_DIR.is_dir():
        raise RuntimeError(f"noveldown 子系统不在: {NOVELDOWN_DIR}")
    if not _deps_ok():
        raise RuntimeError(MISSING_DEPS_HINT)
    out = cache_dir(kanseki_dir) / "noveldown" / book["id"]
    cmd = [sys.executable, "-m", "noveldown.cli", "fetch", book["ref"],
           "-o", str(out), "--formats", "txt", "-q"]
    r = subprocess.run(cmd, cwd=str(NOVELDOWN_DIR), capture_output=True,
                       text=True, encoding="utf-8", errors="replace",
                       timeout=3600)
    if r.returncode != 0:
        raise RuntimeError(
            f"[noveldown] fetch 失败 (exit {r.returncode}): "
            f"{(r.stderr or r.stdout).strip()[:300]}")
    txts = list(out.rglob("*.txt"))
    if not txts:
        raise RuntimeError(f"[noveldown] 无 txt 产物: {out}")
    return txts[0]


# ---------------------------------------------------------------- parse

RE_HEADER = re.compile(r"^={20,}$")
RE_CHAPTER = re.compile(r"^·(.+)$")            # 虚阁网等：· 前缀章题
RE_VOL = re.compile(r"^(卷[一二三四五六七八九十百零\d]+)$")   # 汉典古籍：裸行卷题
RE_SECTION = re.compile(r"^【(正文|简介|校记)】$")


def _cached_titles(raw_path: Path) -> set[str]:
    """从 noveldown 章节缓存取标题集合。

    新版导出 txt 不再带 ``·`` 前缀，章题是「前后空行的短行」；
    单靠形状会误判，所以用缓存的 title 做白名单。
    """
    cache = raw_path.parent.parent / "cache"
    titles: set[str] = set()
    for path in cache.glob("*/*.json"):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        title = str(data.get("title") or "").strip()
        if title:
            titles.add(title)
    return titles


def parse(book: dict, raw_path: Path, out_dir: Path) -> list[dict]:
    lines = raw_path.read_text(encoding="utf-8").splitlines()
    # 跳过头部 ==== 包裹的元数据块
    i = 0
    while i < len(lines) and not RE_HEADER.match(lines[i]):
        i += 1
    if i < len(lines):
        i += 1
        while i < len(lines) and not RE_HEADER.match(lines[i]):
            i += 1
        i += 1

    entries: list[dict] = []
    titles = _cached_titles(raw_path)
    cur_title, cur = "简介", []       # 元数据块后的前置内容（简介等）也保留

    def flush():
        if cur_title is None:
            return
        paras = split_paragraphs("\n".join(cur))
        if paras:
            entries.append({"title": cur_title,
                            "text": "\n\n".join(paras)})

    while i < len(lines):
        ln = lines[i]
        if RE_SECTION.match(ln):                     # 【简介】/【正文】分块标记
            i += 1
            if i < len(lines) and RE_HEADER.match(lines[i]):
                i += 1                               # 跳过块标记后的 ==== 行
            continue
        prev_blank = i == 0 or not lines[i - 1].strip()
        if titles and ln.strip() in titles and prev_blank:
            flush()
            cur_title = ln.strip()
            cur = []
            i += 1
            continue
        m = RE_CHAPTER.match(ln) or RE_VOL.match(ln)
        if m:
            flush()
            cur_title = (m.group(1) or m.group(0)).strip()
            cur = []
        elif ln.strip():
            cur.append(ln)
        i += 1
    flush()
    if not entries:
        raise RuntimeError(f"[noveldown] {book['ref']} 未拆出任何章")
    for k, e in enumerate(entries, 1):
        e["seq"] = k
        e["chars"] = len(e["text"])
    return write_entries(entries, out_dir)
