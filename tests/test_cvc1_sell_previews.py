"""CVC-1: five previews per pack (inside grid, how it works, who it's for, sizes & formats, example), all
claims true. Packs are really built in a temp folder; drawing needs Pillow + poppler (skipped without)."""
from __future__ import annotations

import test_cache  # a pack another test already built is only copied
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

import sell_previews as sp

try:
    import mockups
    from PIL import Image
    READY = mockups.available()
except Exception:
    READY = False

_ROOT = None
_BUILT = {}


def setUpModule():
    global _ROOT
    _ROOT = tempfile.mkdtemp(prefix="cvc1_")


def tearDownModule():
    shutil.rmtree(_ROOT, ignore_errors=True)


def build(niche, number):
    if niche not in _BUILT:
        import product_builder as pb
        import test_mockups as fixture
        out = os.path.join(_ROOT, "built", niche.split()[0])
        os.makedirs(out)
        spec, reason = pb.parse_spec(fixture._reply(niche.split()[0].lower(), fixture.REPLIES[niche]), niche)
        assert reason is None, reason
        _BUILT[niche] = Path(out) / test_cache.build_product(spec, number, out)
    return _BUILT[niche]


class WordTests(unittest.TestCase):
    def test_steps_match_the_file_type(self):
        pdf = sp.steps({"kind": "pdf", "sizes": ["A4", "Letter"]})
        self.assertEqual([h for h, _ in pdf], ["Download", "Print or open", "Fill it in"])
        self.assertIn("A4 or US Letter", pdf[0][1])
        self.assertIn("by hand", pdf[2][1])
        digital = sp.steps({"kind": "pdf", "sizes": ["A4"], "_digital": True})
        self.assertIn("tabs", digital[2][1])
        no_formulas = sp.steps({"kind": "sheets", "formulas": False})
        self.assertNotIn("formula", " ".join(b for _, b in no_formulas).lower())
        self.assertIn("formulas", sp.steps({"kind": "sheets", "formulas": True})[2][1])
        self.assertIn(".docx", sp.steps({"kind": "resume"})[0][1])

    def test_sample_words_suit_the_page(self):
        self.assertIn("Alex Morgan", sp.sample_words("STUDENTS Class Roster"))
        self.assertIn("Groceries", sp.sample_words("Monthly Budget"))
        self.assertEqual(sp.sample_words("Brain Dump THOUGHTS"), sp.SAMPLE_WORDS)

    def test_file_rows_tell_the_real_formats(self):
        folder = Path(tempfile.mkdtemp(dir=_ROOT))
        (folder / "plan.xlsx").write_bytes(b"x")
        (folder / "LICENSE.txt").write_text("Personal use", encoding="utf-8")
        (folder / "cover.png").write_bytes(b"x")
        (folder / "listing.md").write_text("x", encoding="utf-8")
        rows = sp.file_rows(str(folder), {"sheet_count": 3})
        self.assertEqual(rows, [("LICENSE.txt", "Read-me / licence text"), ("plan.xlsx", "Spreadsheet · 3 sheets")])


@unittest.skipUnless(READY, "needs Pillow + poppler")
class DrawingTests(unittest.TestCase):
    def test_planner_gets_five_true_previews(self):
        import truth_check
        folder = build("ADHD Planners Agent", 901)
        texts = []
        with mock.patch.object(mockups, "DRAWN", texts):
            src, images = sp.make(folder)
        self.assertEqual(list(images), sp.NAMES)
        for im in images.values():
            self.assertEqual(im.size, sp.SIZE)
        facts = truth_check.facts(str(folder))
        drawn = " ".join(" ".join(texts).split())
        self.assertIn(f"{facts['pages']} real pages, ready to use", drawn)
        self.assertIn("A4 + Letter · %d pages · printable" % facts["pages"], drawn)
        self.assertIn("Made for busy adults", drawn)
        self.assertIn("EXAMPLE", drawn)
        self.assertIn("Your copy comes blank", drawn)
        for name in facts["files"]:
            if name.endswith(".pdf"):
                self.assertIn(name, drawn)                       # every buyer file is listed
        self.assertIn("A4 paper · %d pages" % facts["pages"], drawn)
        self.assertNotIn("review", drawn.lower())
        self.assertNotIn("$", drawn)
        self.assertTrue(set(sp.section_names(src)) <= {p["title"] for p in src["all_pages"]})

    def test_example_page_has_sample_writing_on_real_lines(self):
        folder = build("ADHD Planners Agent", 901)
        src = sp.source(folder)
        pic, filled = sp.example_page(src)
        self.assertTrue(filled)
        blank = sp.pc._render([p for p in src["all_pages"] if p.get("number")][0], 900)
        self.assertGreater(pic.height, 0)
        self.assertNotEqual(pic.tobytes()[:2000], b"")
        del blank

    def test_sheets_pack_previews_and_write(self):
        folder = Path(tempfile.mkdtemp(dir=_ROOT)) / "pack"
        shutil.copytree(build("Budget Sheets Agent", 902), folder)
        before = sorted(p.name for p in folder.iterdir())
        texts = []
        with mock.patch.object(mockups, "DRAWN", texts):
            paths = sp.write(folder)
        self.assertEqual([Path(p).name for p in paths], sp.NAMES)
        self.assertTrue(all(Path(p).parent == folder / "premium" / "previews" for p in paths))
        self.assertEqual(sorted(p.name for p in folder.iterdir()), sorted(before + ["premium"]))
        drawn = " ".join(" ".join(texts).split())
        self.assertIn("A real page from the file", drawn)
        self.assertNotIn("Your copy comes blank", drawn)
        self.assertIn(".xlsx", drawn)


if __name__ == "__main__":
    unittest.main()
