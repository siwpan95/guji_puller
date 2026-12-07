#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""论文 OA 题录索引（OpenAlex Works API）。

只写题录 + OA 链接，不下载全文、不写摘要倒置索引、不做仓外存档。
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

USER_AGENT = "guji_puller-papers/0.1 (OA metadata index only)"
FORBIDDEN_KEYS = taxonomy.FORBIDDEN_CONTENT_KEYS + ("abstract_inverted_index",)


def manifest() -> dict:
    return json.loads((HERE / "manifest.json").read_text(encoding="utf-8"))


def http_get_json(url: str, *, retries: int = 3) -> dict:
    req = urllib.request.Request(url, headers={
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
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
    """拉取一页 OA 题录；只保留 API 返回，不解析成正文。"""
    per_page = max(1, min(limit, int(cfg.get("per_page", 25))))
    params = {
        "search": query,
        "filter": cfg.get("filter", "open_access.is_oa:true"),
        "per-page": str(per_page),
        "mailto": cfg.get("mailto", "siwpan@users.noreply.gitee.com"),
    }
    url = cfg["api"] + "?" + urllib.parse.urlencode(params)
    return http_get_json(url)


def to_record(work: dict) -> dict | None:
    """OpenAlex work → 统一四维题录记录（不含正文）。"""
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

    work_id = work.get("id") or ""
    short_id = work_id.rsplit("/", 1)[-1] or "unknown"
    authors = [
        (a.get("author") or {}).get("display_name", "")
        for a in (work.get("authorships") or [])
    ]
    authors = [a for a in authors if a][:10]
    journal = ((primary.get("source") or {}).get("display_name") or "")
    license_name = best.get("license") or "UNKNOWN"

    return {
        "id": f"P-{short_id}",
        "title": work.get("display_name") or "(untitled)",
        "content_type": "PAPER",
        "channel": "JSON_API",
        "rights": "OA",
        "access": "PUBLIC_OA_LINK_ONLY",
        "granularity": "ARTICLE",
        "source": "openalex:works",
        "license": license_name,
        "lang": work.get("language") or "und",
        "enabled": True,
        "local_body": False,
        "year": work.get("publication_year"),
        "work_type": work.get("type"),
        "journal": journal,
        "authors": authors,
        "cited_by_count": work.get("cited_by_count", 0),
        "mapping": {
            "source_ref": work_id,
            "oa_url": oa_url,
            "doi": doi,
            "landing_page_url": best.get("landing_page_url") or "",
            "pdf_url": best.get("pdf_url") or "",
        },
        "note": "题录索引；全文未下载、未入库。",
    }


def parse(payload: dict, cfg: dict) -> list[dict]:
    out = []
    for work in payload.get("results", []):
        record = to_record(work)
        if record:
            out.append(record)
    if not out:
        raise RuntimeError("OpenAlex 响应中无可用 OA 题录（检查 filter / query）")
    return out


def write_index(records: list[dict], cfg: dict, query: str, out: Path) -> dict:
    payload = {
        "schema_version": "1.0",
        "built_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "source": cfg.get("source", "openalex"),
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


def verify_index(path: Path) -> tuple[int, list[str]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    records = data.get("records", [])
    errors: list[str] = []
    ids = [r.get("id") for r in records]
    if len(ids) != len(set(ids)):
        errors.append("题录 id 重复")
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
    if not records:
        errors.append("题录为空")
    return len(errors), errors


def cmd_fetch(a: argparse.Namespace) -> int:
    cfg = manifest()
    query = a.query or cfg["query"]
    payload = fetch(query, a.limit, cfg)
    records = parse(payload, cfg)
    out = Path(a.out).resolve() if a.out else HERE / "index.json"
    write_index(records, cfg, query, out)
    print(f"OA 题录: {len(records)} 条 → {out.name}（ query={query!r}；全文未下载）")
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
    print(f"verify ok: {data['count']} 条 OA 题录 / 0 正文键")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="papers.pull", description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    f = sub.add_parser("fetch", help="拉取 OA 题录索引")
    f.add_argument("--query", help="检索词；默认取 manifest.query")
    f.add_argument("--limit", type=int, default=20, help="题录条数上限（默认 20）")
    f.add_argument("--out", help="输出 index.json 路径")
    f.set_defaults(func=cmd_fetch)
    v = sub.add_parser("verify", help="校验题录索引")
    v.add_argument("--index", help="题录索引路径")
    v.set_defaults(func=cmd_verify)
    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
