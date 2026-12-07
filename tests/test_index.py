# -*- coding: utf-8 -*-
"""索引构建：只含元数据、一一映射、论文题录可并入。"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import index as index_mod  # noqa: E402
import taxonomy  # noqa: E402


PAPER_RECORD = {
    "id": "P-W123",
    "title": "OA 论文样题",
    "content_type": "PAPER",
    "channel": "JSON_API",
    "rights": "OA",
    "access": "PUBLIC_OA_LINK_ONLY",
    "granularity": "ARTICLE",
    "source": "openalex:works",
    "license": "UNKNOWN",
    "lang": "en",
    "enabled": True,
    "local_body": False,
    "mapping": {"source_ref": "https://openalex.org/W123", "oa_url": "https://example.com/pdf"},
    "note": "测试样本",
}


class IndexTest(unittest.TestCase):
    def test_build_index_metadata_only(self):
        payload = index_mod.build(ROOT)
        self.assertEqual(payload["schema_version"], "1.0")
        self.assertGreaterEqual(payload["summary"]["total"], 300)
        self.assertTrue(payload["records"])
        for r in payload["records"]:
            taxonomy.validate_record(r)
            self.assertFalse(r["local_body"])

    def test_ids_are_unique(self):
        payload = index_mod.build(ROOT)
        ids = [r["id"] for r in payload["records"]]
        self.assertEqual(len(ids), len(set(ids)))

    def test_markdown_has_no_fulltext_marker(self):
        payload = index_mod.build(ROOT)
        md = index_mod.to_markdown(payload)
        self.assertIn("本清单只含索引元数据，不含任何正文", md)
        self.assertNotIn("## 正文", md)

    def test_paper_records_merge(self):
        with tempfile.TemporaryDirectory() as tmp:
            papers = Path(tmp) / "papers.json"
            papers.write_text(json.dumps({"records": [PAPER_RECORD]}, ensure_ascii=False), encoding="utf-8")
            payload = index_mod.build(ROOT, papers)
            papers_rows = [r for r in payload["records"]
                           if r["content_type"] == "PAPER"
                           and r["source"] == "openalex:works"]
            self.assertEqual(len(papers_rows), 1)
            self.assertEqual(papers_rows[0]["id"], "P-W123")
            self.assertIn("oa_url", papers_rows[0]["mapping"])


if __name__ == "__main__":
    unittest.main()
