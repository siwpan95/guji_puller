# -*- coding: utf-8 -*-
"""daizhige 来源适配器。

来源：daizhige-org/daizhigev20（data 分支），29k+ 文献 Markdown 化。
通道：GitHub contents / blobs API（raw.githubusercontent.com 实测被网络
阻断，api.github.com 与 git https 直连可达）。

大文件策略：首次拉取用 git/trees?recursive=1 缓存全树 path→sha 映射到
.cache/daizhige_tree.json；此后一律按 sha 走 blobs API（≤100MB 均可），
规避 contents API 的 1MB 内容限制与重复配额消耗。

许可：古籍原文公有领域主张，数据集本体无明示开源许可 —— 仅本地存档、
不重分发（见 kanseki/README.md 借鉴记账）。
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from . import (b64_text, cache_dir, clean_line, gh_api, github_token, qs,
               split_paragraphs, write_entries)

REPO = "daizhige-org/daizhigev20"
REF = "data"
TREE_CACHE = "daizhige_tree.json"


# ---------------------------------------------------------------- fetch

def _load_tree(kanseki_dir: Path, token: str | None) -> dict:
    """全树 path→sha 映射，带缓存（29k 条目，单次 API 拉全）。"""
    cd = cache_dir(kanseki_dir)
    f = cd / TREE_CACHE
    if f.is_file():
        return json.loads(f.read_text(encoding="utf-8"))
    print("    [daizhige] 首次构建全树 sha 缓存（一次 API 调用）…")
    d = gh_api(f"repos/{REPO}/git/trees/{REF}?recursive=1", token=token)
    if d.get("truncated"):
        raise RuntimeError("git trees 响应被截断，需改用逐级目录方案")
    m = {it["path"]: it["sha"]
         for it in d["tree"] if it["type"] == "blob"}
    f.write_text(json.dumps(m, ensure_ascii=False), encoding="utf-8")
    print(f"    [daizhige] 缓存 {len(m)} 个文件 sha → {f.name}")
    return m


def fetch(book: dict, kanseki_dir: Path) -> Path:
    token = github_token()
    tree = _load_tree(kanseki_dir, token)
    ref = book["ref"]
    if ref not in tree:
        raise FileNotFoundError(
            f"[daizhige] manifest.ref 不存在于 {REPO}:{REF} —— {ref}\n"
            f"  可在 https://github.com/{REPO}/tree/{REF} 核对路径")
    sha = tree[ref]
    cd = cache_dir(kanseki_dir)
    raw = cd / ("dzg_" + sha[:16] + ".md")
    if raw.is_file() and raw.stat().st_size > 0:
        return raw
    d = gh_api(f"repos/{REPO}/git/blobs/{sha}", token=token)
    raw.write_text(b64_text(d["content"]), encoding="utf-8")
    return raw


# ---------------------------------------------------------------- parse

RE_META_END = re.compile(r"^---\s*$")
RE_H1 = re.compile(r"^#\s+(.+)$")


def _strip_frontmatter(text: str) -> tuple[dict, str]:
    """返回 (frontmatter dict, 正文)。"""
    meta: dict = {}
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return meta, text
    end = None
    for i, ln in enumerate(lines[1:], 1):
        if RE_META_END.match(ln):
            end = i
            break
    if end is None:
        return meta, text
    for ln in lines[1:end]:
        m = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", ln)
        if m and m.group(2).strip():
            meta[m.group(1)] = m.group(2).strip()
    return meta, "\n".join(lines[end + 1:])


RE_PUNCT = re.compile(r"[。，：；！？、,.:;!?]")
RE_SEQ = re.compile(r"^[\dⅰ-ⅿⅯ\\.\s]+")
RE_JUAN_KW = re.compile(r"(第[一二三四五六七八九十百零\d]+|卷[一二三四五六七八九十百零\d]+)")


def _is_juan_title(content: str) -> bool:
    """daizhige 卷题判定：短行 + 无句读 + 命中结构特征之一
    （「第N」「卷N」、全角括注、序号开头）。

    2026-12-01 实测样本：「学而第一」「卷二 梁惠王下」「01\\. 乾（卦一）」
    「ⅰ（乾下乾上）」。短段落（如「子曰：……」）带句读会被排除；
    纯序号行（如周易爻标记「ⅰ」）判为正文并入所在条目。
    """
    if len(content) > 24:
        return False
    body = re.sub(r"^[\dⅰ-ⅿⅯ]+[.、．]?\s*", "", content)   # 剥序号前缀
    if not body:                     # 纯序号行（如「ⅰ」）→ 正文
        return False
    if re.fullmatch(r"[（(][^）)]*[）)]", body):   # 纯括注行（爻位标记等）→ 正文
        return False
    if RE_PUNCT.search(body):
        return False
    return bool(RE_JUAN_KW.search(body) or "（" in body or "(" in body)


def _juan_display(content: str) -> str:
    """卷题展示名：剥「01.」型数字序号前缀，保留原书卷名。"""
    t = re.sub(r"^\d+[.、．]\s*", "", content)
    return t or content


def _entries_from_body(body: str) -> list[dict]:
    """拆卷规则（v3）：全角缩进短行按结构特征判卷题，长行为段落，
    无命中时整篇单条兜底。"""
    entries: list[dict] = []
    cur_title, cur_lines = None, []

    def flush():
        if cur_title is None:
            return
        paras = split_paragraphs("\n".join(cur_lines))
        if paras:
            entries.append({"title": cur_title,
                            "text": "\n\n".join(paras)})

    for ln in body.splitlines():
        m = re.match(r"^[　\s]{2,}(.+?)\s*$", ln)
        if m and m.group(1) and not ln.startswith("    "):
            content = m.group(1).replace("\\.", ".").strip()
            if content and _is_juan_title(content):   # 卷题行
                flush()
                cur_title, cur_lines = _juan_display(content), []
            elif content:                             # 长全角行 = 段落
                cur_lines.append(clean_line(ln))
        elif ln.strip():
            cur_lines.append(clean_line(ln))
    flush()
    if not entries:  # 无卷题标记 → 整篇单条
        paras = split_paragraphs(body)
        entries.append({"title": "正文",
                        "text": "\n\n".join(paras)})
    return entries


def parse(book: dict, raw_path: Path, out_dir: Path) -> list[dict]:
    text = raw_path.read_text(encoding="utf-8")
    meta, body = _strip_frontmatter(text)
    # 去掉正文开头与书名重复的首行
    body_lines = body.splitlines()
    if body_lines and body_lines[0].strip() == book["title"].split("（")[0]:
        body = "\n".join(body_lines[1:])
    entries = _entries_from_body(body)
    for i, e in enumerate(entries, 1):
        e["seq"] = i
        e["chars"] = len(e["text"])
    return write_entries(entries, out_dir)
