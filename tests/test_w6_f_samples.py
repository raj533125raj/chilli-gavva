"""W6-F-1: Cowork free-sample texts go through the existing free sample path only when they pass the same truth
check as every new listing against the sample's own files; price stays $0; hidden parents are dropped."""
import io
import json
import os
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "tools"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))
os.environ.setdefault("CHILLI_TEST", "1")

import cowork_samples  # noqa: E402
import import_cowork_content as importer  # noqa: E402

SAMPLE = """# G-1 free sample listing — from pack-35

**Price:** $0, pay what you want. Owner sets this in Gumroad by hand.

## Title (≤70 chars)
Event Vendor List Sheet (Sample, Pay What You Want) — 51 chars

## 3-line description
1. A one-tab list to track event vendors, quotes and contacts.
2. Five sample rows (made-up data) show how to fill each column.
3. A sample from our event budget tracker. The full file has more tabs.

## What is inside
- One Excel file (.xlsx) with one tab.
"""


def sample_folder(tmp, desc_name="vendor-list.xlsx"):
    folder = Path(tmp) / "sample"
    folder.mkdir(parents=True)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as book:
        book.writestr("xl/workbook.xml", '<workbook><sheets><sheet name="Vendors" sheetId="1"/></sheets></workbook>')
    with zipfile.ZipFile(folder / "product.zip", "w") as archive:
        archive.writestr(desc_name, buf.getvalue())
        archive.writestr("README.txt", "Personal use only.")
    return folder


class ParseAndImport(unittest.TestCase):
    def test_title_loses_the_counter_and_description_is_three_lines(self):
        parsed = importer.parse_sample(SAMPLE)
        self.assertEqual(parsed["title"], "Event Vendor List Sheet (Sample, Pay What You Want)")
        self.assertEqual(len(parsed["lines"]), 3)
        self.assertTrue(parsed["lines"][0].startswith("A one-tab list"))

    def test_hidden_parent_is_dropped_and_good_sample_kept(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        src = Path(tmp.name) / "src"
        src.mkdir()
        (src / "pack-35.md").write_text(SAMPLE, encoding="utf-8")
        (src / "pack-17.md").write_text(SAMPLE, encoding="utf-8")
        out = Path(tmp.name) / "sample_texts.json"
        imported, dropped = importer.import_samples(src, out, frozenset({"pack-17"}))
        data = json.loads(out.read_text(encoding="utf-8"))
        self.assertEqual(sorted(data), ["pack-35"])
        self.assertEqual(imported, 1)
        self.assertTrue(any(line.startswith("pack-17: hidden") for line in dropped), dropped)

    def test_long_title_is_dropped(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        src = Path(tmp.name) / "src"
        src.mkdir()
        (src / "pack-9.md").write_text(SAMPLE.replace("Event Vendor List Sheet (Sample, Pay What You Want) — 51 chars",
                                                      "X" * 80), encoding="utf-8")
        imported, dropped = importer.import_samples(src, Path(tmp.name) / "out.json", frozenset())
        self.assertEqual(imported, 0)
        self.assertTrue(any("over 70" in line for line in dropped), dropped)


class FitToTheSampleFiles(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = tmp.name
        self.store = Path(self.tmp) / "samples.json"
        self.store.write_text(json.dumps({"pack-35": {
            "title": "Event Vendor List Sheet (Sample, Pay What You Want)",
            "description": "A one-tab list to track event vendors, quotes and contacts.\n"
                           "Five sample rows show how to fill each column.\n"
                           "A sample from the event budget tracker."}}), encoding="utf-8")

    def test_matching_paid_link_gets_the_cowork_text(self):
        folder = sample_folder(self.tmp)
        picked = cowork_samples.fit_for("https://ex.gumroad.com/l/pack-35", folder, self.store)
        self.assertIsNotNone(picked)
        self.assertEqual(picked[0], "Event Vendor List Sheet (Sample, Pay What You Want)")
        self.assertIn("one-tab list", picked[1])

    def test_a_claim_the_sample_files_do_not_back_keeps_the_robot_text(self):
        data = json.loads(self.store.read_text(encoding="utf-8"))
        data["pack-35"]["description"] = "Seven fully editable templates, a printable PDF and a Slides copy."
        self.store.write_text(json.dumps(data), encoding="utf-8")
        folder = sample_folder(self.tmp)
        self.assertIsNone(cowork_samples.fit_for("https://ex.gumroad.com/l/pack-35", folder, self.store))

    def test_no_cowork_text_for_this_link_means_no_change(self):
        folder = sample_folder(self.tmp)
        self.assertIsNone(cowork_samples.fit_for("https://ex.gumroad.com/l/pack-99", folder, self.store))
        self.assertIsNone(cowork_samples.fit_for("", folder, self.store))


if __name__ == "__main__":
    unittest.main()
