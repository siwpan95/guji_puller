# -*- coding: utf-8 -*-
"""报告题录：只索引、无正文、可机械校验。"""
from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / "reports"
for p in (str(ROOT), str(REPORTS)):
    if p not in sys.path:
        sys.path.insert(0, p)

import taxonomy  # noqa: E402

spec = importlib.util.spec_from_file_location("guji_reports_pull", REPORTS / "pull.py")
pull = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pull)

SAMPLE = {
    "id": "https://openalex.org/W123",
    "doi": "https://doi.org/10.1000/report",
    "display_name": "China Development Report",
    "publication_year": 2024,
    "type": "report",
    "language": "en",
    "cited_by_count": 3,
    "open_access": {"is_oa": True, "oa_url": "https://example.org/report.pdf"},
    "best_oa_location": {
        "landing_page_url": "https://example.org/report",
        "pdf_url": "https://example.org/report.pdf",
        "license": "cc-by",
    },
    "primary_location": {"source": {"display_name": "Example Institute"}},
    "authorships": [{"author": {"display_name": "A. Author"}}],
    "abstract_inverted_index": {"Secret": [0]},
}


class ReportsTest(unittest.TestCase):
    def test_to_record_metadata_only(self):
        r = pull.to_record(SAMPLE)
        self.assertIsNotNone(r)
        self.assertEqual(r["id"], "R-W123")
        self.assertEqual(r["content_type"], "REPORT")
        self.assertEqual(r["work_type"], "report")
        self.assertFalse(r["local_body"])
        for key in pull.FORBIDDEN_KEYS:
            self.assertNotIn(key, r)
        taxonomy.validate_record(r)

    def test_non_oa_is_skipped(self):
        work = dict(SAMPLE, open_access={"is_oa": False, "oa_url": ""})
        self.assertIsNone(pull.to_record(work))

    def test_write_and_verify(self):
        cfg = pull.manifest()
        records = pull.parse({"results": [SAMPLE]})
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "index.json"
            pull.write_index(records, cfg, "test", out)
            n, errors = pull.verify_index(out, dict(cfg, expected_count=1))
            self.assertEqual(n, 0, errors)
            self.assertNotIn("abstract_inverted_index", out.read_text(encoding="utf-8"))

    def test_live_index_has_50_records(self):
        cfg = pull.manifest()
        n, errors = pull.verify_index(REPORTS / "index.json", cfg)
        self.assertEqual(n, 0, errors)
        data = json.loads((REPORTS / "index.json").read_text(encoding="utf-8"))
        self.assertEqual(data["count"], 50)
        self.assertEqual(len({r["id"] for r in data["records"]}), 50)


if __name__ == "__main__":
    unittest.main()
