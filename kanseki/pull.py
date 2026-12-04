#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""kanseki/pull.py —— 古籍统一拉取 CLI（选书制）。

用法：
    python kanseki/pull.py list                 # 列 manifest 书目
    python kanseki/pull.py show <id>            # 单书详情
    python kanseki/pull.py pull <id> [<id> ...] # 拉指定书
    python kanseki/pull.py pull --all           # 拉全部 enabled 书目
    python kanseki/pull.py verify               # library 对账校验

落地形态（一书一目录，进 git）：
    kanseki/library/<id>/
        index.json        条目元数据（与胡适日记分册 schema 对齐）
        markdown/NNNN_卷题.md
        全集.md / 全集.txt  合并产物
        来源许可.md        来源/许可/借用范围三件齐
零第三方依赖（Python 标准库 + git）。
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from sources import daizhige as src_daizhige      # noqa: E402
from sources import kanripo as src_kanripo        # noqa: E402
from sources import wikisource as src_wikisource  # noqa: E402
from sources import noveldown as src_noveldown    # noqa: E402
from sources import chinese_poetry as src_chinese_poetry  # noqa: E402
from sources import wenshuoge as src_wenshuoge    # noqa: E402

SOURCES = {
    "daizhige": src_daizhige,
    "kanripo": src_kanripo,
    "wikisource": src_wikisource,
    "noveldown": src_noveldown,
    "chinese-poetry": src_chinese_poetry,
    "wenshuoge": src_wenshuoge,
}

LICENSE_LINES = {
    "public-domain-claim": (
        "公有领域（原文忠实录入的主张）；数据集本体无明示开源许可。"
        "用途：仅本地存档与个人学习研究，不重分发。"),
    "CC-BY-SA-4.0": (
        "CC BY-SA 4.0（Kanripo 漢籍リポジトリ明示许可）；"
        "如重分发需署名并以同方式共享。"),
    "CC-BY-SA-3.0": (
        "CC BY-SA 3.0（维基文库默认许可，部分页面为公有领域）；"
        "如重分发需署名并以同方式共享。"),
    "MIT": (
        "MIT（chinese-poetry/chinese-poetry 仓库明示许可）；"
        "可自由使用、修改、再分发，须保留许可与版权声明。"),
}


def manifest() -> dict:
    return json.loads((HERE / "manifest.json").read_text(encoding="utf-8"))


def find_book(m: dict, book_id: str) -> dict:
    for b in m["books"]:
        if b["id"] == book_id:
            return b
    raise SystemExit(f"manifest 无此 id: {book_id}")


# ---------------------------------------------------------------- 命令

def cmd_list(_a: argparse.Namespace) -> int:
    m = manifest()
    print(f"{'id':<14} {'来源':<10} {'语言':<8} {'许可':<22} 状态  标题")
    for b in m["books"]:
        pulled = (HERE / "library" / b["id"]).is_dir()
        flag = "✓已拉" if pulled else ("·禁用" if not b.get("enabled") else "")
        proxy = " [需代理]" if b.get("requires_proxy") else ""
        print(f"{b['id']:<14} {b['source']:<10} {b.get('lang','-'):<8} "
              f"{b['license']:<22} {flag:<4}{proxy} {b['title']}")
    return 0


def cmd_show(a: argparse.Namespace) -> int:
    b = find_book(manifest(), a.id)
    print(json.dumps(b, ensure_ascii=False, indent=2))
    return 0


def build_index(book: dict, entries: list[dict], out_dir: Path) -> None:
    index = {
        "book": {
            "id": book["id"], "title": book["title"],
            "source": book["source"], "ref": book["ref"],
            "license": book["license"], "lang": book.get("lang", ""),
        },
        "pulled_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "entries": [
            {"seq": e["seq"], "title": e["title"], "path": e["path"],
             "chars": e["chars"]}
            for e in entries
        ],
    }
    (out_dir / "index.json").write_text(
        json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")


def build_compiled(book: dict, entries: list[dict], out_dir: Path) -> None:
    head = f"# {book['title']}（{book['source']}）\n"
    md_parts = [head]
    txt_parts = [f"{book['title']}（{book['source']}）"]
    for e in entries:
        md_parts.append(f"\n\n## {e['title']}\n\n{e['text']}")
        txt_parts.append(f"\n\n{e['title']}\n\n{e['text']}")
    (out_dir / "全集.md").write_text("".join(md_parts), encoding="utf-8")
    (out_dir / "全集.txt").write_text("\n".join(txt_parts), encoding="utf-8")


def write_license(book: dict, out_dir: Path) -> None:
    lines = [
        "# 来源许可",
        "",
        f"- 书名：{book['title']}",
        f"- 来源：{book['source']}",
        f"- 定位符：{book['ref']}",
        f"- 许可：{LICENSE_LINES.get(book['license'], book['license'])}",
        f"- 语言：{book.get('lang', '-')}",
        f"- 拉取日期：{time.strftime('%Y-%m-%d')}",
        "",
    ]
    note = book.get("note")
    if note:
        lines += [f"> {note}", ""]
    (out_dir / "来源许可.md").write_text("\n".join(lines), encoding="utf-8")


def pull_one(book: dict) -> int:
    if not book.get("enabled"):
        print(f"[跳过] {book['id']}（enabled=false"
              + ("，需代理" if book.get("requires_proxy") else "") + "）")
        return 0
    mod = SOURCES[book["source"]]
    out_dir = HERE / "library" / book["id"]
    out_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    print(f"[拉取] {book['id']} ← {book['source']}:{book['ref']}")
    raw = mod.fetch(book, HERE)
    entries = mod.parse(book, raw, out_dir)
    build_index(book, entries, out_dir)
    build_compiled(book, entries, out_dir)
    write_license(book, out_dir)
    chars = sum(e["chars"] for e in entries)
    print(f"    完成：{len(entries)} 条 / {chars:,} 字，"
          f"耗时 {time.time() - t0:.1f}s → {out_dir}")
    return 0


def cmd_pull(a: argparse.Namespace) -> int:
    m = manifest()
    if a.all:
        ids = [b["id"] for b in m["books"] if b.get("enabled")]
    else:
        ids = a.ids
    rc = 0
    for i in ids:
        try:
            rc |= pull_one(find_book(m, i))
        except Exception as e:  # noqa: BLE001
            print(f"[失败] {i}: {e}", file=sys.stderr)
            rc |= 1
    return rc


def cmd_verify(_a: argparse.Namespace) -> int:
    from verify import verify_all
    return verify_all(HERE)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="kanseki.pull",
                                description="古籍统一拉取（选书制）")
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("list", help="列书目").set_defaults(func=cmd_list)
    s = sub.add_parser("show", help="单书详情")
    s.add_argument("id")
    s.set_defaults(func=cmd_show)
    pl = sub.add_parser("pull", help="拉取（指定 id 或 --all）")
    pl.add_argument("ids", nargs="*")
    pl.add_argument("--all", action="store_true")
    pl.set_defaults(func=cmd_pull)
    sub.add_parser("verify", help="library 对账").set_defaults(func=cmd_verify)
    a = p.parse_args(argv)
    return a.func(a)


if __name__ == "__main__":
    raise SystemExit(main())
