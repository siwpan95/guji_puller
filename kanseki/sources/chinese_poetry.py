# -*- coding: utf-8 -*-
"""chinese_poetry 来源适配器。

来源：chinese-poetry/chinese-poetry（GitHub，**MIT**）—— 最全中华古诗词
结构化 JSON 数据库（诗经 305 篇 / 论语 20 篇 / 楚辞 / 曹操诗集 /
古文观止 / 唐诗三百首 / 幽梦影 等，另有全唐诗、宋词等大部头可选）。
许可：**MIT**（可自由使用、修改、再分发；随书仍注明来源与许可）。

通道：与 daizhige 同型 —— api.github.com contents/blobs API
（raw.githubusercontent.com 与 git clone 实测被网络阻断；codeload zip
可达但 454 MB 整包过重，选书制只需单文件 → blobs API 最省）。

JSON 形态（2026-12-03 实测三采样）：
  1. 诗体：list[{title, chapter, section, content: [行…]}]
  2. 语录体：list[{chapter, paragraphs: [段…]}]（论语）
  3. 分卷体：dict{卷名: list[{title, paragraphs|content}]}（古文观止）
parse 统一拍平为条目；title 自动带「章/节」前缀提高可检索性并避免重名。
"""
from __future__ import annotations

import json
from pathlib import Path

from . import (cache_dir, gh_api, github_token, write_entries)

REPO = "chinese-poetry/chinese-poetry"
REF = "master"
TREE_CACHE = "chinese_poetry_tree.json"


# ---------------------------------------------------------------- fetch

def _load_tree(kanseki_dir: Path, token: str | None) -> dict:
    """全树 path→sha 映射，带缓存（单次 API 调用）。"""
    cd = cache_dir(kanseki_dir)
    f = cd / TREE_CACHE
    if f.is_file():
        return json.loads(f.read_text(encoding="utf-8"))
    print("    [chinese-poetry] 首次构建全树 sha 缓存（一次 API 调用）…")
    d = gh_api(f"repos/{REPO}/git/trees/{REF}?recursive=1", token=token)
    if d.get("truncated"):
        raise RuntimeError("git trees 响应被截断，需改用逐级目录方案")
    m = {it["path"]: it["sha"]
         for it in d["tree"] if it["type"] == "blob"}
    f.write_text(json.dumps(m, ensure_ascii=False), encoding="utf-8")
    print(f"    [chinese-poetry] 缓存 {len(m)} 个文件 sha → {f.name}")
    return m


def fetch(book: dict, kanseki_dir: Path) -> Path:
    token = github_token()
    tree = _load_tree(kanseki_dir, token)
    ref = book["ref"]
    if ref not in tree:
        raise FileNotFoundError(
            f"[chinese-poetry] manifest.ref 不存在于 {REPO}:{REF} —— {ref}\n"
            f"  可在 https://github.com/{REPO}/tree/{REF} 核对路径")
    sha = tree[ref]
    cd = cache_dir(kanseki_dir)
    raw = cd / ("cp_" + sha[:16] + ".json")
    if raw.is_file() and raw.stat().st_size > 0:
        return raw
    d = gh_api(f"repos/{REPO}/git/blobs/{sha}", token=token)
    import base64
    raw.write_bytes(base64.b64decode(d["content"]))
    return raw


# ---------------------------------------------------------------- parse

def _entry_title(prefixes: list[str], title: str) -> str:
    parts = [p for p in prefixes if p and p not in ("", "其他", "正文")]
    if title and title not in parts:
        parts.append(title)
    return "·".join(parts) or "正文"


def _text_of(item: dict) -> str | None:
    """content 行 / paragraphs 段 → 空行分段文本。

    返回 None 表示该节点是**嵌套容器**（content 是 dict 列表），
    由 _flatten 递归下钻，绝不把 dict str() 当正文。
    """
    lines = item.get("content") if item.get("content") is not None \
        else item.get("paragraphs")
    if lines is None:
        return None
    if isinstance(lines, list) and lines and isinstance(lines[0], dict):
        return None
    if isinstance(lines, str):
        lines = [lines]
    return "\n\n".join(str(x).strip() for x in lines if str(x).strip())


def _node_title(item: dict) -> str:
    return (item.get("title") or item.get("type")
            or item.get("chapter") or "")


def _flatten(data, prefixes: list[str]) -> list[tuple[str, str]]:
    """递归拍平：list[dict] / dict{卷: list}，返回 [(title, text)]。"""
    out: list[tuple[str, str]] = []
    if isinstance(data, list):
        for it in data:
            if isinstance(it, dict):
                text = _text_of(it)
                if text is None:                      # 嵌套容器 → 下钻
                    out.extend(_flatten(
                        it.get("content"), prefixes + [_node_title(it)]))
                    continue
                title = it.get("title") or it.get("chapter") or ""
            elif isinstance(it, str):
                title, text = "", it.strip()
            else:
                continue
            if not text:
                continue
            out.append((_entry_title(prefixes, title), text))
    elif isinstance(data, dict):
        # dict{字段: 值}：容器值下钻，超长字符串整篇兜底
        for k, v in data.items():
            if isinstance(v, (list, dict)):
                out.extend(_flatten(v, prefixes + [str(k)]))
            elif isinstance(v, str) and len(v) > 80:
                out.append((_entry_title(prefixes, ""), v.strip()))
    return out


def parse(book: dict, raw_path: Path, out_dir: Path) -> list[dict]:
    data = json.loads(raw_path.read_text(encoding="utf-8"))
    flat = _flatten(data, [])
    if not flat:
        raise RuntimeError(f"[chinese-poetry] {book['ref']} 解析出 0 条"
                           "（JSON 形态不在已知三种之内，需补形态）")
    entries = []
    for i, (title, text) in enumerate(flat, 1):
        entries.append({"seq": i, "title": title,
                        "text": text, "chars": len(text)})
    return write_entries(entries, out_dir)
