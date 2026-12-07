"""Headless self-check for guji_puller（2026-12-07 抓取器 + 索引口径）。

语料已剥离，旧的自检依赖 1910-1917/ 等目录会失败；本版改为校验真正留在仓内的东西：
四维分类、只索引纪律、一一映射、论文 OA 题录、单文件索引阅读器。

Run from anywhere:  python selfcheck.py
"""
from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import taxonomy  # noqa: E402

INDEX_JSON = ROOT / "索引清单.json"
INDEX_MD = ROOT / "索引清单.md"
PAPER_INDEX = ROOT / "papers" / "index.json"
ESSAY_INDEX = ROOT / "essays" / "index.json"
MAGAZINE_INDEX = ROOT / "magazines" / "index.json"
REPORT_INDEX = ROOT / "reports" / "index.json"
V2_INDEX = ROOT / "v2" / "index.json"
READER = ROOT / "索引阅读器.html"
DATA_RE = re.compile(
    r'<script id="INDEX_DATA" type="application/json">(.*?)</script>', re.S)
CHECK_NAMES = (
    "index metadata", "one-to-one mapping", "paper OA index",
    "essay metadata index", "magazine metadata index",
    "report metadata index", "v2 extended sources",
    "no fulltext artifacts", "index reader",
)
FORBIDDEN = taxonomy.FORBIDDEN_CONTENT_KEYS + (
    "abstract_inverted_index", "essay_text", "article_text",
    "journal_text", "report_text", "lyrics", "script_text",
    "entry_text", "abstract", "summary", "description")


