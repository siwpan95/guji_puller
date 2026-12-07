# -*- coding: utf-8 -*-
"""guji_puller 统一四维分类口径（2026-12-07 全哥确认）。

维度：content_type（体裁） × channel（来源通道） × rights/access（权利准入） × granularity（粒度）。

本模块只做分类与索引元数据，不读正文、不写正文、不下载正文。
"""
from __future__ import annotations

import json
from pathlib import Path

CONTENT_TYPES = (
    "DIARY", "CLASSIC", "POETRY", "PROSE", "FICTION", "PAPER", "ESSAY",
    "MAGAZINE", "NEWS", "REFERENCE", "REPORT", "STANDARD", "PATENT",
    "QA", "SCRIPT", "LYRICS", "IMAGE_OCR",
)
CHANNELS = (
    "GIT_API", "GIT_CLONE", "MEDIAWIKI_API", "SITEMAP_HTML", "JSON_API",
    "RULE_SITE", "PDF_OCR", "MANUAL_EXPORT", "HTML_ARCHIVE",
)
RIGHTS = (
    "PD_CLAIM", "MIT", "CC_BY", "CC_BY_SA", "CC_BY_NC", "OA",
    "REGISTERED", "INSTITUTION", "COMMERCIAL", "UNKNOWN",
)
GRANULARITIES = (
    "BOOK", "VOLUME", "ISSUE", "CHAPTER", "ARTICLE", "ENTRY", "PAGE", "IMAGE",
)

LICENSE_TO_RIGHTS = {
    "public-domain-claim": "PD_CLAIM",
    "MIT": "MIT",
    "CC-BY-SA-4.0": "CC_BY_SA",
    "CC-BY-SA-3.0": "CC_BY_SA",
    "CC-BY-4.0": "CC_BY",
    "CC-BY-NC-4.0": "CC_BY_NC",
}

ACCESS_BY_RIGHTS = {
    "PD_CLAIM": "PUBLIC_LOCAL_ARCHIVE",
    "MIT": "PUBLIC_REDISTRIBUTABLE",
    "CC_BY": "PUBLIC_ATTRIBUTION",
    "CC_BY_SA": "PUBLIC_ATTRIBUTION_SHARE_ALIKE",
    "CC_BY_NC": "PUBLIC_NON_COMMERCIAL",
    "OA": "PUBLIC_OA_LINK_ONLY",
    "REGISTERED": "REGISTERED",
    "INSTITUTION": "INSTITUTION",
    "COMMERCIAL": "COMMERCIAL_NO_FETCH",
    "UNKNOWN": "UNVERIFIED",
}

SOURCE_PROFILE = {
    "daizhige": ("CLASSIC", "GIT_API", "CHAPTER"),
    "kanripo": ("CLASSIC", "GIT_CLONE", "ENTRY"),
    "wikisource": ("CLASSIC", "MEDIAWIKI_API", "VOLUME"),
    "chinese-poetry": ("POETRY", "GIT_API", "ENTRY"),
    "wenshuoge": ("CLASSIC", "SITEMAP_HTML", "CHAPTER"),
    "noveldown": ("FICTION", "RULE_SITE", "CHAPTER"),
}

BOOK_OVERRIDES = {
    "lunyu-cp": "PROSE",
    "youmengying-cp": "PROSE",
    "gwgz-cp": "PROSE",
    "twxs-zd": "CLASSIC",
    "zhuqizq-by": "PROSE",
}

# README 记载的胡适日记五册；语料已剥离，只保留索引映射。
HUSHI_BOOKS = (
    ("lx", "留学日记（1910—1917）", "1910-1917", 1006, 448391),
    ("oc", "全编 OCR（1919—1949）", "全编OCR-1919-1949", 2913, 1596966),
    ("bl", "辑补卷（网络连载 1921—1938）", "辑补-网络连载", 69, 31586),
    ("tw", "晚年日记（1950—1953）", "1950-1953", 235, 62630),
    ("oc2", "全编 OCR（1954—1962）", "全编OCR-1954-1962", 380, 229377),
)

FORBIDDEN_CONTENT_KEYS = ("body", "text", "content", "fulltext", "chapter_text")


def rights_for_license(license_name: str) -> str:
    return LICENSE_TO_RIGHTS.get(license_name, "UNKNOWN")


