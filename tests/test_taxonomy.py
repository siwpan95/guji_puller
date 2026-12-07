# -*- coding: utf-8 -*-
"""四维分类口径的机械校验（零第三方依赖）。"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import taxonomy  # noqa: E402


class TaxonomyTest(unittest.TestCase):
    def test_manifest_books_all_classified(self):
        manifest = json.loads((ROOT / "kanseki" / "manifest.json").read_text(encoding="utf-8"))
        records = [taxonomy.classify_book(b) for b in manifest["books"]]
        self.assertEqual(len(records), 21)
        for r in records:
            taxonomy.validate_record(r)
            self.assertFalse(r["local_body"])
            self.assertIn(r["content_type"], taxonomy.CONTENT_TYPES)
            self.assertIn(r["rights"], taxonomy.RIGHTS)
            self.assertEqual(r["mapping"]["manifest"], "kanseki/manifest.json")

    def test_hushi_index_only(self):
        records = taxonomy.classify_hushi()
        self.assertEqual(len(records), 5)
        self.assertTrue(all(r["content_type"] == "DIARY" for r in records))
        self.assertTrue(all("local_dir" in r["mapping"] for r in records))
        for r in records:
            taxonomy.validate_record(r)

    def test_noveldown_rules_indexed(self):
        records = taxonomy.classify_noveldown_rules(
            ROOT / "noveldown" / "noveldown" / "rules")
        self.assertGreaterEqual(len(records), 300)
        self.assertTrue(all(r["channel"] == "RULE_SITE" for r in records))
        self.assertTrue(all("rule_file" in r["mapping"] for r in records))
        self.assertTrue(all(r["rights"] == "UNKNOWN" for r in records))
        for r in records:
            taxonomy.validate_record(r)

    def test_reject_body_in_index(self):
        r = taxonomy.classify_hushi()[0]
        r["body"] = "正文不得入索引"
        with self.assertRaises(ValueError):
            taxonomy.validate_record(r)

    def test_rules_root_is_not_rewritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            rules = Path(tmp) / "rules"
            rules.mkdir()
            (rules / "demo.json").write_text(
                json.dumps({"id": "demo", "name": "示例站", "pool": "正版",
                            "enabled": True, "free_only": True,
                            "demo_url": "https://example.com", "match": ["example.com"]}),
                encoding="utf-8")
            rows = taxonomy.classify_noveldown_rules(rules)
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["id"], "N-demo")
            self.assertEqual(json.loads((rules / "demo.json").read_text(encoding="utf-8"))["id"], "demo")


if __name__ == "__main__":
    unittest.main()
