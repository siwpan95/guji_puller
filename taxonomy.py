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
    "QA", "SCRIPT", "LYRICS", "IMAGE_OCR", "TUTORIAL", "CODE_REPO",
)
CHANNELS = (
    "GIT_API", "GIT_CLONE", "MEDIAWIKI_API", "SITEMAP_HTML", "JSON_API",
    "RULE_SITE", "PDF_OCR", "MANUAL_EXPORT", "HTML_ARCHIVE",
    "HTML_SITE", "KEY_API",
)
RIGHTS = (
    "PD_CLAIM", "MIT", "CC_BY", "CC_BY_SA", "CC_BY_NC", "OA",
    "REGISTERED", "INSTITUTION", "COMMERCIAL", "UNKNOWN",
    "SITE_TOS", "KEY_REQUIRED",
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
    "SITE_TOS": "SITE_TOS_METADATA_ONLY",
    "KEY_REQUIRED": "KEY_REQUIRED_NO_FETCH",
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


# v2 来源登记：不局限单一百科/单一论文源。status 以本机实测为准。
# ACTIVE = 已有或本轮落地适配器；REGISTER_ONLY = 只登记不抓；BLOCKED = 本机不可复现。
SOURCE_REGISTRY = (
    ("openalex-works", "OpenAlex Works", "PAPER", "JSON_API", "OA", "ARTICLE", "ACTIVE",
     "本机实测 200；papers/pull.py 已接入", "https://api.openalex.org/works"),
    ("arxiv", "arXiv API", "PAPER", "JSON_API", "OA", "ARTICLE", "ACTIVE",
     "本机实测 200；preprint 题录", "https://export.arxiv.org/api/query"),
    ("crossref", "Crossref REST API", "PAPER", "JSON_API", "UNKNOWN", "ARTICLE", "ACTIVE",
     "本机实测 200；DOI 题录", "https://api.crossref.org/works"),
    ("semanticscholar", "Semantic Scholar Graph API", "PAPER", "JSON_API", "OA", "ARTICLE", "REGISTER_ONLY",
     "本机实测匿名 429；待注册/退避后启用", "https://api.semanticscholar.org/graph/v1/paper/search"),
    ("pubscholar", "PubScholar 公益学术平台", "PAPER", "HTML_SITE", "OA", "ARTICLE", "REGISTER_ONLY",
     "官方平台，开放全文需逐页判断；未纳入自动链路", "https://pubscholar.cn/"),
    ("baidu-baike", "百度百科", "REFERENCE", "HTML_SITE", "SITE_TOS", "ENTRY", "REGISTER_ONLY",
     "本机实测词条页 403；无公开匿名 API，只登记", "https://baike.baidu.com/"),
    ("moegirl", "萌娘百科", "REFERENCE", "HTML_SITE", "CC_BY_NC", "ENTRY", "ACTIVE",
     "本机实测主页 200；api.php 返回 action-notallowed，改走公开 HTML 条目索引",
     "https://zh.moegirl.org.cn/Mainpage"),
    ("geng8", "梗百科 geng8.com", "REFERENCE", "HTML_SITE", "SITE_TOS", "ENTRY", "ACTIVE",
     "本机实测首页 200；/word/*.html 词条可索引", "https://www.geng8.com/"),
    ("gengbaike-cn", "梗百科 gengbaike.cn", "REFERENCE", "HTML_SITE", "SITE_TOS", "ENTRY", "REGISTER_ONLY",
     "本机 SSL 证书校验失败；只登记", "https://www.gengbaike.cn/"),
    ("wikipedia-zh", "中文维基百科", "REFERENCE", "MEDIAWIKI_API", "CC_BY_SA", "ENTRY", "BLOCKED",
     "本机实测 API 超时；保留历史口径", "https://zh.wikipedia.org/w/api.php"),
    ("wikidata", "Wikidata", "REFERENCE", "JSON_API", "CC_BY", "ENTRY", "BLOCKED",
     "本机实测连接重置；保留历史口径", "https://www.wikidata.org/w/api.php"),
    ("lrclib", "LRCLIB", "LYRICS", "JSON_API", "CC_BY", "ARTICLE", "ACTIVE",
     "本机实测 /api/v2/search 200；只索引曲目元数据，不取歌词正文",
     "https://lrclib.net/api/v2/search"),
    ("imsdb", "IMSDb 剧本库", "SCRIPT", "HTML_SITE", "UNKNOWN", "ARTICLE", "ACTIVE",
     "本机实测 /genre/Drama 200；只索引剧本名与链接",
     "https://imsdb.com/genre/Drama"),
    ("simplyscripts", "SimplyScripts", "SCRIPT", "HTML_SITE", "UNKNOWN", "ARTICLE", "REGISTER_ONLY",
     "本机实测 200；版权状态因作品而异，暂只登记", "https://www.simplyscripts.com/"),
    ("gutenberg", "Project Gutenberg 戏剧", "SCRIPT", "HTML_ARCHIVE", "PD_CLAIM", "BOOK", "REGISTER_ONLY",
     "本机 SSL 证书校验失败；公版戏剧原文站待后续处理", "https://www.gutenberg.org/"),
    ("uspto-odp", "USPTO Open Data Portal / PatentsView", "PATENT", "KEY_API", "KEY_REQUIRED", "ARTICLE", "REGISTER_ONLY",
     "本机确认公开 API 需 ODP key；无 key 不拉，支持用户导出文件导入",
     "https://data.uspto.gov/"),
    ("google-patents", "Google Patents", "PATENT", "HTML_SITE", "UNKNOWN", "ARTICLE", "BLOCKED",
     "本机 xhr 查询超时；只登记", "https://patents.google.com/"),
    ("runoob", "菜鸟教程 runoob.com", "TUTORIAL", "HTML_SITE", "SITE_TOS", "ARTICLE", "ACTIVE",
     "本机实测首页 200；首页教程入口索引，正文不下载、不入库", "https://www.runoob.com/"),
    ("jdhao-blog", "jdhao.github.io 技术博客", "TUTORIAL", "HTML_SITE", "SITE_TOS", "ARTICLE", "REGISTER_ONLY",
     "用户点名的个人技术站样本；未纳入自动链路", "https://jdhao.github.io/"),
    ("paper-reading-skills", "用户榜单：论文阅读 Skill / 仓库", "CODE_REPO", "GIT_API", "UNKNOWN", "BOOK", "REGISTER_ONLY",
     "用户给定榜单 10 项（evil-read-arxiv / DeepPaperNote / PaperForge 等）；仅登记，不复制内容",
     "https://github.com/search?q=paper+reading+skill"),
)


def classify_registry() -> list[dict]:
    """来源登记 → 统一索引记录；status 决定 enabled。"""
    out = []
    for sid, title, ctype, channel, rights, granularity, status, note, url in SOURCE_REGISTRY:
        out.append({
            "id": f"SRC-{sid}",
            "title": title,
            "content_type": ctype,
            "channel": channel,
            "rights": rights,
            "access": ACCESS_BY_RIGHTS[rights],
            "granularity": granularity,
            "source": "registry:v2",
            "license": rights,
            "lang": "und",
            "enabled": status == "ACTIVE",
            "local_body": False,
            "status": status,
            "mapping": {"source_ref": url},
            "note": note,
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
