# -*- coding: utf-8 -*-
"""期刊题录：刊级元数据、无正文、一一映射可校验。"""
from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAGS = ROOT / "magazines"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import taxonomy  # noqa: E402

spec = importlib.util.spec_from_file_location("guji_magazines_pull", MAGS / "pull.py")
pull = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pull)

SAMPLE = {
    "id": "https://openalex.org/S123",
    "display_name": "Chinese Literature Review",
    "issn_l": "1234-5678",
    "issn": ["1234-5678"],
    "host_organization_name": "Example Press",
    "country_code": "CN",
    "type": "journal",
    "works_count": 42,
    "cited_by_count": 7,
    "is_oa": True,
    "homepage_url": "https://example.org/journal",
    "ids": {"openalex": "https://openalex.org/S123"},
}


class MagazinesTest(unittest.TestCase):
    def test_to_record_metadata_only(self):
        r = pull.to_record(SAMPLE)
        self.assertEqual(r["id"], "M-S123")
        self.assertEqual(r["content_type"], "MAGAZINE")
        self.assertEqual(r["granularity"], "BOOK")
        self.assertEqual(r["rights"], "UNKNOWN")
        self.assertFalse(r["local_body"])
        self.assertEqual(r["mapping"]["source_ref"], "https://openalex.org/S123")
        for key in pull.FORBIDDEN_KEYS:
            self.assertNotIn(key, r)
        taxonomy.validate_record(r)

    def test_write_and_verify(self):
        cfg = pull.manifest()
        records = pull.parse({"results": [SAMPLE]})
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "index.json"
            pull.write_index(records, cfg, "test", out)
            n, errors = pull.verify_index(out, dict(cfg, expected_count=1))
            self.assertEqual(n, 0, errors)

    def test_verify_rejects_article_text(self):
        cfg = pull.manifest()
        records = pull.parse({"results": [SAMPLE]})
        records[0]["article_text"] = "不得入库"
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "index.json"
            pull.write_index(records, cfg, "test", out)
            n, errors = pull.verify_index(out, dict(cfg, expected_count=1))
            self.assertGreater(n, 0)
            self.assertTrue(any("禁止键" in e for e in errors))

    def test_live_index_has_20_records(self):
        cfg = pull.manifest()
        n, errors = pull.verify_index(MAGS / "index.json", cfg)
        self.assertEqual(n, 0, errors)
        data = json.loads((MAGS / "index.json").read_text(encoding="utf-8"))
        self.assertEqual(data["count"], 20)
        self.assertEqual(len({r["id"] for r in data["records"]}), 20)
        self.assertGreaterEqual(sum(1 for r in data["records"] if r["issn_l"]), 18)


if __name__ == "__main__":
    unittest.main()
