#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 guji_puller 索引清单（只含元数据与一一映射，绝不入库正文）。

用法：
    python index.py build
    python index.py build --papers papers/index.json --json 索引清单.json --md 索引清单.md
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path

import taxonomy

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

POLICY = (
    "只索引、不入库正文；不做仓外专门存档；测试样本可保留。"
    "每条记录均带 mapping，指向 manifest / 规则文件 / 源 URL，便于一一查找。"
)


def _load_records(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    return data.get("records", [])


def _summary(records: list[dict]) -> dict:
    def counts(key: str) -> dict[str, int]:
        return dict(sorted(Counter(r.get(key, "") for r in records).items()))
    return {
        "total": len(records),
        "enabled": sum(1 for r in records if r.get("enabled")),
        "by_content_type": counts("content_type"),
        "by_channel": counts("channel"),
        "by_rights": counts("rights"),
        "by_granularity": counts("granularity"),
    }


def build(root: Path = ROOT, papers_path: Path | None = None,
          essays_path: Path | None = None,
          magazines_path: Path | None = None,
          reports_path: Path | None = None,
          v2_path: Path | None = None) -> dict:
    """汇总胡适日记、kanseki、noveldown、论文/作文/期刊/报告及 v2 扩展来源。"""
    manifest = json.loads((root / "kanseki" / "manifest.json").read_text(encoding="utf-8"))
    records = taxonomy.classify_hushi()
    records += [taxonomy.classify_book(b) for b in manifest["books"]]
    records += taxonomy.classify_noveldown_rules(
        root / "noveldown" / "noveldown" / "rules")

    papers = papers_path or (root / "papers" / "index.json")
    records += _load_records(papers)

    essays = essays_path or (root / "essays" / "index.json")
    records += _load_records(essays)

    magazines = magazines_path or (root / "magazines" / "index.json")
    records += _load_records(magazines)

    reports = reports_path or (root / "reports" / "index.json")
    records += _load_records(reports)

    v2 = v2_path or (root / "v2" / "index.json")
    records += _load_records(v2)

    ids = [r["id"] for r in records]
    dupes = {i for i in ids if ids.count(i) > 1}
    if dupes:
        raise ValueError(f"索引 id 重复: {sorted(dupes)[:5]}")
    for record in records:
        taxonomy.validate_record(record)

    return {
        "schema_version": "1.0",
        "built_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "policy": POLICY,
        "dimensions": {
            "content_type": list(taxonomy.CONTENT_TYPES),
            "channel": list(taxonomy.CHANNELS),
            "rights": list(taxonomy.RIGHTS),
            "granularity": list(taxonomy.GRANULARITIES),
        },
        "summary": _summary(records),
        "records": records,
    }


def _mapping_text(mapping: dict) -> str:
    parts = []
    for key in ("manifest", "manifest_id", "rule_file", "local_dir",
                "reader_id", "source_ref", "demo_url"):
        if mapping.get(key):
            parts.append(f"{key}={mapping[key]}")
    return "；".join(parts)


def to_markdown(payload: dict) -> str:
    s = payload["summary"]
    lines = [
        "# guji_puller 索引清单",
        "",
        f"> 生成时间：{payload['built_at']}。{payload['policy']}",
        "",
        f"共 **{s['total']}** 条（启用 {s['enabled']}）：",
        "",
        "| 维度 | 分布 |",
        "|---|---|",
    ]
    for key, label in (
        ("by_content_type", "内容体裁"),
        ("by_channel", "来源通道"),
        ("by_rights", "权利"),
        ("by_granularity", "粒度"),
    ):
        dist = " / ".join(f"{k} {v}" for k, v in s[key].items())
        lines.append(f"| {label} | {dist} |")
    lines += [
        "",
        "## 记录明细",
        "",
        "| id | 体裁 | 标题 | 来源 | 权利 | 粒度 | 一一对应 |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in payload["records"]:
        title = r["title"].replace("|", "\\|")
        mapping = _mapping_text(r.get("mapping", {})).replace("|", "\\|")
        flag = "" if r.get("enabled", True) else "（停用）"
        lines.append(
            f"| {r['id']} | {r['content_type']} | {title}{flag} | "
            f"{r['source']} | {r['rights']} | {r['granularity']} | {mapping} |")
    lines += ["", "本清单只含索引元数据，不含任何正文、全文或章节文本。", ""]
    return "\n".join(lines)


def cmd_build(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve() if args.root else ROOT
    papers = Path(args.papers).resolve() if args.papers else None
    essays = Path(args.essays).resolve() if args.essays else None
    magazines = Path(args.magazines).resolve() if args.magazines else None
    reports = Path(args.reports).resolve() if args.reports else None
    v2 = Path(args.v2).resolve() if args.v2 else None
    payload = build(root, papers, essays, magazines, reports, v2)
    json_path = Path(args.json).resolve() if args.json else root / "索引清单.json"
    md_path = Path(args.md).resolve() if args.md else root / "索引清单.md"
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    md_path.write_text(to_markdown(payload), encoding="utf-8")
    s = payload["summary"]
    print(f"索引: {s['total']} 条 / 启用 {s['enabled']} → {json_path.name}, {md_path.name}")
    for key in ("by_content_type", "by_channel", "by_rights"):
        print(f"  {key}: {s[key]}")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="guji_puller.index", description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    b = sub.add_parser("build", help="生成索引清单")
    b.add_argument("--root", help="仓库根目录（默认脚本所在目录）")
    b.add_argument("--papers", help="论文题录索引路径")
    b.add_argument("--essays", help="作文题录索引路径")
    b.add_argument("--magazines", help="期刊题录索引路径")
    b.add_argument("--reports", help="报告题录索引路径")
    b.add_argument("--v2", help="v2 扩展来源索引路径")
    b.add_argument("--json", help="JSON 输出路径")
    b.add_argument("--md", help="Markdown 输出路径")
    b.set_defaults(func=cmd_build)
    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
