"""CVA-1: design score (0-100) + top 3 problems for every ready / live pack, and the evening line.

Packs are really built (product_builder + the mockups fixture replies) in a temp folder. Pixel checks
need Pillow + poppler like the listing images; those tests are skipped without them.
"""
from __future__ import annotations

import test_cache  # a pack another test already built is only copied
import datetime as dt
import os
import shutil
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

import design_check

try:
    import mockups
    from PIL import Image, ImageDraw
    READY = mockups.available()
except Exception:
    READY = False

NOW = dt.datetime(2026, 12, 9, 18, 0, tzinfo=dt.timezone.utc)
_ROOT = None
_BUILT = {}


def setUpModule():
    global _ROOT
    _ROOT = tempfile.mkdtemp(prefix="cva1_")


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


def copy_pack(niche, number):
    target = Path(tempfile.mkdtemp(prefix="pack_", dir=_ROOT)) / build(niche, number).name
    shutil.copytree(build(niche, number), target)
    return target


def write_pdf(path, pages):
    """A small PDF in our builder's own text syntax: pages = [[content lines]]."""
    objs, kids = [], []
    n_pages = len(pages)
    # 1 catalog, 2 pages, then (page, content) pairs
    body = []
    for i, lines in enumerate(pages):
        page_id, content_id = 3 + 2 * i, 4 + 2 * i
        kids.append(f"{page_id} 0 R")
        stream = "\n".join(lines)
        body.append((page_id, f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595.3 841.9] /Contents {content_id} 0 R >>"))
        body.append((content_id, f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream"))
    objs = [(1, "<< /Type /Catalog /Pages 2 0 R >>"),
            (2, f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {n_pages} >>")] + body
    out = "%PDF-1.4\n" + "".join(f"{i} 0 obj\n{o}\nendobj\n" for i, o in objs) + "trailer\n<< /Root 1 0 R >>\n%%EOF\n"
    Path(path).write_bytes(out.encode("latin-1"))


def text(font, size, x, y, words, colour="0.1 0.1 0.1"):
    return [f"{colour} rg", f"BT /{font} {size} Tf {x} {y} Td ({words}) Tj ET", "0 g"]


class TextCheckTests(unittest.TestCase):
    def test_clean_page_has_no_problems(self):
        items = [("F2", 26, 42, 786, "How to use"), ("F1", 10.5, 42, 700, "Open it."),
                 ("F1", 8, 42, 30, "Pack - A4 - for personal use")]
        self.assertEqual(design_check.text_problems(items, 595.3, 841.9, 2), {})

    def test_overflow_tiny_align_footer_title(self):
        items = [("F2", 12, 42, 700, "STEPS"), ("F2", 12, 44.5, 600, "TIPS"),
                 ("F1", 10, 400, 500, "This sentence is far too long for the paper and runs off it"),
                 ("F1", 5.5, 42, 400, "tiny note")]
        found = design_check.text_problems(items, 595.3, 841.9, 3)
        self.assertEqual(set(found), {"overflow", "tiny", "align", "footer", "title"})
        self.assertIn("This sentence", found["overflow"])
        self.assertEqual(found["tiny"], "5.5pt")

    def test_first_page_needs_no_footer_or_title(self):
        items = [("F1", 10, 42, 700, "Cover words")]
        self.assertEqual(design_check.text_problems(items, 595.3, 841.9, 1, first=True), {})

    def test_score_and_top_three_lines(self):
        found = {"overflow": [3, 4], "tiny": [5], "empty": [2, 3, 4, 5], "align": [6], "promise": []}
        score, lines = design_check.score_problems(found, 6)
        self.assertEqual(score, 100 - 16 - 4 - 24 - 2)
        self.assertEqual(len(lines), 3)
        self.assertTrue(lines[0].startswith("page lo 40%"))          # the most costly problem first
        self.assertIn("pages 3, 4", lines[1])


class PdfFileTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="cva1pdf_", dir=_ROOT))

    def test_pale_text_on_its_box_and_promise_mismatch(self):
        page = (["1 1 1 rg 0 0 595.3 841.9 re f 0 g"] + text("F2", 26, 42, 786, "Budget")
                + ["0.95 0.95 0.95 rg 40 600 m 550 600 l 550 700 l 40 700 l h f 0 g"]
                + text("F1", 10, 54, 650, "Pale words on a pale box", "0.8 0.8 0.8")
                + text("F1", 10, 54, 620, "Dark words", "0.1 0.1 0.1")
                + text("F1", 8, 42, 30, "Budget - A4"))
        write_pdf(self.tmp / "budget-A4.pdf", [page, page])
        (self.tmp / "listing.md").write_text("# Budget\n\n40 printable pages for your month.\n", encoding="utf-8")
        colours = design_check.text_contrast(str(self.tmp / "budget-A4.pdf"))
        self.assertEqual(len(colours), 2)
        weak = design_check.contrast_problem(colours[0])
        self.assertIn("Pale words", weak)
        self.assertIsNone(design_check.contrast_problem([c for c in colours[0] if "Pale" not in c[1]]))
        with mock.patch.object(design_check, "_renderer", return_value=None):
            result = design_check.check_folder(self.tmp)
        self.assertEqual(result["checked"], "text")
        self.assertEqual(result["pages"], 2)
        self.assertIn("promise", result["details"])
        self.assertIn("contrast", result["details"])
        self.assertTrue(result["problems"][0].startswith("listing lo 40 pages ani undi, PDF lo 2 pages"))
        self.assertLess(result["score"], 60)

    def test_faded_calendar_day_numbers_are_allowed(self):
        items = [(9, "31", 1.8), (9, "Notes", 9.0)]
        self.assertIsNone(design_check.contrast_problem(items))
        self.assertIsNotNone(design_check.contrast_problem([(9, "Notes", 2.0)]))

    def test_promised_pages_reads_the_listing(self):
        (self.tmp / "listing.txt").write_text("Title: X\n12 pages + 1 How to use page\n", encoding="utf-8")
        self.assertEqual(design_check.promised_pages(self.tmp), 12)
        self.assertIsNone(design_check.promised_pages(self.tmp / "nothing"))


@unittest.skipUnless(READY, "needs Pillow + poppler")
class PixelTests(unittest.TestCase):
    def page(self):
        return Image.new("RGB", (425, 600), (250, 250, 250))

    def test_half_blank_page_is_empty(self):
        im = self.page()
        d = ImageDraw.Draw(im)
        d.rectangle((30, 30, 395, 40), fill=(20, 20, 20))
        for y in range(50, 260, 12):
            d.line((30, y, 395, y), fill=(120, 120, 120))
        d.rectangle((30, 560, 395, 566), fill=(20, 20, 20))      # footer far below: the middle is blank
        facts = design_check.pixel_facts(im)
        self.assertGreater(facts["empty"], 0.40)
        self.assertIn("empty", design_check.pixel_problems(facts))

    def test_ruled_writing_space_is_not_empty(self):
        im = self.page()
        d = ImageDraw.Draw(im)
        for y in range(30, 570, 14):
            d.line((30, y, 395, y), fill=(150, 150, 150))
        facts = design_check.pixel_facts(im)
        self.assertLess(facts["empty"], 0.10)
        self.assertEqual(design_check.pixel_problems(facts, balance=True, ink=False), {})

    def test_full_bleed_band_is_design_but_edge_text_is_cramped(self):
        im = self.page()
        d = ImageDraw.Draw(im)
        d.rectangle((0, 0, 424, 50), fill=(0, 90, 110))           # header band across the whole width
        d.text((300, 15), "Title", fill=(255, 255, 255))
        for y in range(70, 570, 14):
            d.line((30, y, 395, y), fill=(150, 150, 150))
        self.assertNotIn("margin", design_check.pixel_problems(design_check.pixel_facts(im), balance=True))
        d.rectangle((0, 300, 200, 310), fill=(20, 20, 20))        # content touching the left edge
        self.assertIn("margin", design_check.pixel_problems(design_check.pixel_facts(im), balance=True))

    def test_light_ink_is_low_contrast(self):
        im = self.page()
        d = ImageDraw.Draw(im)
        for y in range(30, 570, 14):
            d.rectangle((30, y, 395, y + 3), fill=(205, 205, 205))
        facts = design_check.pixel_facts(im)
        self.assertLess(facts["contrast"], 4.5)
        self.assertIn("contrast", design_check.pixel_problems(facts))
        self.assertNotIn("contrast", design_check.pixel_problems(facts, ink=False))

    def test_real_built_packs_score(self):
        for niche, number in (("ADHD Planners Agent", 702), ("Budget Sheets Agent", 701),
                              ("2027 Planners Agent", 703)):
            result = design_check.check_folder(build(niche, number))
            self.assertEqual(result["checked"], "full")
            self.assertTrue(0 <= result["score"] <= 100)
            self.assertLessEqual(len(result["problems"]), 3)
            self.assertGreater(result["pages"], 0)
        adhd = design_check.check_folder(build("ADHD Planners Agent", 702))
        self.assertGreaterEqual(adhd["score"], 80, adhd)


class AllPacksTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="cva1all_", dir=_ROOT))
        self.db = str(self.tmp / "robot.db")
        self.products = self.tmp / "products"
        upload = self.products / "upload"
        # a ready upload pack (product.zip + listing.txt) and a built live pack
        page = text("F2", 26, 42, 786, "Plan") + text("F1", 10, 42, 700, "Write here") + text("F1", 8, 42, 30, "Plan - A4")
        src = self.tmp / "src"
        src.mkdir()
        write_pdf(src / "plan-A4.pdf", [page, page, page])
        folder = upload / "21-plan"
        folder.mkdir(parents=True)
        with zipfile.ZipFile(folder / "product.zip", "w") as z:
            z.write(src / "plan-A4.pdf", "plan/plan-A4.pdf")
        (folder / "listing.txt").write_text("Title: Plan pages\n3 printable pages\n", encoding="utf-8")
        live = self.products / "22-live"
        live.mkdir(parents=True)
        write_pdf(live / "live-A4.pdf", [page])
        (live / "listing.md").write_text("# Live pack\n\n30 pages inside.\n", encoding="utf-8")
        (live / "build-format.json").write_text("{}", encoding="utf-8")
        import tg_listed
        with tg_listed._connect(self.db) as conn:
            conn.execute("INSERT INTO listed_packs VALUES (22, 'https://example.gumroad.com/l/x', '2026-12-01')")

    def test_daily_scores_live_and_ready_packs_once(self):
        with mock.patch.object(design_check, "_renderer", return_value=None):
            results = design_check.daily(self.db, self.products, NOW)
            self.assertEqual([r["aid"] for r in results], [22, 21])          # worst first
            self.assertTrue(results[0]["live"])
            self.assertIn("listing lo 30 pages", results[0]["problems"][0])
            self.assertIsNone(design_check.daily(self.db, self.products, NOW))  # once a day
        line = design_check.evening_line(self.db, NOW)
        self.assertTrue(line.startswith("Design: 2 packs avg "), line)
        self.assertIn("worst #22", line)
        self.assertLessEqual(len(line), 120)
        self.assertEqual(design_check.evening_line(self.db, NOW + dt.timedelta(days=5)), "")
        # the pack files were only read
        self.assertTrue((self.products / "upload" / "21-plan" / "product.zip").is_file())
        self.assertEqual(sorted(p.name for p in (self.products / "22-live").iterdir()),
                         ["build-format.json", "listing.md", "live-A4.pdf"])

    def test_evening_card_shows_the_design_line(self):
        import message_diet
        with mock.patch.object(design_check, "_renderer", return_value=None):
            design_check.check_all(self.db, self.products, NOW)
        text = message_diet.card("evening", self.db, NOW)
        self.assertIn("Design: 2 packs avg", text)
        self.assertLessEqual(len(text.splitlines()), 5)

    def test_no_scores_no_line(self):
        self.assertEqual(design_check.evening_line(self.db, NOW), "")


if __name__ == "__main__":
    unittest.main()
