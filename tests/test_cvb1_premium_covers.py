"""CVB-1: premium cover family (stack / tablet / spread): cover 1280x720, thumbnail 600x600 and pin
1000x1500 from ONE source; title <= 6 words; every text fits its canvas; the fact chip matches the files.

Packs are really built in a temp folder (product_builder + the mockups fixture replies, and the digital
planner builder). Needs Pillow + poppler like the listing images; drawing tests are skipped without them.
"""
from __future__ import annotations

import test_cache  # a pack another test already built is only copied
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

import premium_covers as pc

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
    _ROOT = tempfile.mkdtemp(prefix="cvb1_")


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


def digital_planner():
    if "digital" not in _BUILT:
        import builder_digital_planner
        out = Path(_ROOT) / "built" / "digital"
        out.mkdir(parents=True)
        builder_digital_planner.build({"name": "Calm Digital Planner 2027", "title": "Calm Digital Planner 2027",
                                       "short_name": "calm"}, out)
        (out / "README.md").write_text("# Calm Digital Planner 2027\n", encoding="utf-8")
        _BUILT["digital"] = out
    return _BUILT["digital"]


class WordTests(unittest.TestCase):
    def test_short_title_has_at_most_six_words(self):
        self.assertEqual(pc.short_title("ADHD Daily Planner: Undated Printable Pages for Busy Brains"),
                         "ADHD Daily Planner")
        long = "The Ultimate Complete Printable Freelance Client Budget Tracker Template Bundle for Designers"
        short = pc.short_title(long)
        self.assertLessEqual(len(short.split()), 6)
        self.assertNotIn(short.split()[-1].lower(), {"for", "and", "with", "the"})
        self.assertIn("Freelance", short)
        self.assertEqual(pc.short_title("Budget for Google Sheets"), "Budget")   # never another company brand
        self.assertEqual(pc.short_title(""), "Digital template")

    def test_buyer_line_comes_from_the_listing(self):
        tmp = Path(tempfile.mkdtemp(dir=_ROOT))
        (tmp / "listing.md").write_text("# X\n\n**Buyer:** busy parents  \n", encoding="utf-8")
        self.assertEqual(pc.buyer_line(tmp), "Made for busy parents")
        (tmp / "listing.md").write_text("# X\n\nNo buyer named.\n", encoding="utf-8")
        self.assertEqual(pc.buyer_line(tmp), "")

    def test_fact_chip_uses_only_proven_facts(self):
        self.assertEqual(pc.fact_chip({"kind": "pdf", "sizes": ["A4", "Letter"], "pages": 25, "pdf_path": None}),
                         "A4 + Letter · 25 pages · printable")
        self.assertEqual(pc.fact_chip({"kind": "pdf", "sizes": ["planner_dark"], "pages": 9, "pdf_path": None}),
                         "9 pages · printable")
        self.assertEqual(pc.fact_chip({"kind": "sheets", "sheet_count": 3}), "3 sheets · .xlsx · digital")
        self.assertEqual(pc.fact_chip({"kind": "resume", "docx": ["a", "b"], "xlsx": ["t"]}),
                         "2 editable .docx · tracker sheet · digital")


@unittest.skipUnless(READY, "needs Pillow + poppler")
class DrawingTests(unittest.TestCase):
    def check_set(self, folder, style):
        src, images = pc.make_set(folder)
        self.assertEqual(src["style"], style)
        self.assertLessEqual(len(src["title"].split()), pc.MAX_TITLE_WORDS)
        for kind, (im, boxes) in images.items():
            self.assertEqual(im.size, pc.SIZES[kind])
            w, h = im.size
            for name, (x0, y0, x1, y1) in boxes:
                self.assertGreaterEqual(x0, 0, (kind, name))
                self.assertGreaterEqual(y0, 0, (kind, name))
                self.assertLessEqual(x1, w, (kind, name))
                self.assertLessEqual(y1, h, (kind, name))
            kinds = [b[0] for b in boxes]
            self.assertIn("title", kinds)
            self.assertIn("chip", kinds)
        return src

    def test_printable_planner_is_a_paper_stack_with_true_facts(self):
        import truth_check
        folder = build("ADHD Planners Agent", 801)
        src = self.check_set(folder, "stack")
        facts = truth_check.facts(str(folder))
        self.assertEqual(src["chip"], f"A4 + Letter · {facts['pages']} pages · printable")
        self.assertEqual(src["buyer"], "Made for busy adults")
        self.assertLessEqual(len(src["pages"]), 3)
        self.assertTrue(all(p.get("number") for p in src["pages"]))     # every picture is a real PDF page

    def test_sheets_are_a_spread(self):
        folder = build("Budget Sheets Agent", 802)
        src = self.check_set(folder, "spread")
        import truth_check
        self.assertEqual(src["chip"], f"{len(truth_check.facts(str(folder))['sheets'])} sheets · .xlsx · digital")

    def test_digital_planner_is_in_a_tablet(self):
        folder = digital_planner()
        src = self.check_set(folder, "tablet")
        self.assertIn("digital + printable", src["chip"])
        self.assertTrue(src["label"].startswith("DIGITAL PLANNER"))

    def test_write_set_keeps_the_live_cover(self):
        folder = Path(tempfile.mkdtemp(dir=_ROOT)) / "pack"
        shutil.copytree(build("ADHD Planners Agent", 801), folder)
        before = (folder / "cover.png").read_bytes()
        paths = pc.write_set(folder)
        self.assertEqual((folder / "cover.png").read_bytes(), before)
        self.assertEqual(sorted(Path(p).name for p in paths.values()), sorted(pc.FILES.values()))
        for kind, path in paths.items():
            with Image.open(path) as im:
                self.assertEqual(im.size, pc.SIZES[kind])
        facts = (folder / "premium" / "FACTS.txt").read_text(encoding="utf-8")
        self.assertIn("Chip: A4 + Letter", facts)


if __name__ == "__main__":
    unittest.main()
