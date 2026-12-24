"""U1-B-1: every KDP rule of kdp_rules is broken once on purpose and must be found; a clean book passes."""
import json
import tempfile
import unittest
from pathlib import Path

try:
    import PIL  # noqa: F401
    import kdp_pdf
    import kdp_rules as rules
except ImportError:
    PIL = None

TRIM, PAGES = "6x9", 120


def cover(pages=PAGES, trim=TRIM, spine=True, back="#f4ead8"):
    w, h = (v * 72 for v in rules.cover_in(trim, pages))
    c = kdp_pdf.Canvas(w, h)
    part = rules.cover_parts(trim, pages)
    c.fill(0, 0, w, h, back)
    c.text(part["front"][0] + 40, 400, "Test Log", 40, True)
    c.text(part["back"][0] + 40, 400, "What is inside", 14)
    if spine:
        s = part["spine"]
        c.text((s[0] + s[2]) / 2 - 2, 500, "Test Log", 8, True, angle=-90)
    return c, part


def inside(count=24, trim=TRIM):
    w, h = (v * 72 for v in rules.TRIMS[trim])
    out = []
    for n in range(count):
        c = kdp_pdf.Canvas(w, h)
        c.text(100, 300, f"Page {n}", 12)
        c.line(100, 280, 300, 280)
        out.append(c)
    return out


