# -*- coding: utf-8 -*-
"""论文 OA 题录：只索引、无正文、可机械校验。"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAPERS = ROOT / "papers"
for p in (str(ROOT), str(PAPERS)):
    if p not in sys.path:
        sys.path.insert(0, p)

import pull as papers_pull  # noqa: E402
import taxonomy  # noqa: E402

SAMPLE_WORK = {
    "id": "https://openalex.org/W123456",
    "doi": "https://doi.org/10.1000/example",
    "display_name": "Chinese Classics Digitization Review",
    "publication_year": 2024,
    "type": "article",
    "language": "en",
    "cited_by_count": 7,
    "open_access": {"is_oa": True, "oa_url": "https://example.org/oapdf/123"},
    "best_oa_location": {
        "landing_page_url": "https://example.org/article/123",
        "pdf_url": "https://example.org/oapdf/123",
        "license": "cc-by",
    },
    "primary_location": {"source": {"display_name": "Journal of Example"}},
    "authorships": [{"author": {"display_name": "A. Author"}}],
    "abstract_inverted_index": {"Secret": [0]},
}


class PapersTest(unittest.TestCase):
    def test_to_record_metadata_only(self):
        record = papers_pull.to_record(SAMPLE_WORK)
        self.assertIsNotNone(record)
        self.assertEqual(record["id"], "P-W123456")
        self.assertEqual(record["content_type"], "PAPER")
        self.assertEqual(record["channel"], "JSON_API")
        self.assertEqual(record["rights"], "OA")
        self.assertEqual(record["granularity"], "ARTICLE")
        self.assertFalse(record["local_body"])
        for key in papers_pull.FORBIDDEN_KEYS:
            self.assertNotIn(key, record)
        taxonomy.validate_record(record)

    def test_non_oa_is_skipped(self):
        work = dict(SAMPLE_WORK, open_access={"is_oa": False, "oa_url": ""})
        self.assertIsNone(papers_pull.to_record(work))

    def test_parse_and_write_verify(self):
        cfg = papers_pull.manifest()
        records = papers_pull.parse({"results": [SAMPLE_WORK]}, cfg)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "index.json"
            payload = papers_pull.write_index(records, cfg, "test query", out)
            self.assertEqual(payload["count"], 1)
            n, errors = papers_pull.verify_index(out)
            self.assertEqual(n, 0, errors)
            self.assertNotIn("abstract_inverted_index", out.read_text(encoding="utf-8"))

    def test_verify_rejects_body_key(self):
        cfg = papers_pull.manifest()
        records = papers_pull.parse({"results": [SAMPLE_WORK]}, cfg)
        records[0]["body"] = "不得入库"
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "index.json"
            papers_pull.write_index(records, cfg, "test query", out)
            n, errors = papers_pull.verify_index(out)
            self.assertGreater(n, 0)
            self.assertTrue(any("禁止键" in e for e in errors))


if __name__ == "__main__":
    unittest.main()
