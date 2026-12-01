#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""kanseki/verify.py —— library 对账校验。

逐书校验：
  1. index.json 存在且可解析，entries 计数 == markdown 文件数
  2. 每个 entry 的 path 存在、utf-8 可解码、非空
  3. 全集.md / 全集.txt 存在
  4. 来源许可.md 存在且含「来源」「许可」两行
  5. markdown/ 无 index.json 未登记的孤儿文件
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path


def _fail(errors: list[str], msg: str) -> None:
    errors.append(msg)


RE_VOL_NUM = re.compile(r"(?:第|卷)([一二三四五六七八九十百零\d]+)")


def _cn_num(s: str) -> int | None:
    """中文/阿拉伯数字 → 整数（卷号连续性检测用）。"""
    if s.isdigit():
        return int(s)
    digits = {"零": 0, "一": 1, "二": 2, "三": 3, "四": 4, "五": 5,
              "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}
    if len(s) == 1:
        return digits.get(s)
    if s.startswith("十"):
        rest = s[1:]
        return 10 + (digits.get(rest, 0) if rest else 0)
    if "十" in s:
        a, _, b = s.partition("十")
        return digits.get(a, 1) * 10 + (digits.get(b, 0) if b else 0)
    if "百" in s:
        a, _, rest = s.partition("百")
        v = digits.get(a, 1) * 100
        if rest:
            if "十" in rest:
                x, _, y = rest.partition("十")
                v += digits.get(x, 1) * 10 + (digits.get(y, 0) if y else 0)
            else:
                v += digits.get(rest, 0)
        return v
    return None


def check_volume_gaps(entries: list[dict]) -> list[str]:
    """卷号跳号检测：title 中「第N / 卷N」序号不连续 → 告警
    （源数据可能缺标题行，如 daizhige《孟子》卷三/卷十）。"""
    nums = []
    for e in entries:
        m = RE_VOL_NUM.search(e["title"][:14])
        if m:
            n = _cn_num(m.group(1))
            if n:
                nums.append(n)
    warns = []
    if len(nums) >= 3 and nums == sorted(nums):
        for a, b in zip(nums, nums[1:]):
            if b - a > 1:
                warns.append(f"卷号跳号: {a} → {b}（源数据可能缺标题行）")
    return warns


def verify_book(book_dir: Path) -> tuple[list[str], list[str]]:
    """返回 (errors, warnings)。errors 计入退出码；warnings 仅提示。"""
    errs: list[str] = []
    warns: list[str] = []
    bid = book_dir.name
    idx_f = book_dir / "index.json"
    if not idx_f.is_file():
        return [f"{bid}: 缺 index.json"], []
    try:
        idx = json.loads(idx_f.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        return [f"{bid}: index.json 解析失败 {e}"], []

    entries = idx.get("entries", [])
    md_dir = book_dir / "markdown"
    files = sorted(p.name for p in md_dir.glob("*.md")) if md_dir.is_dir() else []
    registered = [e["path"].split("/", 1)[1] for e in entries]
    if len(files) != len(entries):
        _fail(errs, f"{bid}: markdown 文件数 {len(files)} != entries {len(entries)}")
    for name, e in zip(registered, entries):
        f = book_dir / e["path"]
        if not f.is_file():
            _fail(errs, f"{bid}: 缺 {e['path']}")
            continue
        try:
            t = f.read_text(encoding="utf-8")
        except Exception as ex:  # noqa: BLE001
            _fail(errs, f"{bid}: {e['path']} 非 utf-8 可解码: {ex}")
            continue
        if not t.strip():
            _fail(errs, f"{bid}: {e['path']} 正文为空")
    orphans = set(files) - set(registered)
    if orphans:
        _fail(errs, f"{bid}: 孤儿文件 {sorted(orphans)[:3]}{'…' if len(orphans) > 3 else ''}")

    for req in ("全集.md", "全集.txt", "来源许可.md"):
        if not (book_dir / req).is_file():
            _fail(errs, f"{bid}: 缺 {req}")
    lic = book_dir / "来源许可.md"
    if lic.is_file():
        t = lic.read_text(encoding="utf-8")
        for kw in ("来源：", "许可："):
            if kw not in t:
                _fail(errs, f"{bid}: 来源许可.md 缺「{kw}」行")
    for w in check_volume_gaps(entries):
        warns.append(f"卷号跳号（源数据可能缺标题行）: {w}")
    return errs, warns


def verify_all(kanseki_dir: Path) -> int:
    lib = kanseki_dir / "library"
    books = sorted(p for p in lib.iterdir() if p.is_dir()) if lib.is_dir() else []
    all_errs: list[str] = []
    all_warns: list[str] = []
    ok = 0
    for b in books:
        errs, warns = verify_book(b)
        all_errs.extend(errs)
        all_warns.extend(f"{b.name}: {w}" for w in warns)
        if not errs:
            idx = json.loads((b / "index.json").read_text(encoding="utf-8"))
            chars = sum(e["chars"] for e in idx["entries"])
            ok += 1
            print(f"  ✓ {b.name}: {len(idx['entries'])} 条 / {chars:,} 字")
    print(f"verify: {ok} 书通过 / {len(all_errs)} 项失败 / {len(all_warns)} 项告警")
    for e in all_errs:
        print("  ✗", e)
    for w in all_warns:
        print("  ⚠", w)
    return 0 if not all_errs and ok else 1


if __name__ == "__main__":
    raise SystemExit(verify_all(Path(__file__).resolve().parent))