@unittest.skipUnless(PIL, "Pillow needed")
class KdpRules(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def cover_says(self, change=None, words=None, colour=True, pages=PAGES, tell=None, sheets=1, **kw):
        c, part = cover(pages, **kw)
        if change:
            change(c, part)
        path = self.dir / "cover.pdf"
        kdp_pdf.write(path, [c] * sheets, colour=colour)
        bad = rules.check_cover(path, TRIM, tell or pages)
        if words is None:
            self.assertEqual(bad, [])
        else:
            self.assertTrue(any(words in b for b in bad), (words, bad))

    def inside_says(self, change=None, words=None, count=24, colour=False, trim=TRIM):
        pages = inside(count)
        if change:
            change(pages[2])
        path = self.dir / "interior.pdf"
        kdp_pdf.write(path, pages, colour=colour)
        bad = rules.check_inside(path, trim)
        if words is None:
            self.assertEqual(bad, [])
        else:
            self.assertTrue(any(words in b for b in bad), (words, bad))

    def test_numbers_from_the_help_pages(self):
        self.assertAlmostEqual(rules.spine_in(120), 0.27024)
        self.assertAlmostEqual(rules.spine_in(120, "cream"), 0.3)
        w, h = rules.cover_in("8.5x11", 120)
        self.assertAlmostEqual(w, 17.52024)
        self.assertAlmostEqual(h, 11.25)
        self.assertEqual(rules.printing_cost("6x9", 110), 2.30)
        self.assertEqual(rules.printing_cost("6x9", 120), 2.44)
        self.assertEqual(rules.printing_cost("8.5x11", 110), 2.84)
        self.assertEqual(rules.printing_cost("8.5x11", 120), 3.04)
        self.assertEqual(rules.royalty(9.99, "6x9", 120), 3.55)
        self.assertEqual(rules.royalty(9.98, "6x9", 120), 2.55)
        for where, day in rules.SOURCES.values():
            self.assertTrue(where.startswith(rules.HELP) and day.startswith("2026-12-"))

    def test_clean_cover_passes(self):
        self.cover_says()

    def test_cover_each_rule_broken_once(self):
        from PIL import Image
        dot = Image.new("L", (30, 30), 90)
        fine = Image.new("L", (600, 600), 90)
        for change, words in (
                (lambda c, p: c.text(p["front"][2] - 20, 300, "cut", 12), "outside the safe area"),
                (lambda c, p: c.text(p["front"][0] + 40, 300, "tiny", 5), "letters under"),
                (lambda c, p: c.image(p["front"][0] + 40, 100, 144, 144, dot), "DPI"),
                (lambda c, p: c.text(p["barcode"][0] + 20, 60, "in the way", 9), "barcode"),
                (lambda c, p: c.image(p["barcode"][0] + 5, 40, 100, 90, fine), "barcode"),
                (lambda c, p: c.text((p["spine"][0] + p["spine"][2]) / 2 - 5, 500, "Too big", 19, angle=-90), "spine text"),
                (lambda c, p: c.ops.pop(0), "bleed edge")):
            with self.subTest(words):
                self.cover_says(change, words)
        self.cover_says(None, "needs", tell=140)                      # spine of another page count
        self.cover_says(None, "single page", sheets=2)
        self.cover_says(None, "spine text needs", pages=60)
        self.cover_says(None, None, pages=60, spine=False)

    def test_cover_file_tricks(self):
        c, _ = cover()
        path = self.dir / "cover.pdf"
        kdp_pdf.write(path, [c], colour=True)
        good = path.read_bytes()
        path.write_bytes(good.replace(b"/FontFile2", b"/FontFileX"))
        self.assertTrue(any("fonts" in b for b in rules.check_cover(path, TRIM, PAGES)))
        path.write_bytes(good.replace(b"/Type /Page /Parent 2 0 R", b"/Type /Page /Annots [] /Parent 2 0 R"))
        self.assertTrue(any("links or notes" in b for b in rules.check_cover(path, TRIM, PAGES)))
        old, kdp_pdf._stream = kdp_pdf._stream, lambda *a: old(*a) + b"\n1 0 0 rg /X9 sh"
        self.addCleanup(setattr, kdp_pdf, "_stream", old)
        kdp_pdf.write(path, [c], colour=True)
        bad = rules.check_cover(path, TRIM, PAGES)
        self.assertTrue(any("RGB" in b for b in bad) and any("cannot read" in b for b in bad), bad)
        kdp_pdf._stream = old
        path.write_bytes(good + b" " * (rules.MAX_COVER_MB * 1024 * 1024))
        self.assertTrue(any("MB" in b for b in rules.check_cover(path, TRIM, PAGES)))

    def test_inside_each_rule_broken_once(self):
        from PIL import Image
        self.inside_says()
        for change, words in (
                (lambda c: c.ops.clear(), "blank"),
                (lambda c: c.line(5, 200, 300, 200), "outside the safe area"),
                (lambda c: c.text(5, 200, "cut", 9), "margin"),
                (lambda c: c.text(100, 200, "tiny", 5), "letters under"),
                (lambda c: c.image(100, 100, 144, 144, Image.new("L", (30, 30))), "DPI")):
            with self.subTest(words):
                self.inside_says(change, words)
        self.inside_says(None, "odd number", count=25)
        self.inside_says(None, "pages outside", count=22)
        self.inside_says(None, "not 8.5x11", trim="8.5x11")
        self.inside_says(None, "black ink", colour=True)

    def test_words(self):
        good = ("Garden Log", "Beds and Plants", ["garden planner"], "A book with lines.")
        self.assertEqual(rules.check_words(*good), [])
        for i, value, words in ((0, "", "no title"), (1, "x" * 195, "characters"), (1, "A Log for Gardens", "repeated"),
                                (1, "<b>Beds</b>", "HTML"), (1, "Bestseller", "not allowed in the title"),
                                (2, ["kindle"], "not allowed in the keywords"), (3, "It is free.", "not allowed in the description"),
                                (3, "Write to name@example.com", "e-mail"), (3, "See https://example.com", "address"),
                                (2, [str(n) for n in range(8)], "more than 7"), (2, ["a" * 51], "too long")):
            with self.subTest(words=words, value=str(value)[:20]):
                changed = list(good)
                changed[i] = value
                self.assertTrue(any(words in b for b in rules.check_words(*changed)), rules.check_words(*changed))

    def test_book_folder(self):
        c, _ = cover()
        kdp_pdf.write(self.dir / "cover.pdf", [c], colour=True)
        listing = {"trim": TRIM, "pages": PAGES, "title": "Test Log", "subtitle": "", "keywords": [], "description": "Lines.", "low_content": True}
        put = lambda **k: (self.dir / "listing.json").write_text(json.dumps({**listing, **k}))
        put()
        self.assertEqual(rules.check_book(self.dir), ["file missing: interior.pdf"])
        kdp_pdf.write(self.dir / "interior.pdf", inside(PAGES))
        self.assertEqual(rules.check_book(self.dir), [])
        for change, words in (({"pages": 122}, "listing says"), ({"title": "Other Log"}, "title on the front"), ({"low_content": False}, "low-content")):
            put(**change)
            self.assertTrue(any(words in b for b in rules.check_book(self.dir)), words)


if __name__ == "__main__":
    unittest.main()
