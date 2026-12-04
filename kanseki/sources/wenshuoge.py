# -*- coding: utf-8 -*-
"""文硕阁（wenshuoge.com）来源适配器。

来源：文硕阁 —— 公共版权书籍整理项目，自述收录约 1.4 万本公版书
（孙子兵法 / 论语 / 菜根谭 / 世说新语 / 文心雕龙…），免费在线阅读与下载、
无需注册、无广告，站方明示「支持下载和二次分享」（见其 /copyright 页）。
许可：公版书 + 站方明示开放 —— 按 public-domain-claim 记账，
重分发前仍建议核对其版权页当前表述。

通道（2026-12-03 实测，全纯 HTTP 零浏览器）：
  1. 全量书目：/sitemap-books-{1..4}.xml（~1.4 万条 /book/{bid}/{书名}）
  2. 书 bootstrap：/read/{bid} 页内 <script id="reader-data" type="application/json">
     （含 revisionId / count / indexUrl）
  3. 章节目录：GET indexUrl → {chapters: [{title, bodyUrl}…], toc, count}
  4. 章节正文：GET bodyUrl → **HTML 片段**（h1 标题 + <p> 段落，干净无广告）

manifest.ref = 书籍页 URL（https://www.wenshuoge.com/book/{bid}/{slug}），
适配器内改走 /read/{bid} 拿 bootstrap。
"""
from __future__ import annotations

import json
import re
import urllib.parse
from pathlib import Path

from . import (cache_dir, http_get, split_paragraphs, url_sha16,
               write_entries)

ORIGIN = "https://www.wenshuoge.com"
UA_HEADER = None  # http_get 自带项目 UA，实测站点接受

RE_READ_DATA = re.compile(
    r'id="reader-data"[^>]*>(.*?)</script>', re.S)


def _bid_from_ref(ref: str) -> str:
    """manifest.ref → 数字 bid（/book/1/xxx 或 /read/1）。"""
    m = re.search(r"/(?:book|read)/(\d+)", ref)
    if not m:
        raise ValueError(f"[wenshuoge] ref 不是书籍页 URL：{ref}")
    return m.group(1)


def _bootstrap(bid: str) -> dict:
    t = http_get(f"{ORIGIN}/read/{bid}").decode("utf-8", "replace")
    m = RE_READ_DATA.search(t)
    if not m:
        raise RuntimeError(f"[wenshuoge] /read/{bid} 无 #reader-data（站点改版？）")
    return json.loads(m.group(1))["bootstrap"]


# ---------------------------------------------------------------- fetch

def fetch(book: dict, kanseki_dir: Path) -> Path:
    """拉 bootstrap → index → 逐章 bodyUrl HTML 片段，串行 0.6s 间隔，
    合并写入缓存 txt（## 章题 分节）。"""
    bid = _bid_from_ref(book["ref"])
    cd = cache_dir(kanseki_dir)
    raw = cd / f"wsg_{bid}.txt"
    if raw.is_file() and raw.stat().st_size > 0:
        return raw
    boot = _bootstrap(bid)
    idx = json.loads(http_get(ORIGIN + boot["indexUrl"]).decode("utf-8"))
    chapters = idx.get("chapters") or []
    if not chapters:
        raise RuntimeError(f"[wenshuoge] bid={bid} index 无 chapters")
    parts = [f"（文硕阁《{idx.get('title') or boot.get('title')}》{len(chapters)} 章）"]
    for ch in chapters:
        title = ch.get("title") or ch.get("chapterId") or "?"
        body_url = ch.get("bodyUrl")
        if not body_url:
            parts.append(f"## {title}\n\n（无 bodyUrl，跳过）")
            continue
        html = http_get(ORIGIN + body_url).decode("utf-8", "replace")
        parts.append(f"## {title}\n\n{html.strip()}")
        import time
        time.sleep(0.6)                    # 礼貌间隔
    raw.write_text("\n\n".join(parts), encoding="utf-8")
    return raw


# ---------------------------------------------------------------- parse

RE_P = re.compile(r"<p[^>]*>(.*?)</p>", re.S)
RE_H1 = re.compile(r"<h1[^>]*>(.*?)</h1>", re.S)


def _strip_tags(s: str) -> str:
    s = re.sub(r"<[^>]+>", "", s)
    return (s.replace("&nbsp;", " ").replace("&amp;", "&")
             .replace("&lt;", "<").replace("&gt;", ">")
             .replace("&quot;", '"').strip())


def parse(book: dict, raw_path: Path, out_dir: Path) -> list[dict]:
    text = raw_path.read_text(encoding="utf-8")
    blocks = text.split("\n## ")[1:]      # 首块是来源标注
    entries = []
    for blk in blocks:
        head, _, html = blk.partition("\n\n")
        title = head.strip()
        # 正文：优先 <p> 段落；无 <p> 时整块剥标签
        paras = [_strip_tags(x) for x in RE_P.findall(html)]
        paras = [p for p in paras if p]
        if not paras:
            paras = [p for p in split_paragraphs(_strip_tags(html)) if p]
        # 章内 h1 与目录标题一致时剥离首段（防重复）
        h1 = _strip_tags(RE_H1.search(html).group(1)) if RE_H1.search(html) else ""
        if paras and h1 and paras[0] == h1:
            paras = paras[1:]
        body = "\n\n".join(paras)
        if not body:
            continue
        entries.append({"seq": len(entries) + 1, "title": title,
                        "text": body, "chars": len(body)})
    if not entries:
        raise RuntimeError(f"[wenshuoge] {book['ref']} 解析出 0 条")
    return write_entries(entries, out_dir)
