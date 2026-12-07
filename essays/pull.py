#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""作文题录索引（AES-Dataset scores.txt）。

只拉 scores.txt（编号/标题/分数），不请求 essays/*.txt 正文，不写正文入仓。
"""
from __future__ import annotations

import argparse
import base64
import json
import re
import subprocess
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

USER_AGENT = "guji_puller-essays/0.1 (metadata index only)"
FORBIDDEN_KEYS = taxonomy.FORBIDDEN_CONTENT_KEYS + ("essay_text",)
RE_ID = re.compile(r"^A-\d{4}$")


def manifest() -> dict:
    return json.loads((HERE / "manifest.json").read_text(encoding="utf-8"))


def github_token() -> str | None:
    tok = __import__("os").environ.get("GITHUB_TOKEN")
    if tok:
        return tok
    try:
        out = subprocess.run(
            ["git", "credential", "fill"],
            input="protocol=https\nhost=github.com\n\n",
            capture_output=True, text=True, timeout=15,
        ).stdout
        for line in out.splitlines():
            if line.startswith("password="):
                return line.split("=", 1)[1] or None
    except Exception:  # noqa: BLE001
        pass
    return None


def http_get_json(url: str, *, retries: int = 3) -> dict:
    headers = {"User-Agent": USER_AGENT, "Accept": "application/vnd.github+json"}
    tok = github_token()
    if tok:
        headers["Authorization"] = "token " + tok
    req = urllib.request.Request(url, headers=headers)
    last = None
    for i in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except Exception as e:  # noqa: BLE001
            last = e
            if i + 1 < retries:
                time.sleep(2 ** i)
    raise RuntimeError(f"GitHub API 请求失败: {url}") from last


def fetch_scores(cfg: dict) -> str:
    """只取 scores.txt 内容；不请求 essays/*.txt。"""
    repo, path, branch = cfg["repo"], cfg["scores_path"], cfg["branch"]
    url = (f"https://api.github.com/repos/{repo}/contents/"
           f"{urllib.parse.quote(path)}?ref={urllib.parse.quote(branch)}")
    data = http_get_json(url)
    if data.get("encoding") != "base64":
        raise RuntimeError(f"scores.txt 返回非 base64: {data.get('encoding')}")
    raw = base64.b64decode(data["content"])
    return raw.decode(cfg.get("encoding", "utf-8"))


def parse(text: str, cfg: dict, limit: int | None = None) -> list[dict]:
    """GB18030 解码后的 scores.txt → 题录记录（无正文）。"""
    records = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        parts = line.split("\t")
        if len(parts) < 3:
            continue
        essay_id, title, score_raw = parts[0].strip(), parts[1].strip(), parts[2].strip()
        if not RE_ID.match(essay_id):
            continue
        try:
            score = int(score_raw)
        except ValueError:
            continue
        if not title:
            continue
        records.append(to_record(essay_id, title, score, cfg))
        if limit and len(records) >= limit:
            break
    if not records:
        raise RuntimeError("scores.txt 未解析出作文题录")
    return records


def to_record(essay_id: str, title: str, score: int, cfg: dict) -> dict:
    repo, branch = cfg["repo"], cfg["branch"]
    essay_path = f"{cfg.get('essays_dir', 'essays')}/{essay_id}.txt"
    base = f"https://github.com/{repo}/blob/{branch}"
    return {
        "id": f"E-{essay_id}",
        "title": title,
        "content_type": "ESSAY",
        "channel": "GIT_API",
        "rights": "MIT",
        "access": "PUBLIC_REDISTRIBUTABLE",
        "granularity": "ARTICLE",
        "source": "aes-dataset:scores",
        "license": cfg.get("license", "MIT"),
        "lang": "zh-hans",
        "enabled": True,
        "local_body": False,
        "essay_id": essay_id,
        "score": score,
        "mapping": {
            "source_ref": f"{base}/{cfg.get('scores_path', 'scores.txt')}",
            "dataset_ref": cfg.get("scores_path", "scores.txt"),
            "essay_file": essay_path,
            "essay_url": f"{base}/{essay_path}",
        },
        "note": "题录索引；作文正文未下载、未入库；评分为数据集作者主观标注。",
    }


def write_index(records: list[dict], cfg: dict, out: Path) -> dict:
    payload = {
        "schema_version": "1.0",
        "built_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "source": cfg.get("source", "aes-dataset"),
        "repo": cfg.get("repo", ""),
        "branch": cfg.get("branch", ""),
        "scores_path": cfg.get("scores_path", ""),
        "license": cfg.get("license", ""),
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
        errors.append("作文题录 id 重复")
    expected = int(cfg.get("essay_count", 300))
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
        if not 0 <= int(r.get("score", -1)) <= 100:
            errors.append(f"{r.get('id')}: score 越界 {r.get('score')}")
        m = r.get("mapping", {})
        if not m.get("essay_file") or not m.get("essay_url"):
            errors.append(f"{r.get('id')}: 缺 essay_file/essay_url 一一映射")
        if r.get("local_body") is not False:
            errors.append(f"{r.get('id')}: local_body 必须为 false")
    return len(errors), errors


def cmd_fetch(a: argparse.Namespace) -> int:
    cfg = manifest()
    text = fetch_scores(cfg)
    records = parse(text, cfg, a.limit)
    out = Path(a.out).resolve() if a.out else HERE / "index.json"
    write_index(records, cfg, out)
    print(f"作文题录: {len(records)} 条 → {out.name}（只 scores.txt；正文未下载）")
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
    print(f"verify ok: {data['count']} 条作文题录 / 0 正文键")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="essays.pull", description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    f = sub.add_parser("fetch", help="拉取 scores.txt 题录索引")
    f.add_argument("--limit", type=int, default=0, help="限制条数（0=全部）")
    f.add_argument("--out", help="输出 index.json 路径")
    f.set_defaults(func=cmd_fetch)
    v = sub.add_parser("verify", help="校验题录索引")
    v.add_argument("--index", help="题录索引路径")
    v.set_defaults(func=cmd_verify)
    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
