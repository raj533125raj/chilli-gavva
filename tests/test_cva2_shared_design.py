"""CVA-2: the worst design problems found by design_check are fixed in the SHARED PDF writer and themes,
so every pack improves together: readable text colours (WCAG AA), no printed label under 7pt, a ruled
Notes area instead of a half-blank page, the footer on every inside page, and a cover whose title sits
inside its colour band.
"""
from __future__ import annotations

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import design_check
import pdf_design
import truth_check


def page_items(path):
    return truth_check._pdf_pages(str(path))


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="cva2_"))
        self.addCleanup(shutil.rmtree, self.tmp, True)


class ColourTests(Base):
    def test_readable_darkens_pale_text_and_keeps_good_colours(self):
        pale = "#b4bec3"
        fixed = pdf_design.readable(pale, (1, 1, 1), 10)
        self.assertGreaterEqual(pdf_design.contrast(fixed, (1, 1, 1)), 4.5)
        self.assertEqual(pdf_design.readable("#1f2933", (1, 1, 1), 10), "#1f2933")
        # large text needs 3.0 only
        big = pdf_design.readable("#8a9aa0", (1, 1, 1), 20)
        self.assertGreaterEqual(pdf_design.contrast(big, (1, 1, 1)), 3.0)
        # light text on a dark fill is moved toward white
        on_dark = pdf_design.readable("#6c8a97", pdf_design._rgb("#1b1f24"), 10)
        self.assertGreaterEqual(pdf_design.contrast(on_dark, "#1b1f24"), 4.5)

    def test_pdf_text_uses_the_fill_under_it(self):
        pdf = pdf_design.Pdf("A4", footer="Test pack · A4")
        pdf.new_page()
        pdf.text(42, 780, "Title", 26, bold=True)
        pdf.fill(40, 600, 500, 100, "#dce8ee")
        pdf.text(54, 650, "Pale words on a pale box", 10, color="#9fb3bd")
        pdf.text(54, 620, "31", 9, color="#c9d3d6")          # a faded next-month day number stays faded
        path = self.tmp / "t-A4.pdf"
        pdf.save(str(path), title="t")
        colours = design_check.text_contrast(str(path))[0]
        words = [r for s, t, r in colours if t.startswith("Pale")][0]
        self.assertGreaterEqual(words, 4.5)
        day = [r for s, t, r in colours if t == "31"][0]
        self.assertLess(day, 4.5)
        self.assertIsNone(design_check.contrast_problem(colours))

    def test_short_labels_are_never_under_7pt(self):
        self.assertEqual(pdf_design.label_size("S", 5.2), 7.0)
        self.assertEqual(pdf_design.label_size("31", 6.5), 7.0)
        self.assertEqual(pdf_design.label_size("A longer caption", 6.5), 6.5)
        self.assertEqual(pdf_design.label_size("Mon", 9), 9)


class PageTests(Base):
    def build(self, pages, **kw):
        pdf = pdf_design.Pdf("A4", footer="Test pack · A4 · for personal use")
        for k, v in kw.items():
            setattr(pdf, k, v)
        for draw in pages:
            pdf.new_page()
            draw(pdf)
        path = self.tmp / "p-A4.pdf"
        pdf.save(str(path), title="t")
        return page_items(path)

    @staticmethod
    def top_only(pdf):
        pdf.text(42, 780, "Start Here", 20, bold=True)
        for i in range(4):
            pdf.text(42, 720 - 30 * i, f"Field {i + 1}", 11)
            pdf.line(200, 718 - 30 * i, 550, 718 - 30 * i)

    @staticmethod
    def full(pdf):
        pdf.text(42, 780, "Log", 20, bold=True)
        y = 740
        while y > 80:
            pdf.line(42, y, 550, y)
            y -= 20

    def test_half_blank_page_gets_a_ruled_notes_area(self):
        pages = self.build([self.top_only, self.top_only, self.full])
        texts = [[t for *_, t in p["items"]] for p in pages]
        self.assertNotIn("Notes", texts[0])                     # the cover page is left as designed
        self.assertIn("Notes", texts[1])
        self.assertNotIn("Notes", texts[2])                     # a full page needs nothing
        self.assertLess(pages[1]["low"], 80)                    # the lines reach down to the footer
        notes = [(f, s) for f, s, x, y, t in pages[1]["items"] if t == "Notes"][0]
        self.assertLess(notes[1], 10.5)                         # not a heading: the contents list is unchanged

    def test_notes_fill_a_middle_gap_too(self):
        def gap(pdf):
            self.top_only(pdf)
            pdf.text(42, 70, "Mark each item when it is done.", 9)
        pages = self.build([self.top_only, gap])
        self.assertIn("Notes", [t for *_, t in pages[1]["items"]])

    def test_auto_notes_can_be_switched_off(self):
        pages = self.build([self.top_only, self.top_only], auto_notes=False)
        self.assertNotIn("Notes", [t for *_, t in pages[1]["items"]])

    def test_footer_can_skip_a_framed_cover(self):
        pages = self.build([self.full, self.full, self.full], footer_from=2)
        footers = [[t for f, s, x, y, t in p["items"] if y < 50] for p in pages]
        self.assertEqual(footers[0], [])
        self.assertIn("Page 2 of 3", footers[1])
        self.assertIn("Page 3 of 3", footers[2])

    def test_simple_cover_keeps_the_title_inside_its_band(self):
        colors = {"ink": "#23343d", "accent": "#287d78", "muted": "#66777d", "line": "#b9cbd0", "soft": "#edf6f5"}
        pdf = pdf_design.Pdf("A4")
        pdf.new_page()
        title = "A Long Small Business Order and Inventory Log for Busy Weeks"
        pdf_design.simple_cover(pdf, title, "My Home Business", ["Order form", "Inventory"], colors)
        band = pdf._fills[0][0]
        path = self.tmp / "c-A4.pdf"
        pdf.save(str(path))
        items = page_items(path)[0]["items"]
        title_items = [(s, y) for f, s, x, y, t in items if f == "F2" and s >= 18]
        self.assertTrue(title_items)
        for size, y in title_items:
            self.assertGreater(y, band[1])
            self.assertLess(y + size * 0.75, band[3])
        texts = [t for *_, t in items]
        self.assertIn("WHAT'S INSIDE", texts)
        self.assertIn("Inventory", texts)
        sub = [y for f, s, x, y, t in items if t == "My Home Business"][0]
        self.assertGreater(sub, band[1])


