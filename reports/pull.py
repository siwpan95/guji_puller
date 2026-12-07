#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""报告 / 白皮书题录索引（OpenAlex Works type:report）。

只写题录 + OA 链接，不下载全文、不写摘要倒置索引。
"""
from __future__ import annotations

import argparse
import json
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

USER_AGENT = "guji_puller-reports/0.1 (OA metadata index only)"
FORBIDDEN_KEYS = taxonomy.FORBIDDEN_CONTENT_KEYS + (
    "abstract_inverted_index", "report_text")


def manifest() -> dict:
    return json.loads((HERE / "manifest.json").read_text(encoding="utf-8"))


def http_get_json(url: str, *, retries: int = 3) -> dict:
    req = urllib.request.Request(url, headers={
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
        "Accept-Encoding": "identity",
    })
    last = None
    for i in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except Exception as e:  # noqa: BLE001
            last = e
            if i + 1 < retries:
                time.sleep(2 ** i)
    raise RuntimeError(f"OpenAlex 请求失败: {url}") from last


def fetch(query: str, limit: int, cfg: dict) -> dict:
    params = {
        "search": query,
        "filter": cfg.get("filter", "type:report,open_access.is_oa:true"),
        "per-page": str(max(1, min(limit, int(cfg.get("per_page", 50))))),
        "mailto": cfg.get("mailto", "siwpan@users.noreply.gitee.com"),
    }
    return http_get_json(cfg["api"] + "?" + urllib.parse.urlencode(params))


def to_record(work: dict) -> dict | None:
    oa = work.get("open_access") or {}
    if not oa.get("is_oa"):
        return None
    best = work.get("best_oa_location") or {}
    primary = work.get("primary_location") or {}
    doi = work.get("doi") or ""
    oa_url = (oa.get("oa_url") or best.get("landing_page_url")
              or best.get("pdf_url") or primary.get("landing_page_url") or doi)
    if not oa_url:
        return None
    short = (work.get("id") or "").rsplit("/", 1)[-1] or "unknown"
    authors = [
        (a.get("author") or {}).get("display_name", "")
        for a in (work.get("authorships") or [])
    ]
    authors = [a for a in authors if a][:10]
    institution = ((primary.get("source") or {}).get("display_name") or "")
    return {
        "id": f"R-{short}",
        "title": work.get("display_name") or "(untitled)",
        "content_type": "REPORT",
        "channel": "JSON_API",
        "rights": "OA",
        "access": "PUBLIC_OA_LINK_ONLY",
        "granularity": "ARTICLE",
        "source": "openalex:works-report",
        "license": best.get("license") or "UNKNOWN",
        "lang": work.get("language") or "und",
        "enabled": True,
        "local_body": False,
        "year": work.get("publication_year"),
        "work_type": work.get("type"),
        "institution": institution,
        "authors": authors,
        "cited_by_count": work.get("cited_by_count", 0),
        "mapping": {
            "source_ref": work.get("id") or "",
            "oa_url": oa_url,
            "doi": doi,
            "landing_page_url": best.get("landing_page_url") or "",
            "pdf_url": best.get("pdf_url") or "",
        },
        "note": "报告题录索引；全文/PDF 未下载、未入库。",
    }


def parse(payload: dict) -> list[dict]:
    records = []
    for work in payload.get("results", []):
        r = to_record(work)
        if r:
            records.append(r)
    if not records:
        raise RuntimeError("OpenAlex 响应无可用 OA 报告题录")
    return records


def write_index(records: list[dict], cfg: dict, query: str, out: Path) -> dict:
    payload = {
        "schema_version": "1.0",
        "built_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "source": cfg.get("source", "openalex-reports"),
        "api": cfg.get("api", ""),
        "query": query,
        "filter": cfg.get("filter", ""),
        "policy": cfg.get("policy", ""),
        "count": len(records),
        "records": records,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    return payload


def verify_index(path: Path, cfg: dict | None = None) -> tuple[int, list[str]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    records = data.get("records", [])
    cfg = cfg or manifest()
    errors: list[str] = []
    ids = [r.get("id") for r in records]
    if len(ids) != len(set(ids)):
        errors.append("报告题录 id 重复")
    expected = int(cfg.get("expected_count", 50))
    if data.get("count") != len(records) or len(records) != expected:
        errors.append(f"题录数 {len(records)} / count {data.get('count')} != 预期 {expected}")
    for r in records:
        try:
            taxonomy.validate_record(r)
        except ValueError as e:
            errors.append(str(e))
        leaked = [k for k in FORBIDDEN_KEYS if k in r]
        if leaked:
            errors.append(f"{r.get('id')}: 禁止键 {leaked}")
        if not r.get("mapping", {}).get("oa_url"):
            errors.append(f"{r.get('id')}: 缺 oa_url")
        if r.get("local_body") is not False:
            errors.append(f"{r.get('id')}: local_body 必须为 false")
    return len(errors), errors


def cmd_fetch(a: argparse.Namespace) -> int:
    cfg = manifest()
    query = a.query or cfg["query"]
    records = parse(fetch(query, a.limit, cfg))
    out = Path(a.out).resolve() if a.out else HERE / "index.json"
    write_index(records, cfg, query, out)
    print(f"报告题录: {len(records)} 条 → {out.name}（全文未下载）")
    return 0


def cmd_verify(a: argparse.Namespace) -> int:
    path = Path(a.index).resolve() if a.index else HERE / "index.json"
    n, errors = verify_index(path)
    if errors:
        print(f"verify FAIL: {n} 项")
        for e in errors[:20]:
            print("  ✗", e)
        return 1
    data = json.loads(path.read_text(encoding="utf-8"))
    print(f"verify ok: {data['count']} 条报告题录 / 0 正文键")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="reports.pull", description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    f = sub.add_parser("fetch", help="拉取 OA 报告题录索引")
    f.add_argument("--query", help="检索词；默认取 manifest.query")
    f.add_argument("--limit", type=int, default=50)
    f.add_argument("--out", help="输出 index.json 路径")
    f.set_defaults(func=cmd_fetch)
    v = sub.add_parser("verify", help="校验题录索引")
    v.add_argument("--index", help="题录索引路径")
    v.set_defaults(func=cmd_verify)
    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
