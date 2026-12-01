# -*- coding: utf-8 -*-
"""kanseki.sources —— 古籍来源适配器注册表与公共工具。

来源接口约定（鸭子类型，各适配器模块实现同名函数）：

    fetch(book, kanseki_dir) -> Path
        拉取原始文本到缓存，返回 raw 文件路径。
    parse(book, raw_path, out_dir) -> list[dict]
        解析 raw 为条目列表，每条 {"seq", "title", "text", "chars"}，
        并把单篇 markdown 写入 out_dir / "markdown"。

零第三方依赖：urllib / json / base64 / re / subprocess / hashlib。
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent

USER_AGENT = (
    "guji_puller/0.1 (local archive; "
    "contact siwpan@users.noreply.gitee.com)"
)


# ---------------------------------------------------------------- HTTP 基件

def http_get(url: str, *, headers: dict | None = None,
             timeout: int = 30, retries: int = 3) -> bytes:
    """串行 GET，指数退避重试。urllib 自动透传标准代理环境变量。"""
    h = {"User-Agent": USER_AGENT}
    if headers:
        h.update(headers)
    last = None
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers=h)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001
            last = e
            wait = 2 ** i
            print(f"    GET 失败({i + 1}/{retries}): {e}，{wait}s 后重试",
                  file=sys.stderr)
            import time
            time.sleep(wait)
    raise RuntimeError(f"GET 最终失败: {url}") from last


def github_token() -> str | None:
    """GitHub 令牌：环境变量 GITHUB_TOKEN 优先，其次 git credential fill。"""
    tok = os.environ.get("GITHUB_TOKEN")
    if tok:
        return tok
    try:
        out = subprocess.run(
            ["git", "credential", "fill"],
            input="protocol=https\nhost=github.com\n\n",
            capture_output=True, text=True, timeout=15,
        ).stdout
        for line in out.splitlines():
            if line.startswith("password="):
                return line.split("=", 1)[1] or None
    except Exception:  # noqa: BLE001
        pass
    return None


def gh_api(path: str, *, token: str | None = None) -> dict:
    """api.github.com GET，返回 json。带 token 提升限额（匿名 60/h）。"""
    url = f"https://api.github.com/{path}"
    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = "token " + token
    return json.loads(http_get(url, headers=headers))


# ---------------------------------------------------------------- 缓存

def cache_dir(kanseki_dir: Path) -> Path:
    d = kanseki_dir / ".cache"
    d.mkdir(parents=True, exist_ok=True)
    return d


def url_sha16(url: str) -> str:
    """URL → 16 位十六进制短标识（缓存文件名用）。"""
    return hashlib.sha256(url.encode("utf-8")).hexdigest()[:16]


# ---------------------------------------------------------------- 清洗

RE_PB = re.compile(r"<pb:[^>]*>")          # kanripo 页边界标记
RE_WS = re.compile(r"[ \t\u3000]+\n")      # 行尾空白（含全角空格）


def clean_line(line: str) -> str:
    """去页边界标记、行尾空白、行首全角缩进（daizhige txt 排版残留）。"""
    s = RE_WS.sub("\n", RE_PB.sub("", line))
    return s.lstrip("　")


def split_paragraphs(text: str) -> list[str]:
    """¶ 或空行视为段落分隔，返回去空段列表。"""
    text = text.replace("¶", "\n")
    parts = re.split(r"\n\s*\n", text)
    return [p.strip() for p in parts if p.strip()]


def write_entries(entries: list[dict], out_dir: Path) -> list[dict]:
    """把条目写成 markdown/NNNN_标题.md，返回带回填 path 的条目列表。"""
    md = out_dir / "markdown"
    md.mkdir(parents=True, exist_ok=True)
    for e in entries:
        name = f"{e['seq']:04d}_{safe_name(e['title'])}.md"
        rel = f"markdown/{name}"
        (md / name).write_text(
            f"# {e['title']}\n\n{e['text']}\n", encoding="utf-8")
        e["path"] = rel
    return entries


def safe_name(title: str, limit: int = 40) -> str:
    """标题 → 安全文件名（去路径非法字符，超长截断）。"""
    s = re.sub(r'[\\/:*?"<>|\r\n\t]+', "_", title).strip(" ._")
    return (s[:limit] or "untitled")


def b64_text(content_b64: str) -> str:
    return base64.b64decode(content_b64).decode("utf-8")


def qs(s: str) -> str:
    return urllib.parse.quote(s, safe="")
