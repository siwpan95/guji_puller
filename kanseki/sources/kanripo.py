# -*- coding: utf-8 -*-
"""Kanripo（漢籍リポジトリ）来源适配器。

来源：github.com/kanripo —— 一书一仓（KR 号），CC BY-SA 4.0。
格式：org-mode（mandoku）纯文本，一文件 ≈ 一卷/篇组：
    #+TITLE: 书名   #+PROPERTY: JUAN n   *** x.y　篇题   ¶ 段分隔
通道：git https 直连 github.com（实测可达），clone --depth 1 缓存复用。

许可：CC BY-SA 4.0 —— 落地 library/ 时随书附许可标注；如重分发需
整体以 CC BY-SA 4.0 提供（见 kanseki/README.md 借鉴记账）。
"""
from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

from . import cache_dir, clean_line, split_paragraphs, write_entries

ORG_URL = "https://github.com/kanripo/{kr}.git"


# ---------------------------------------------------------------- fetch

def fetch(book: dict, kanseki_dir: Path) -> Path:
    kr = book["ref"]
    dst = cache_dir(kanseki_dir) / "kanripo" / kr
    if not (dst / ".git").is_dir():
        if dst.exists():
            shutil.rmtree(dst)
        dst.parent.mkdir(parents=True, exist_ok=True)
        print(f"    [kanripo] git clone --depth 1 {ORG_URL.format(kr=kr)}")
        r = subprocess.run(
            ["git", "clone", "--depth", "1", "-q",
             ORG_URL.format(kr=kr), str(dst)],
            capture_output=True, text=True, timeout=600)
        if r.returncode != 0:
            raise RuntimeError(
                f"[kanripo] clone 失败: {r.stderr.strip()[:300]}")
    return dst


# ---------------------------------------------------------------- parse

RE_TITLE = re.compile(r"^#\+TITLE:\s*(.+)$")
RE_HEADING = re.compile(r"^(\*+)\s+(.+)$")
# 普通行篇题：如 "1.1《五帝本紀》"（本纪/世家/列传卷不带 org 星号）；
# 允许行首杂散数字前缀（KR2a0001 实测 "1 1.12《孝武本紀》" 噪声）
RE_PLAIN = re.compile(r"^(?:\d+\s+)?(\d+\.\d+)[　\s]*[《〈](.+)[》〉]\s*$")


def _heading_of(ln: str) -> str | None:
    """识别篇题行；返回清洗后的篇题，非篇题返回 None。

    规则：
      - org 星号行（**/***) 与普通行 "N.M《篇名》" 均为候选；
      - 行尾游离 "|" 先剥掉（2.10《…》| 的数据源噪声）；
      - 剥后中部仍含 "|" 的是年表纪年/表格行（mandoku 把纪年也标为 ***），
        并入正文而非当篇题。
    """
    m = RE_HEADING.match(ln)
    if m and len(m.group(1)) >= 2:
        t = m.group(2).rstrip("|").strip()
    else:
        m2 = RE_PLAIN.match(ln)
        if not m2:
            return None
        t = f"{m2.group(1)}《{m2.group(2)}》"
    if "|" in t:
        return None
    return t or None


def _book_title(src: Path, fallback: str) -> str:
    for f in sorted(src.glob("*.txt")):
        for ln in f.read_text(encoding="utf-8").splitlines()[:10]:
            m = RE_TITLE.match(ln)
            if m:
                return m.group(1).strip()
    return fallback


def parse(book: dict, src: Path, out_dir: Path) -> list[dict]:
    entries: list[dict] = []
    seq = 0
    for f in sorted(src.glob("*.txt")):
        cur_title, cur = None, []

        def flush():
            nonlocal seq
            if cur_title is None:
                return
            paras = split_paragraphs("\n".join(cur))
            if paras:
                seq += 1
                entries.append({
                    "seq": seq, "title": cur_title,
                    "text": "\n\n".join(paras),
                    "chars": len("\n\n".join(paras)),
                })

        for ln in f.read_text(encoding="utf-8").splitlines():
            if ln.startswith("#"):            # org 指令行（TITLE/PROPERTY…）
                continue
            t = _heading_of(ln)
            if t is not None:                 # 篇题行（org 或普通行形式）
                flush()
                cur_title = t
                cur = []
            else:
                cur.append(clean_line(ln))
        flush()
    if not entries:
        raise RuntimeError(f"[kanripo] {book['ref']} 未解析出任何篇目")
    return write_entries(entries, out_dir)
