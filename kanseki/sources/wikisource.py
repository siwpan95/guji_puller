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

def fetch(book: dict, kanseki_dir: Path) -> Path:
    from . import cache_dir, url_sha16
    title = book["ref"]
    params = {
        "action": "query", "format": "json", "formatversion": "2",
        "prop": "extracts", "explaintext": 1, "redirects": 1,
        "titles": title,
    }
    url = API + "?" + "&".join(f"{k}={qs(str(v))}" for k, v in params.items())
    data = http_get(url)                      # 串行；每次调用即一次请求
    d = json.loads(data.decode("utf-8"))
    page = (d.get("query", {}).get("pages") or [None])[0]
    if not page or page.get("missing"):
        raise FileNotFoundError(f"[wikisource] 页面不存在: {title}")
    extract = page.get("extract", "")
    if not extract.strip():
        raise RuntimeError(f"[wikisource] 页面无正文 extract: {title}")
    raw = cache_dir(kanseki_dir) / (f"ws_{url_sha16(title)}.txt")
    raw.write_text(extract, encoding="utf-8")
    time.sleep(1.0)                           # WMF 合规：请求间隔 ≥1s
    return raw


# ---------------------------------------------------------------- parse

def parse(book: dict, raw_path: Path, out_dir: Path) -> list[dict]:
    text = raw_path.read_text(encoding="utf-8")
    title = book["ref"]
    paras = split_paragraphs(text)
    entries = [{
        "seq": 1, "title": title, "text": "\n\n".join(paras),
        "chars": len("\n\n".join(paras)),
    }]
    # 注：分卷页（如論語各卷子页）为 v2 扩展；v1 单页整录。
    return write_entries(entries, out_dir)
