#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2 扩展来源索引：百科/歌词/剧本/论文多源 + 来源登记。

只索引元数据，不下载歌词正文、剧本正文、PDF 或百科正文。
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import taxonomy  # noqa: E402

FORBIDDEN = taxonomy.FORBIDDEN_CONTENT_KEYS + (
    "lyrics", "script_text", "entry_text", "abstract", "summary",
    "description", "abstract_inverted_index",
)
ATOM = "{http://www.w3.org/2005/Atom}"


def manifest() -> dict:
    return json.loads((HERE / "manifest.json").read_text(encoding="utf-8"))


def http_get(url: str, cfg: dict, *, accept: str = "*/*") -> bytes:
    req = urllib.request.Request(url, headers={
        "User-Agent": cfg["user_agent"],
        "Accept": accept,
        "Accept-Encoding": "identity",
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        data = r.read()
    time.sleep(float(cfg.get("delay_seconds", 0.6)))
    return data


def http_json(url: str, cfg: dict) -> dict | list:
    return json.loads(http_get(url, cfg, accept="application/json").decode("utf-8"))


def record(record_id: str, title: str, ctype: str, channel: str,
           rights: str, access: str, granularity: str, source: str,
           mapping: dict, note: str, **extra) -> dict:
    r = {
        "id": record_id, "title": title, "content_type": ctype,
        "channel": channel, "rights": rights, "access": access,
        "granularity": granularity, "source": source, "license": rights,
        "lang": "und", "enabled": True, "local_body": False,
        "mapping": mapping, "note": note,
    }
    r.update(extra)
    return r


def fetch_lyrics(limit: int, cfg: dict) -> list[dict]:
    url = "https://lrclib.net/api/v2/search?q=China"
    rows = http_json(url, cfg)
    out = []
    for item in rows[:limit]:
        tid = item.get("id")
        if not tid:
            continue
        out.append(record(
            f"L-{tid}", item.get("trackName") or "(untitled)",
            "LYRICS", "JSON_API", "UNKNOWN", "UNVERIFIED", "ARTICLE",
            "v2:lrclib",
            {"source_ref": url, "track_id": str(tid),
             "detail_url": f"https://lrclib.net/api/get/{tid}"},
            "曲目题录索引；歌词正文未下载、未入库。",
            artist=item.get("artistName") or "",
            album=item.get("albumName") or "",
            duration=item.get("duration"),
            instrumental=bool(item.get("instrumental")),
        ))
    return out


def fetch_scripts(limit: int, cfg: dict) -> list[dict]:
    url = "https://imsdb.com/genre/Drama"
    page = http_get(url, cfg).decode("utf-8", "replace")
    pairs = re.findall(
        r'<a[^>]+href=["\']([^"\']*Movie%20Scripts/[^"\']+|[^"\']*Movie Scripts/[^"\']+)["\'][^>]*>([^<]+)</a>',
        page)
    seen, out = set(), []
    for href, title in pairs:
        full = urllib.parse.urljoin(url, html.unescape(href))
        if full in seen:
            continue
        seen.add(full)
        out.append(record(
            f"SC-{len(out) + 1:04d}", html.unescape(title).strip(),
            "SCRIPT", "HTML_SITE", "UNKNOWN", "UNVERIFIED", "ARTICLE",
            "v2:imsdb",
            {"source_ref": full, "catalog_url": url},
            "剧本题录索引；剧本全文未下载、未入库；版权状态另行判断。",
        ))
        if len(out) >= limit:
            break
    return out


def fetch_reference(limit: int, cfg: dict) -> list[dict]:
    out = []
    geng = "https://www.geng8.com/"
    page = http_get(geng, cfg).decode("utf-8", "replace")
    pairs = re.findall(r'<a[^>]+href=["\'](/word/[^"\']+)["\'][^>]*>([^<]+)</a>', page)
    seen = set()
    for href, title in pairs[:limit // 2]:
        full = urllib.parse.urljoin(geng, href)
        if full in seen:
            continue
        seen.add(full)
        out.append(record(
            f"GE-{len(out) + 1:04d}", html.unescape(title).strip(),
            "REFERENCE", "HTML_SITE", "SITE_TOS", "SITE_TOS_METADATA_ONLY",
            "ENTRY", "v2:geng8",
            {"source_ref": full, "catalog_url": geng},
            "网络流行语词条索引；释义正文未下载、未入库。",
        ))

    moe = "https://zh.moegirl.org.cn/Mainpage"
    page = http_get(moe, cfg).decode("utf-8", "replace")
    pairs = re.findall(r'<a[^>]+href=["\'](/[^"\']+)["\'][^>]*>([^<]+)</a>', page)
    seen = set()
    for href, title in pairs:
        title = html.unescape(title).strip()
        if ":" in href or href.startswith(("/api", "/index", "/w/")):
            continue
        if not (2 <= len(title) <= 40):
            continue
        full = urllib.parse.urljoin(moe, href)
        if full in seen:
            continue
        seen.add(full)
        out.append(record(
            f"MG-{len(out) + 1:04d}", title,
            "REFERENCE", "HTML_SITE", "CC_BY_NC", "PUBLIC_NON_COMMERCIAL",
            "ENTRY", "v2:moegirl",
            {"source_ref": full, "catalog_url": moe},
            "萌娘百科公开条目索引；api.php 实测未授权，正文未下载、未入库。",
        ))
        if sum(1 for r in out if r["source"] == "v2:moegirl") >= limit - len([r for r in out if r["source"] == "v2:geng8"]):
            break
    return out


def fetch_runoob(limit: int, cfg: dict) -> list[dict]:
    """菜鸟教程首页教程入口索引；只登记标题/链接，不抓正文。"""
    url = "https://www.runoob.com/"
    page = http_get(url, cfg).decode("utf-8", "replace")
    pairs = re.findall(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>([^<]{2,60})</a>', page)
    seen, out = set(), []
    for href, title in pairs:
        href = html.unescape(href).strip()
        title = html.unescape(title).strip()
        if not href or href.startswith(("javascript:", "#", "mailto:")):
            continue
        full = urllib.parse.urljoin(url, href)
        if full in seen or full.rstrip("/") == url.rstrip("/"):
            continue
        if not full.startswith(("https://www.runoob.com/", "https://www.jyshare.com/")):
            continue
        if len(title) < 2:
            continue
        seen.add(full)
        out.append(record(
            f"RB-{len(out) + 1:04d}", title,
            "TUTORIAL", "HTML_SITE", "SITE_TOS", "SITE_TOS_METADATA_ONLY",
            "ARTICLE", "v2:runoob",
            {"source_ref": full, "catalog_url": url},
            "菜鸟教程入口索引；教程正文未下载、未入库，使用前核对站点条款。",
        ))
        if len(out) >= limit:
            break
    return out


def fetch_arxiv(limit: int, cfg: dict) -> list[dict]:
    url = ("https://export.arxiv.org/api/query?search_query=all:China"
           f"&start=0&max_results={limit}")
    root = ET.fromstring(http_get(url, cfg, accept="application/atom+xml"))
    out = []
    for entry in root.findall(ATOM + "entry"):
        eid = entry.findtext(ATOM + "id") or ""
        title = " ".join((entry.findtext(ATOM + "title") or "").split())
        if not eid or not title:
            continue
        authors = [a.findtext(ATOM + "name") or ""
                   for a in entry.findall(ATOM + "author")]
        link = ""
        for l in entry.findall(ATOM + "link"):
            if l.get("rel") == "alternate":
                link = l.get("href") or ""
                break
        out.append(record(
            f"AX-{eid.rsplit('/', 1)[-1]}", title,
            "PAPER", "JSON_API", "OA", "PUBLIC_OA_LINK_ONLY", "ARTICLE",
            "v2:arxiv",
            {"source_ref": eid, "detail_url": link or eid},
            "arXiv 题录索引；摘要与全文未入库。",
            year=(entry.findtext(ATOM + "published") or "")[:4],
            authors=[a for a in authors if a][:10],
        ))
    return out


def fetch_crossref(limit: int, cfg: dict) -> list[dict]:
    url = ("https://api.crossref.org/works?query=China"
           f"&rows={limit}&mailto=siwpan@users.noreply.gitee.com")
    data = http_json(url, cfg)
    out = []
    for item in data.get("message", {}).get("items", []):
        doi = item.get("DOI") or ""
        title = (item.get("title") or ["(untitled)"])[0]
        if not doi:
            continue
        issued = ((item.get("issued") or {}).get("date-parts") or [[]])[0]
        out.append(record(
            f"CR-{doi}", title,
            "PAPER", "JSON_API", "UNKNOWN", "UNVERIFIED", "ARTICLE",
            "v2:crossref",
            {"source_ref": item.get("URL") or f"https://doi.org/{doi}",
             "doi": doi},
            "Crossref DOI 题录索引；摘要与全文未入库。",
            year=str(issued[0]) if issued else "",
            publisher=item.get("publisher") or "",
            work_type=item.get("type") or "",
        ))
    return out


def build(limit: int | None = None, cfg: dict | None = None) -> dict:
    cfg = cfg or manifest()
    limits = cfg["limits"]
    get = lambda key: limit or int(limits[key])
    groups = {
        "lyrics": fetch_lyrics(get("lyrics"), cfg),
        "scripts": fetch_scripts(get("scripts"), cfg),
        "reference": fetch_reference(get("reference"), cfg),
        "tutorial": fetch_runoob(get("tutorial"), cfg),
        "arxiv": fetch_arxiv(get("arxiv"), cfg),
        "crossref": fetch_crossref(get("crossref"), cfg),
        "registry": taxonomy.classify_registry(),
    }
    records = [r for rows in groups.values() for r in rows]
    ids = [r["id"] for r in records]
    if len(ids) != len(set(ids)):
        raise ValueError("v2 索引 id 重复")
    for r in records:
        taxonomy.validate_record(r)
        leaked = [k for k in FORBIDDEN if k in r]
        if leaked:
            raise ValueError(f"{r['id']}: 禁止键 {leaked}")
    return {
        "schema_version": "2.0",
        "built_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "policy": cfg["policy"],
        "source_registry_status": dict(
            Counter(s[6] for s in taxonomy.SOURCE_REGISTRY)),
        "groups": {k: len(v) for k, v in groups.items()},
        "count": len(records),
        "records": records,
    }


def verify_index(path: Path) -> tuple[int, list[str]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    records = data.get("records", [])
    errors = []
    ids = [r.get("id") for r in records]
    if len(ids) != len(set(ids)):
        errors.append("v2 题录 id 重复")
    if data.get("count") != len(records):
        errors.append("count 与记录数不符")
    for r in records:
        try:
            taxonomy.validate_record(r)
        except ValueError as e:
            errors.append(str(e))
        leaked = [k for k in FORBIDDEN if k in r]
        if leaked:
            errors.append(f"{r.get('id')}: 禁止键 {leaked}")
        if not r.get("mapping", {}).get("source_ref"):
            errors.append(f"{r.get('id')}: 缺 source_ref")
    return len(errors), errors


def cmd_fetch(a: argparse.Namespace) -> int:
    out = Path(a.out).resolve() if a.out else HERE / "index.json"
    payload = build(a.limit)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"v2 索引: {payload['count']} 条 → {out.name}")
    print("  groups:", payload["groups"])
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
    print(f"verify ok: {data['count']} 条 v2 题录 / 0 正文键")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="v2.pull", description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    f = sub.add_parser("fetch", help="拉取 v2 扩展来源索引")
    f.add_argument("--limit", type=int, help="每组条数上限（覆盖 manifest）")
    f.add_argument("--out", help="输出 index.json 路径")
    f.set_defaults(func=cmd_fetch)
    v = sub.add_parser("verify", help="校验 v2 索引")
    v.add_argument("--index", help="索引路径")
    v.set_defaults(func=cmd_verify)
    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
