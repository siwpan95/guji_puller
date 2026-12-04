# -*- coding: utf-8 -*-
"""中文维基文库（zh.wikisource.org）来源适配器。

通道：MediaWiki Action API（action=query + prop=extracts 纯文本提取）。
合规：串行请求（≥1s 间隔）、明确 UA、遵守 WMF API 使用指引
（2026-03 起匿名请求有全局限速，被限流时按提示退避）。

网络现实：zh.wikisource.org 实测被阻断；urllib 自动透传标准代理环境
变量（HTTPS_PROXY 等），manifest 中此类条目标 requires_proxy=true、
默认 enabled=false，由使用者配置代理后手工启用。

许可：默认 CC BY-SA 3.0（部分页面为公有领域）——落地 library/ 时随
书附许可标注；重分发需署名并以同方式共享。
"""
from __future__ import annotations

import json
import time
from pathlib import Path

from . import http_get, qs, split_paragraphs, write_entries

API = "https://zh.wikisource.org/w/api.php"


# ---------------------------------------------------------------- fetch

MIN_EXTRACT_CHARS = 50   # 低于此视为目录页/消歧页（如《論語》总目）


def _mw_get(params: dict) -> dict:
    url = API + "?" + "&".join(f"{k}={qs(str(v))}" for k, v in params.items())
    return json.loads(http_get(url).decode("utf-8"))


def _list_subpages(title: str) -> list[str]:
    """列出 title/ 下的子页（MediaWiki list=allpages 前缀过滤）。"""
    d = _mw_get({"action": "query", "format": "json", "formatversion": "2",
                 "list": "allpages", "apprefix": f"{title}/",
                 "apnamespace": 0, "aplimit": "max"})
    pages = [p["title"] for p in d.get("query", {}).get("allpages", [])]
    time.sleep(1.0)                           # WMF 合规：请求间隔 ≥1s
    return pages


def fetch(book: dict, kanseki_dir: Path) -> Path:
    from . import cache_dir, url_sha16
    title = book["ref"]
    params = {
        "action": "query", "format": "json", "formatversion": "2",
        "prop": "extracts", "explaintext": 1, "redirects": 1,
        "titles": title,
    }
    d = _mw_get(params)
    page = (d.get("query", {}).get("pages") or [None])[0]
    if not page or page.get("missing"):
        raise FileNotFoundError(f"[wikisource] 页面不存在: {title}")
    extract = page.get("extract", "")

    # v2：目录页/消歧页（extract 过短）→ 枚举子页逐卷取正文
    if len(extract.strip()) < MIN_EXTRACT_CHARS:
        subs = _list_subpages(title)
        if not subs:
            raise RuntimeError(f"[wikisource] {title} 既无正文也无子页")
        print(f"    [wikisource] {title} 为目录页 → {len(subs)} 个子页逐卷取")
        parts = [f"（維基文庫《{title}》子頁合集）", extract.strip()]
        for sp in subs:
            sd = _mw_get({"action": "query", "format": "json",
                          "formatversion": "2", "prop": "extracts",
                          "explaintext": 1, "redirects": 1, "titles": sp})
            sp_page = (sd.get("query", {}).get("pages") or [None])[0]
            sp_text = (sp_page.get("extract", "") if sp_page else "").strip()
            parts.append(f"## {sp}\n\n{sp_text}" if sp_text
                         else f"## {sp}\n\n（子页无正文）")
            time.sleep(1.0)                   # WMF 合规
        extract = "\n\n".join(parts)

    if not extract.strip():
        raise RuntimeError(f"[wikisource] 页面无正文 extract: {title}")
    raw = cache_dir(kanseki_dir) / (f"ws_{url_sha16(title)}.txt")
    raw.write_text(extract, encoding="utf-8")
    return raw


# ---------------------------------------------------------------- parse

def parse(book: dict, raw_path: Path, out_dir: Path) -> list[dict]:
    text = raw_path.read_text(encoding="utf-8")
    title = book["ref"]

    # v2 形态：子页合集（## 子页标题 分节）
    if text.startswith("（維基文庫") and "\n## " in text:
        entries = []
        for i, block in enumerate(text.split("\n## ")[1:], 1):
            head, _, body = block.partition("\n\n")
            paras = split_paragraphs(body)
            t = "\n\n".join(paras)
            if not t:
                continue
            entries.append({"seq": len(entries) + 1,
                            "title": head.strip(), "text": t,
                            "chars": len(t)})
        if entries:
            return write_entries(entries, out_dir)

    # v1 形态：单页整录
    paras = split_paragraphs(text)
    entries = [{
        "seq": 1, "title": title, "text": "\n\n".join(paras),
        "chars": len("\n\n".join(paras)),
    }]
    return write_entries(entries, out_dir)
