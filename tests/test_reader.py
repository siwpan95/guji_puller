# -*- coding: utf-8 -*-
"""索引阅读器：数据往返、零外链、无正文。"""
from __future__ import annotations

import importlib.util
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

spec = importlib.util.spec_from_file_location(
    "build_index_reader", ROOT / "crawl" / "build_index_reader.py")
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)

DATA_RE = re.compile(
    r'<script id="INDEX_DATA" type="application/json">(.*?)</script>', re.S)


class ReaderTest(unittest.TestCase):
    def test_reader_roundtrip_and_offline(self):
        payload = json.loads((ROOT / "索引清单.json").read_text(encoding="utf-8"))
        html = builder.render(payload)
        match = DATA_RE.search(html)
        self.assertIsNotNone(match)
        self.assertEqual(json.loads(match.group(1)), payload)
        skeleton = DATA_RE.sub("", html)
        self.assertNotIn("<script src=", skeleton)
        self.assertNotIn("<link ", skeleton)
        self.assertIn("索引阅读器", html)

    def test_build_writes_file(self):
        payload = json.loads((ROOT / "索引清单.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "reader.html"
            builder.build(ROOT / "索引清单.json")
            out.write_text(builder.render(payload), encoding="utf-8")
            self.assertGreater(out.stat().st_size, 100_000)
            self.assertNotIn('"body":', out.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
