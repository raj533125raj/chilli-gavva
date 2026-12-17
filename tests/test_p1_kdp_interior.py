"""P1-G-1: private KDP paperback interiors (6x9, 8.5x11) follow KDP's public margin rules. Temp folders only."""
import json
import re
import tempfile
import unittest
from pathlib import Path

import builder_digital_planner as bdp
import kdp_interior as kdp


class Rules(unittest.TestCase):
    def test_gutter_table_from_kdp_help(self):
        cases = {24: .375, 150: .375, 151: .5, 300: .5, 301: .625, 500: .625, 501: .75, 700: .75, 701: .875, 828: .875}
        for pages, want in cases.items():
            self.assertEqual(kdp.gutter_min(pages), want, pages)
        for bad in (23, 829):
            with self.assertRaises(ValueError):
                kdp.gutter_min(bad)

    def test_used_margins_never_below_kdp_minimums(self):
        for pages in (24, 151, 301, 501, 701):
            m = kdp.margins(pages)
            self.assertGreater(m["gutter"], kdp.gutter_min(pages))
            for side in ("outside", "top", "bottom"):
                self.assertGreater(m[side], kdp.OUTER_MIN_IN)

    def test_mirrored_live_area(self):
        m = {"gutter": 1.0, "outside": .5, "top": .5, "bottom": .5}
        right_page, left_page = kdp.safe_box(1, "6x9", m), kdp.safe_box(2, "6x9", m)
        self.assertEqual(right_page[0], 72.0)          # odd page: gutter on the left
        self.assertEqual(left_page[2], 432.0 - 72.0)   # even page: gutter on the right


class Builds(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.temp.name) / "private-kdp"
        cls.folders = {(kind, trim): kdp.build(kind, trim, cls.root) for kind in kdp.KINDS for trim in kdp.TRIMS}

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_every_interior_passes_the_kdp_check(self):
        for (kind, trim), folder in self.folders.items():
            pdf = folder / "interior.pdf"
            self.assertEqual(kdp.check(pdf, trim), [], (kind, trim))
            data = pdf.read_bytes()
            w, h = (v * 72 for v in kdp.TRIMS[trim])
            sizes = set(re.findall(rb"/MediaBox \[0 0 ([\d.]+) ([\d.]+)\]", data))
            self.assertEqual({(float(a), float(b)) for a, b in sizes}, {(w, h)}, trim)
            self.assertIn(b"/FontFile2", data)
            self.assertNotIn(b"/Link", data)             # print: no links

    def test_facts_page_count_and_private(self):
        for (kind, trim), folder in self.folders.items():
            facts = json.loads((folder / "KDP_FACTS.json").read_text(encoding="utf-8"))
            self.assertGreaterEqual(facts["page_count"], kdp.MIN_PAGES)
            self.assertLessEqual(facts["page_count"], kdp.MAX_PAGES[trim])
            self.assertEqual(facts["page_count"] % 2, 0)
            self.assertFalse(facts["bleed"])
            self.assertTrue(facts["private"])
            self.assertEqual(facts["rules_source"], kdp.RULES_URL)
            self.assertEqual(sorted(p.name for p in folder.iterdir()), ["KDP_FACTS.json", "interior.pdf"])

    def test_no_year_no_money_words(self):
        import truth_check
        for (kind, trim), folder in self.folders.items():
            text = " ".join(t for page in truth_check._pdf_pages(str(folder / "interior.pdf"))
                            for *_, t in page["items"])
            # Q1-G-1 reason: habit_tracker_2027 is a dated book (must print 2027; test_q1_kdp_round2 checks its dates).
            years = set(re.findall(r"\b20\d{2}\b", text))
            self.assertEqual(years, {"2027"} if kind == "habit_tracker_2027" else set(), kind)
            self.assertNotRegex(text, r"[$€£₹]|\bprice\b")

    def test_rebuild_replaces_cleanly(self):
        folder = kdp.build("habit_tracker", "6x9", self.root)
        self.assertEqual(folder, self.folders[("habit_tracker", "6x9")])
        self.assertEqual([p.name for p in self.root.iterdir() if p.name.startswith(".kdp-")], [])


class Refusals(unittest.TestCase):
    def test_never_inside_an_upload_folder(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):
                kdp.build("habit_tracker", "6x9", Path(temp) / "upload" / "x")
            self.assertFalse((Path(temp) / "upload").exists())

    def test_unknown_trim_or_kind(self):
        with tempfile.TemporaryDirectory() as temp:
            for kind, trim in (("habit_tracker", "5x8"), ("recipe_book", "6x9")):
                with self.assertRaises(ValueError):
                    kdp.build(kind, trim, temp)

    def test_check_flags_text_in_the_margin_and_too_few_pages(self):
        with tempfile.TemporaryDirectory() as temp:
            pages = []
            for n in range(24):
                p = bdp.Page(f"p{n}", kdp.INK)
                p.text(100, 300, "inside", 10)
                pages.append(p)
            pages[4].text(4, 300, "edge", 10)                   # 4 pt from the edge: inside KDP's margin
            path = Path(temp) / "bad.pdf"
            with bdp.page_size((432.0, 648.0)):
                bdp.write_pdf(path, pages, "bad")
            problems = kdp.check(path, "6x9")
            self.assertTrue(any("page 5" in p for p in problems), problems)
            with bdp.page_size((432.0, 648.0)):
                bdp.write_pdf(path, pages[:10], "short")
            self.assertTrue(any("outside 24" in p for p in kdp.check(path, "6x9")))
            self.assertTrue(kdp.check(path, "8.5x11"))          # wrong trim is flagged too


if __name__ == "__main__":
    unittest.main()