def _check(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def _load_papers_module():
    spec = importlib.util.spec_from_file_location(
        "guji_papers_pull", ROOT / "papers" / "pull.py")
    if spec is None or spec.loader is None:
        raise RuntimeError("无法加载 papers/pull.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _load_essays_module():
    spec = importlib.util.spec_from_file_location(
        "guji_essays_pull", ROOT / "essays" / "pull.py")
    if spec is None or spec.loader is None:
        raise RuntimeError("无法加载 essays/pull.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _load_magazines_module():
    spec = importlib.util.spec_from_file_location(
        "guji_magazines_pull", ROOT / "magazines" / "pull.py")
    if spec is None or spec.loader is None:
        raise RuntimeError("无法加载 magazines/pull.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _load_reports_module():
    spec = importlib.util.spec_from_file_location(
        "guji_reports_pull", ROOT / "reports" / "pull.py")
    if spec is None or spec.loader is None:
        raise RuntimeError("无法加载 reports/pull.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _count_rules() -> int:
    return len(list((ROOT / "noveldown" / "noveldown" / "rules").rglob("*.json")))


def check_index_metadata() -> dict:
    payload = json.loads(INDEX_JSON.read_text(encoding="utf-8"))
    records = payload.get("records", [])
    _check(payload.get("schema_version") == "1.0", "索引 schema_version 不是 1.0")
    _check(bool(records), "索引为空")
    ids = [r["id"] for r in records]
    _check(len(ids) == len(set(ids)), "索引 id 重复")

    for r in records:
        taxonomy.validate_record(r)
        leaked = [k for k in FORBIDDEN if k in r]
        _check(not leaked, f"{r['id']}: 索引含禁止键 {leaked}")
        _check(r.get("local_body") is False, f"{r['id']}: local_body 必须为 false")
        _check(bool(r.get("mapping")), f"{r['id']}: 缺一一对应 mapping")

    summary = payload.get("summary", {})
    _check(summary.get("total") == len(records), "summary.total 与记录数不符")
    _check(summary.get("enabled") == sum(1 for r in records if r.get("enabled")),
           "summary.enabled 与记录数不符")
    for key, dim in (("by_content_type", "content_type"), ("by_channel", "channel"),
                     ("by_rights", "rights"), ("by_granularity", "granularity")):
        actual: dict[str, int] = {}
        for r in records:
            actual[r[dim]] = actual.get(r[dim], 0) + 1
        _check(summary.get(key) == actual, f"summary.{key} 与分布不符")

    md = INDEX_MD.read_text(encoding="utf-8")
    _check(str(len(records)) in md, "索引清单.md 总数与 JSON 不同步")
    return payload


def check_one_to_one(payload: dict) -> None:
    records = payload["records"]
    manifest = json.loads((ROOT / "kanseki" / "manifest.json").read_text(encoding="utf-8"))
    expected_k = {f"K-{b['id']}" for b in manifest["books"]}
    actual_k = {r["id"] for r in records if r["id"].startswith("K-")}
    _check(actual_k == expected_k, "kanseki manifest ↔ 索引未一一对应")

    expected_h = {f"H-{bid}" for bid, *_ in taxonomy.HUSHI_BOOKS}
    actual_h = {r["id"] for r in records if r["id"].startswith("H-")}
    _check(actual_h == expected_h, "胡适日记分册 ↔ 索引未一一对应")

    rules = _count_rules()
    actual_n = sum(1 for r in records if r["id"].startswith("N-"))
    _check(actual_n == rules, f"noveldown 规则 {rules} 条，索引 {actual_n} 条")
    for r in records:
        if r["id"].startswith("N-"):
            rel = r["mapping"].get("rule_file", "")
            _check((ROOT / rel).is_file(), f"{r['id']}: 规则文件不存在 {rel}")


def check_paper_oa_index(payload: dict) -> None:
    mod = _load_papers_module()
    n, errors = mod.verify_index(PAPER_INDEX)
    _check(not errors, f"论文题录校验失败: {errors[:3]}（{n} 项）")
    paper = json.loads(PAPER_INDEX.read_text(encoding="utf-8"))
    actual = {r["id"] for r in payload["records"]
              if r["content_type"] == "PAPER" and r["source"] == "openalex:works"}
    expected = {r["id"] for r in paper["records"]}
    _check(actual == expected, "论文题录 ↔ 统一索引未一一对应")
    _check(all(r.get("mapping", {}).get("oa_url") for r in paper["records"]),
           "论文题录缺 OA 链接")


def check_essay_metadata_index(payload: dict) -> None:
    mod = _load_essays_module()
    cfg = mod.manifest()
    n, errors = mod.verify_index(ESSAY_INDEX, cfg)
    _check(not errors, f"作文题录校验失败: {errors[:3]}（{n} 项）")
    essay = json.loads(ESSAY_INDEX.read_text(encoding="utf-8"))
    actual = {r["id"] for r in payload["records"] if r["content_type"] == "ESSAY"}
    expected = {r["id"] for r in essay["records"]}
    _check(actual == expected, "作文题录 ↔ 统一索引未一一对应")
    _check(all(r.get("mapping", {}).get("essay_url") for r in essay["records"]),
           "作文题录缺 essay_url 一一映射")


def check_magazine_metadata_index(payload: dict) -> None:
    mod = _load_magazines_module()
    cfg = mod.manifest()
    n, errors = mod.verify_index(MAGAZINE_INDEX, cfg)
    _check(not errors, f"期刊题录校验失败: {errors[:3]}（{n} 项）")
    magazine = json.loads(MAGAZINE_INDEX.read_text(encoding="utf-8"))
    actual = {r["id"] for r in payload["records"] if r["content_type"] == "MAGAZINE"}
    expected = {r["id"] for r in magazine["records"]}
    _check(actual == expected, "期刊题录 ↔ 统一索引未一一对应")
    _check(all(r.get("mapping", {}).get("source_ref") for r in magazine["records"]),
           "期刊题录缺 source_ref 一一映射")


def check_report_metadata_index(payload: dict) -> None:
    mod = _load_reports_module()
    cfg = mod.manifest()
    n, errors = mod.verify_index(REPORT_INDEX, cfg)
    _check(not errors, f"报告题录校验失败: {errors[:3]}（{n} 项）")
    report = json.loads(REPORT_INDEX.read_text(encoding="utf-8"))
    actual = {r["id"] for r in payload["records"] if r["content_type"] == "REPORT"}
    expected = {r["id"] for r in report["records"]}
    _check(actual == expected, "报告题录 ↔ 统一索引未一一对应")
    _check(all(r.get("mapping", {}).get("oa_url") for r in report["records"]),
           "报告题录缺 OA 链接")


def check_v2_extended_sources(payload: dict) -> None:
    spec = importlib.util.spec_from_file_location(
        "guji_v2_pull", ROOT / "v2" / "pull.py")
    _check(spec is not None and spec.loader is not None, "无法加载 v2/pull.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    n, errors = mod.verify_index(V2_INDEX)
    _check(not errors, f"v2 索引校验失败: {errors[:3]}（{n} 项）")
    data = json.loads(V2_INDEX.read_text(encoding="utf-8"))
    actual = {r["id"] for r in payload["records"] if r["source"].startswith("v2:")}
    actual |= {r["id"] for r in payload["records"] if r["source"] == "registry:v2"}
    expected = {r["id"] for r in data["records"]}
    _check(actual == expected, "v2 来源登记 ↔ 统一索引未一一对应")
    _check({"LYRICS", "SCRIPT", "REFERENCE", "CODE_REPO"} <= set(taxonomy.CONTENT_TYPES),
           "v2 内容体裁未登记")
    _check(len(taxonomy.SOURCE_REGISTRY) >= 19, "来源登记不足 19 条")


def check_no_fulltext_artifacts() -> None:
    allowed = {"README.md", "manifest.json", "index.json", "pull.py"}
    for folder, index_path in (
        ("papers", PAPER_INDEX), ("essays", ESSAY_INDEX),
        ("magazines", MAGAZINE_INDEX), ("reports", REPORT_INDEX),
        ("v2", V2_INDEX),
    ):
        directory = ROOT / folder
        actual = {p.name for p in directory.iterdir() if p.is_file()}
        _check(actual <= allowed, f"{folder}/ 出现额外文件 {sorted(actual - allowed)}")
        _check(not (directory / "fulltext").exists(), f"{folder}/fulltext 不应存在")
        _check(not (directory / "essays").exists(), "essays/essays 不应存在")
        data = json.loads(index_path.read_text(encoding="utf-8"))
        for r in data.get("records", []):
            for key in FORBIDDEN:
                _check(key not in r, f"{folder} 题录 {r.get('id')} 含禁止键 {key}")


def check_index_reader(payload: dict) -> None:
    html = READER.read_text(encoding="utf-8")
    match = DATA_RE.search(html)
    _check(match is not None, "索引阅读器缺 INDEX_DATA 数据块")
    parsed = json.loads(match.group(1))
    _check(parsed == payload, "索引阅读器内嵌数据与索引清单不同步")
    _check("索引阅读器" in html and "四维" in html, "索引阅读器缺统一口径说明")
    _check("content_type" in html and "granularity" in html,
           "索引阅读器缺四维筛选")
    skeleton = DATA_RE.sub("", html)
    _check("<script src=" not in skeleton and "<link " not in skeleton,
           "索引阅读器含外部依赖（数据块内的规则证据文本不计）")


def main() -> int:
    try:
        payload = check_index_metadata()
    except Exception as exc:  # noqa: BLE001
        print(f"FAIL: index metadata: {type(exc).__name__}: {exc}")
        return 1
    checks = (
        ("one-to-one mapping", lambda: check_one_to_one(payload)),
        ("paper OA index", lambda: check_paper_oa_index(payload)),
        ("essay metadata index", lambda: check_essay_metadata_index(payload)),
        ("magazine metadata index", lambda: check_magazine_metadata_index(payload)),
        ("report metadata index", lambda: check_report_metadata_index(payload)),
        ("v2 extended sources", lambda: check_v2_extended_sources(payload)),
        ("no fulltext artifacts", check_no_fulltext_artifacts),
        ("index reader", lambda: check_index_reader(payload)),
    )
    for name, fn in checks:
        try:
            fn()
        except Exception as exc:  # noqa: BLE001
            print(f"FAIL: {name}: {type(exc).__name__}: {exc}")
            return 1
    print("selfcheck ok: " + ", ".join(CHECK_NAMES))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
