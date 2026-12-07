#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""专利题录：key-gated ODP API + 用户导出 CSV 导入。无正文。"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import taxonomy  # noqa: E402

FORBIDDEN = taxonomy.FORBIDDEN_CONTENT_KEYS + (
    "claims", "description", "patent_text", "abstract")
USER_AGENT = "guji_puller-patents/0.1 (metadata only)"


def manifest() -> dict:
    return json.loads((HERE / "manifest.json").read_text(encoding="utf-8"))


def to_record(pid: str, title: str, assignee: str = "", date: str = "",
              url: str = "") -> dict:
    return {
        "id": f"PT-{pid}", "title": title,
        "content_type": "PATENT", "channel": "MANUAL_EXPORT",
        "rights": "KEY_REQUIRED", "access": "KEY_REQUIRED_NO_FETCH",
        "granularity": "ARTICLE", "source": "uspto-odp:export",
        "license": "KEY_REQUIRED", "lang": "und",
        "enabled": True, "local_body": False,
        "assignee": assignee, "date": date,
        "mapping": {"source_ref": url or f"https://patents.google.com/patent/{pid}",
                    "patent_id": pid},
        "note": "专利题录索引；权利要求与说明书全文未入库。",
    }


def from_csv(path: Path, out: Path) -> int:
    records = []
    with path.open(encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            pid = (row.get("id") or row.get("patent_id") or "").strip()
            title = (row.get("title") or "").strip()
            if not pid or not title:
                continue
            records.append(to_record(
                pid, title, (row.get("assignee") or "").strip(),
                (row.get("date") or "").strip(), (row.get("url") or "").strip()))
    if not records:
        raise RuntimeError("CSV 未解析出专利题录")
    payload = {
        "schema_version": "1.0",
        "built_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "source": "uspto-odp:export", "count": len(records),
        "records": records,
    }
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"专利题录: {len(records)} 条 → {out.name}（只有题录，无全文）")
    return 0


def verify_index(path: Path) -> tuple[int, list[str]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    records = data.get("records", [])
    errors = []
    ids = [r.get("id") for r in records]
    if len(ids) != len(set(ids)):
        errors.append("专利题录 id 重复")
    for r in records:
        try:
            taxonomy.validate_record(r)
        except ValueError as e:
            errors.append(str(e))
        for k in FORBIDDEN:
            if k in r:
                errors.append(f"{r.get('id')}: 禁止键 {k}")
        if not r.get("mapping", {}).get("patent_id"):
            errors.append(f"{r.get('id')}: 缺 patent_id")
    return len(errors), errors


def cmd_from_csv(a: argparse.Namespace) -> int:
    return from_csv(Path(a.csv).resolve(),
                    Path(a.out).resolve() if a.out else HERE / "index.json")


def cmd_fetch(a: argparse.Namespace) -> int:
    cfg = manifest()
    key = os.environ.get(cfg["key_env"])
    if not key:
        print(f"[跳过] 未配置 {cfg['key_env']}；专利线只登记。"
              f"请用 from-csv 导入用户导出题录。", file=sys.stderr)
        return 2
    # 有 key 时仅构造检索请求，不拉全文；返回结构由使用者核对后导入。
    params = urllib.parse.urlencode({"q": a.query, "rows": a.limit})
    url = cfg["api"] + "?" + params
    req = urllib.request.Request(url, headers={
        "User-Agent": USER_AGENT, "Authorization": "Bearer " + key,
        "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    print(f"ODP 响应已取得（{len(data.get('results', []))} 条）；"
          f"请核对字段后转 CSV，再由 from-csv 生成索引。")
    return 0


def cmd_verify(a: argparse.Namespace) -> int:
    path = Path(a.index).resolve() if a.index else HERE / "index.json"
    if not path.is_file():
        print("patents: 无 index.json（key-gated / 未导入），跳过。")
        return 0
    n, errors = verify_index(path)
    if errors:
        print(f"verify FAIL: {n} 项")
        for e in errors[:20]:
            print("  ✗", e)
        return 1
    data = json.loads(path.read_text(encoding="utf-8"))
    print(f"verify ok: {data['count']} 条专利题录 / 0 正文键")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="patents.pull", description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    f = sub.add_parser("fetch", help="用 ODP key 检索（只取响应，不落全文）")
    f.add_argument("--query", default="software")
    f.add_argument("--limit", type=int, default=20)
    f.set_defaults(func=cmd_fetch)
    c = sub.add_parser("from-csv", help="从用户导出 CSV 生成题录索引")
    c.add_argument("csv")
    c.add_argument("--out")
    c.set_defaults(func=cmd_from_csv)
    v = sub.add_parser("verify", help="校验专利题录索引")
    v.add_argument("--index")
    v.set_defaults(func=cmd_verify)
    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