class BuilderTests(Base):
    def test_kids_pack_improved(self):
        import builder_kids
        builder_kids.build({"name": "Kids chores", "title": "Kids chores", "short_name": "kids"}, self.tmp)
        pdfs = sorted(self.tmp.glob("*a4.pdf"))
        self.assertTrue(pdfs)
        pages = page_items(pdfs[0])
        cover = [t for *_, t in pages[0]["items"]]
        self.assertIn("WHAT'S INSIDE", cover)
        self.assertIn("Notes", [t for *_, t in pages[1]["items"]])
        for colours in design_check.text_contrast(str(pdfs[0])):
            self.assertIsNone(design_check.contrast_problem(colours))

    def test_event_planner_inside_pages_have_the_footer(self):
        import builder_eventplanner
        builder_eventplanner.build({"name": "Party plan", "title": "Party plan", "short_name": "party"}, self.tmp)
        pdf = sorted(self.tmp.glob("*-A4.pdf"))[0]
        pages = page_items(pdf)
        for n, page in enumerate(pages, 1):
            footer = [t for f, s, x, y, t in page["items"] if y < 50]
            # X23 requires page numbers on framed covers as well as inside pages.
            self.assertIn(f"Page {n} of {len(pages)}", footer)
            self.assertIsNone(design_check.contrast_problem(design_check.text_contrast(str(pdf))[n - 1]))

    def test_habit_mini_calendar_is_readable(self):
        import builder_habit
        builder_habit.build({"name": "Habits", "title": "Habits", "short_name": "habits"}, self.tmp)
        pdf = sorted(self.tmp.glob("*a4.pdf"))[0]
        sizes = {s for p in page_items(pdf) for f, s, x, y, t in p["items"] if len(t.strip()) <= 3}
        self.assertGreaterEqual(min(sizes), 7.0)

    def test_digital_planner_buttons_are_readable(self):
        import builder_digital_planner as dp
        self.assertGreaterEqual(pdf_design.contrast(dp.THEMES["light"]["head_ink"], dp.THEMES["light"]["button"]), 4.5)
        self.assertGreaterEqual(pdf_design.contrast(dp.THEMES["dark"]["head_ink"], dp.THEMES["dark"]["button"]), 4.5)


class StreamTests(unittest.TestCase):
    def test_compressed_page_ending_in_return_byte_is_read(self):
        """A FlateDecode page whose bytes end in '\\r' was cut and lost (digital planner 442 of 444 pages)."""
        import zlib
        import truth_check
        n = 0
        while True:
            # The last byte is a sum of all letters: one more "!" moves it, so at most 256 tries reach every value.
            content = f"BT /F1 12 Tf 50 700 Td (Page text {'!' * n}) Tj ET".encode()
            packed = zlib.compress(content)
            if packed.endswith(b"\r"):
                break
            n += 1
        data = (b"%%PDF-1.4\n1 0 obj\n<< /Length %d /Filter /FlateDecode >>\nstream\n" % len(packed)
                + packed + b"\nendstream\nendobj\n").decode("latin-1")
        self.assertEqual(truth_check._content_streams(data), [content.decode()])


if __name__ == "__main__":
    unittest.main()
