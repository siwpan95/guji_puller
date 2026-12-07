#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""期刊/杂志刊级题录索引（OpenAlex Sources API）。

只索引刊级元数据；不抓文章正文、PDF、影像。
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

USER_AGENT = "guji_puller-magazines/0.1 (source metadata only)"
FORBIDDEN_KEYS = taxonomy.FORBIDDEN_CONTENT_KEYS + ("article_text", "journal_text")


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
    raise RuntimeError(f"OpenAlex Sources 请求失败: {url}") from last


def fetch(query: str, limit: int, cfg: dict) -> dict:
    params = {
        "search": query,
        "filter": cfg.get("filter", "type:journal"),
        "per-page": str(max(1, min(limit, int(cfg.get("per_page", 25))))),
        "mailto": cfg.get("mailto", "siwpan@users.noreply.gitee.com"),
    }
    return http_get_json(cfg["api"] + "?" + urllib.parse.urlencode(params))


def to_record(source: dict) -> dict:
    sid = source.get("id") or ""
    short = sid.rsplit("/", 1)[-1] or "unknown"
    ids = source.get("ids") or {}
    homepage = source.get("homepage_url") or ""
    return {
        "id": f"M-{short}",
        "title": source.get("display_name") or "(untitled)",
        "content_type": "MAGAZINE",
        "channel": "JSON_API",
        "rights": "UNKNOWN",
        "access": "PUBLIC_METADATA",
        "granularity": "BOOK",
        "source": "openalex:sources",
        "license": "UNKNOWN",
        "lang": "und",
        "enabled": True,
        "local_body": False,
        "issn_l": source.get("issn_l") or "",
        "issn": source.get("issn") or [],
        "publisher": source.get("host_organization_name") or "",
        "country_code": source.get("country_code") or "",
        "source_type": source.get("type") or "",
        "works_count": source.get("works_count", 0),
        "cited_by_count": source.get("cited_by_count", 0),
        "is_oa": bool(source.get("is_oa")),
        "mapping": {
            "source_ref": sid,
            "source_url": sid,
            "homepage_url": homepage,
            "openalex_id": ids.get("openalex") or sid,
        },
        "note": "刊级题录索引；文章正文、PDF、影像未下载入库；文章权利另行判断。",
    }


def parse(payload: dict) -> list[dict]:
    records = [to_record(s) for s in payload.get("results", [])]
    if not records:
        raise RuntimeError("OpenAlex Sources 响应无可用刊级题录")
    return records


def write_index(records: list[dict], cfg: dict, query: str, out: Path) -> dict:
    payload = {
        "schema_version": "1.0",
        "built_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "source": cfg.get("source", "openalex-sources"),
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
        errors.append("期刊题录 id 重复")
    expected = int(cfg.get("expected_count", 20))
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
        if not r.get("mapping", {}).get("source_ref"):
            errors.append(f"{r.get('id')}: 缺 source_ref")
        if r.get("local_body") is not False:
            errors.append(f"{r.get('id')}: local_body 必须为 false")
    return len(errors), errors


def cmd_fetch(a: argparse.Namespace) -> int:
    cfg = manifest()
    query = a.query or cfg["query"]
    records = parse(fetch(query, a.limit, cfg))
    out = Path(a.out).resolve() if a.out else HERE / "index.json"
    write_index(records, cfg, query, out)
    print(f"期刊题录: {len(records)} 条 → {out.name}（刊级元数据；正文未下载）")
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
    print(f"verify ok: {data['count']} 条期刊题录 / 0 正文键")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="magazines.pull", description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    f = sub.add_parser("fetch", help="拉取刊级题录索引")
    f.add_argument("--query", help="检索词；默认取 manifest.query")
    f.add_argument("--limit", type=int, default=20)
    f.add_argument("--out", help="输出 index.json 路径")
    f.set_defaults(func=cmd_fetch)
    v = sub.add_parser("verify", help="校验题录索引")
    v.add_argument("--index", help="题录索引路径")
    v.set_defaults(func=cmd_verify)
    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