def classify_book(book: dict) -> dict:
    """manifest 书条目 → 四维索引记录（仅元数据）。"""
    source = book["source"]
    if source not in SOURCE_PROFILE:
        raise ValueError(f"未登记的 kanseki 来源: {source}")
    ctype, channel, granularity = SOURCE_PROFILE[source]
    ctype = BOOK_OVERRIDES.get(book["id"], ctype)
    rights = rights_for_license(book.get("license", ""))
    return {
        "id": f"K-{book['id']}",
        "title": book["title"],
        "content_type": ctype,
        "channel": channel,
        "rights": rights,
        "access": ACCESS_BY_RIGHTS[rights],
        "granularity": granularity,
        "source": f"kanseki:{source}",
        "license": book.get("license", ""),
        "lang": book.get("lang", ""),
        "enabled": bool(book.get("enabled", True)),
        "local_body": False,
        "mapping": {
            "manifest": "kanseki/manifest.json",
            "manifest_id": book["id"],
            "reader_id": f"K-{book['id']}",
            "source_ref": book.get("ref", ""),
        },
        "note": book.get("note", ""),
    }


def classify_hushi() -> list[dict]:
    """胡适日记五册 → 索引记录；语料本身已迁出本仓。"""
    out = []
    for bid, title, directory, count, chars in HUSHI_BOOKS:
        out.append({
            "id": f"H-{bid}",
            "title": title,
            "content_type": "DIARY",
            "channel": "HTML_ARCHIVE",
            "rights": "PD_CLAIM",
            "access": ACCESS_BY_RIGHTS["PD_CLAIM"],
            "granularity": "ENTRY",
            "source": "hushi:local-archive",
            "license": "public-domain-claim",
            "lang": "zh-hans",
            "enabled": True,
            "local_body": False,
            "mapping": {
                "reader_id": bid,
                "local_dir": directory,
                "source_ref": "https://www.xuges.com/xdmj/hushi/index.htm",
            },
            "documented_count": count,
            "documented_chars": chars,
            "note": "语料已剥离；本仓只保留抓取器与索引映射。",
        })
    return out


def classify_noveldown_rules(rules_root: Path) -> list[dict]:
    """noveldown 规则逐条建索引；不抓正文、不记规则长 notes。"""
    out = []
    for path in sorted(rules_root.rglob("*.json")):
        raw = json.loads(path.read_text(encoding="utf-8"))
        rid = raw.get("id") or path.stem
        pool = raw.get("pool") or "未标注"
        enabled = bool(raw.get("enabled"))
        library_rule = rid in {"xuges.com", "gj.zdic.net"}
        ctype = "CLASSIC" if library_rule else "FICTION"
        out.append({
            "id": f"N-{rid}",
            "title": raw.get("name") or rid,
            "content_type": ctype,
            "channel": "RULE_SITE",
            "rights": "UNKNOWN",
            "access": "FREE_ONLY" if raw.get("free_only") else "UNVERIFIED",
            "granularity": "CHAPTER",
            "source": f"noveldown:{pool}",
            "license": "UNKNOWN",
            "lang": "zh",
            "enabled": enabled,
            "local_body": False,
            "risk": "MEDIUM" if pool == "免费镜像" else "LOW",
            "mapping": {
                "rule_file": path.relative_to(rules_root.parent.parent.parent).as_posix(),
                "demo_url": raw.get("demo_url", ""),
                "domains": raw.get("match", []),
            },
            "note": raw.get("disabled_reason", ""),
        })
    return out


def validate_record(record: dict) -> None:
    """机械校验：维度合法、映射存在、绝不携带正文。"""
    checks = (
        ("content_type", CONTENT_TYPES),
        ("channel", CHANNELS),
        ("rights", RIGHTS),
        ("granularity", GRANULARITIES),
    )
    for key, allowed in checks:
        if record.get(key) not in allowed:
            raise ValueError(f"{record.get('id', '?')}: {key}={record.get(key)!r} 不在词表内")
    if not isinstance(record.get("mapping"), dict) or not record["mapping"]:
        raise ValueError(f"{record.get('id', '?')}: 缺一一对应 mapping")
    leaked = [k for k in FORBIDDEN_CONTENT_KEYS if k in record]
    if leaked:
        raise ValueError(f"{record.get('id', '?')}: 索引记录禁止正文键 {leaked}")
