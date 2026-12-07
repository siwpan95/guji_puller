# -*- coding: utf-8 -*-
"""作文题录：只 scores.txt、无正文、一一映射可校验。"""
from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ESSAYS = ROOT / "essays"
for p in (str(ROOT), str(ESSAYS)):
    if p not in sys.path:
        sys.path.insert(0, p)

import taxonomy  # noqa: E402

spec = importlib.util.spec_from_file_location("guji_essays_pull", ESSAYS / "pull.py")
pull = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pull)

SCORES = "A-0001\t那一次，我找回了自尊\t75\nA-0002\t我因朋友而自豪\t85\nBAD\t坏行\t90\n"


class EssaysTest(unittest.TestCase):
    def test_parse_metadata_only(self):
        cfg = pull.manifest()
        records = pull.parse(SCORES, cfg)
        self.assertEqual(len(records), 2)
        first = records[0]
        self.assertEqual(first["id"], "E-A-0001")
        self.assertEqual(first["content_type"], "ESSAY")
        self.assertEqual(first["rights"], "MIT")
        self.assertEqual(first["score"], 75)
        self.assertFalse(first["local_body"])
        self.assertEqual(first["mapping"]["essay_file"], "essays/A-0001.txt")
        for key in pull.FORBIDDEN_KEYS:
            self.assertNotIn(key, first)
        taxonomy.validate_record(first)

    def test_write_and_verify(self):
        cfg = pull.manifest()
        records = pull.parse(SCORES, cfg)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "index.json"
            pull.write_index(records, cfg, out)
            n, errors = pull.verify_index(out, dict(cfg, essay_count=2))
            self.assertEqual(n, 0, errors)
            self.assertNotIn("essay_text", out.read_text(encoding="utf-8"))

    def test_verify_rejects_body(self):
        cfg = pull.manifest()
        records = pull.parse(SCORES, cfg)
        records[0]["body"] = "不得入库"
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "index.json"
            pull.write_index(records, cfg, out)
            n, errors = pull.verify_index(out, dict(cfg, essay_count=2))
            self.assertGreater(n, 0)
            self.assertTrue(any("禁止键" in e for e in errors))

    def test_live_index_has_300_records(self):
        cfg = pull.manifest()
        n, errors = pull.verify_index(ESSAYS / "index.json", cfg)
        self.assertEqual(n, 0, errors)
        data = json.loads((ESSAYS / "index.json").read_text(encoding="utf-8"))
        self.assertEqual(data["count"], 300)
        self.assertEqual(len({r["essay_id"] for r in data["records"]}), 300)


if __name__ == "__main__":
    unittest.main()
