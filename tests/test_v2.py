# -*- coding: utf-8 -*-
"""v2 扩展来源：登记覆盖、只索引、无正文。"""
from __future__ import annotations

import importlib.util
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import taxonomy  # noqa: E402

spec = importlib.util.spec_from_file_location("guji_v2_pull", ROOT / "v2" / "pull.py")
v2 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v2)


class V2Test(unittest.TestCase):
    def test_registry_covers_requested_sources(self):
        ids = {r[0] for r in taxonomy.SOURCE_REGISTRY}
        for sid in ("baidu-baike", "moegirl", "geng8", "lrclib",
                    "imsdb", "uspto-odp", "jdhao-blog",
                    "paper-reading-skills", "arxiv", "crossref"):
            self.assertIn(sid, ids)
        statuses = {r[0]: r[6] for r in taxonomy.SOURCE_REGISTRY}
        self.assertEqual(statuses["baidu-baike"], "REGISTER_ONLY")
        self.assertEqual(statuses["moegirl"], "ACTIVE")

    def test_extended_dimensions_registered(self):
        for ctype in ("LYRICS", "SCRIPT", "REFERENCE", "PATENT",
                      "TUTORIAL", "CODE_REPO"):
            self.assertIn(ctype, taxonomy.CONTENT_TYPES)
        self.assertIn("HTML_SITE", taxonomy.CHANNELS)
        self.assertIn("KEY_REQUIRED", taxonomy.RIGHTS)

    def test_live_v2_index_verifies(self):
        n, errors = v2.verify_index(ROOT / "v2" / "index.json")
        self.assertEqual(n, 0, errors)
        data = json.loads((ROOT / "v2" / "index.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(data["count"], 150)
        self.assertIn("LYRICS", {r["content_type"] for r in data["records"]})
        self.assertIn("SCRIPT", {r["content_type"] for r in data["records"]})
        for r in data["records"]:
            for key in v2.FORBIDDEN:
                self.assertNotIn(key, r)

    def test_registry_records_are_metadata_only(self):
        records = taxonomy.classify_registry()
        self.assertGreaterEqual(len(records), 19)
        for r in records:
            taxonomy.validate_record(r)
            self.assertFalse(r["local_body"])
            self.assertTrue(r["status"] in {"ACTIVE", "REGISTER_ONLY", "BLOCKED"})


if __name__ == "__main__":
    unittest.main()
