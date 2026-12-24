"""U1-D and U1-E: covers (sizes, safe area, stamp size, nothing drawn over words) and listing words (true, allowed, complete)."""
import json
import re
import tempfile
import unittest
from pathlib import Path

try:
    import PIL  # noqa: F401
    import kdp_books
    import kdp_covers
    import kdp_listing
    import kdp_pages
    import kdp_pdf
    import kdp_rules
except ImportError:
    PIL = None


class Shelf(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.made = []
        for book in kdp_books.SHELF:
            pages = kdp_books.pages_of(book)
            sheets = kdp_pages.draw_book(pages, book["trim"], book["look"])
            cls.made.append((book, pages, sheets, kdp_books.draw_cover(book, pages, sheets)))

    def front(self, book, pages, cover):
        x = kdp_covers.front_box(book["trim"], len(pages))[0]
        return [o for o in cover.ops if o[0] == "text" and o[1] >= x]


@unittest.skipUnless(PIL, "Pillow needed")
class KdpCovers(Shelf):
    def test_every_cover_passes_the_kdp_check(self):
        with tempfile.TemporaryDirectory() as tmp:
            for book, pages, _, cover in self.made:
                path = Path(tmp) / "cover.pdf"
                kdp_pdf.write(path, [cover], colour=True)
                self.assertEqual(kdp_rules.check_cover(path, book["trim"], len(pages)), [], book["key"])

    def test_nothing_is_drawn_over_the_words(self):
        """Words drawn last must give the same picture: then no shape covers a letter."""
        from PIL import ImageChops
        for book, pages, _, cover in self.made:
            again = kdp_pdf.Canvas(cover.w, cover.h)
            again.ops = [o for o in cover.ops if o[0] != "text"] + [o for o in cover.ops if o[0] == "text"]
            a, b = (kdp_pdf.render(c, 40, None, 1) for c in (cover, again))
            self.assertIsNone(ImageChops.difference(a, b).getbbox(), book["key"])

    def test_title_can_be_read_at_120_pixels(self):
        for book, pages, _, cover in self.made:
            box = kdp_covers.front_box(book["trim"], len(pages))
            big = [o for o in self.front(book, pages, cover) if o[5] == "F2"]
            said = re.sub(r"\W", "", "".join(o[3] for o in big)).lower()
            self.assertEqual(said, re.sub(r"\W", "", book["title"]).lower(), book["key"])
            self.assertLessEqual(len(book["title"].split()), 6)
            capital = min(o[4] for o in big) * 0.727 * 120 / (box[2] - box[0])
            self.assertGreaterEqual(capital, 9, book["key"])


@unittest.skipUnless(PIL, "Pillow needed")
class KdpWords(Shelf):
    def test_styles_differ_and_back_is_honest(self):
        used = [kdp_covers.ART[b["make"]] for b in kdp_books.SHELF]
        self.assertGreaterEqual(len({a[0] for a in used}), 6)
        self.assertEqual(len({a[1] for a in used}), len(used))
        for book, pages, _, cover in self.made:
            five = kdp_listing.points(book, pages)
            self.assertEqual(len(five), 5)
            self.assertIn(f"{len(pages)} pages", five[-1])
            self.assertEqual(sum(o[0] == "image" for o in cover.ops), 2)

    def test_large_print_is_true(self):
        for book, _, sheets, _ in self.made:
            if "Large Print" in book["title"]:
                self.assertGreaterEqual(min(o[4] for s in sheets for o in s.ops if o[0] == "text"), 16)

    def test_listing(self):
        titles, texts = set(), set()
        for book, pages, _, _ in self.made:
            data = kdp_listing.listing(book, pages)
            self.assertEqual(kdp_rules.check_words(data["title"], data["subtitle"], data["keywords"], data["description"]), [], book["key"])
            self.assertEqual((len(data["keywords"]), len(data["categories"]), data["pages"]), (7, 3, len(pages)))
            self.assertTrue(all(1 <= len(k.split()) <= 4 for k in data["keywords"]))
            seen = " ".join(re.sub(r"[^\w' -]", "", s["title"].lower()) for s in kdp_listing.ideas()[book["key"]]["seen"])
            self.assertTrue(all(k.lower() in seen for k in data["keywords"]), book["key"])
            self.assertIn(f"{len(pages)} pages", data["description"])
            self.assertNotRegex(data["description"] + data["title"] + data["subtitle"], r"[$€£₹]")
            self.assertEqual(data["ai"]["answer"], "Yes")
            titles.add(data["title"]), texts.add(data["description"])
            sheet = kdp_listing.upload_text(data)
            places = [sheet.index(w) for w in ("PAPERBACK DETAILS", "Language:", "Book Title:", "Subtitle:", "Author:", "Description",
                      "Publishing Rights:", "Categories", "Low-content book: tick", "Keywords", "PAPERBACK CONTENT", "Publish without an ISBN",
                      "Ink and paper:", "Trim size:", "No Bleed", "Matte", "inside.pdf", "cover.pdf", "AI-generated", "Previewer",
                      "RIGHTS & PRICING", "List price:")]
            self.assertEqual(places, sorted(places))
        self.assertEqual((len(titles), len(texts)), (len(self.made),) * 2)

    def test_numbers_in_the_points_are_counted(self):
        with self.assertRaises(ValueError):
            kdp_listing._filled("<nothing> pages", {"month": 12})
        counts = {b["key"]: kdp_listing.kinds(p) for b, p, _, _ in self.made}
        said = lambda key, make: " ".join(o[3] for b, _, s, _ in self.made if b["key"] == key for c in s for o in c.ops if o[0] == "text")
        self.assertEqual(len(set(re.findall(r"Order (\d+)", said("order_book", 0)))), 160)
        self.assertEqual(sum(n for k, n in counts["kids_reading"].items() if k.startswith("book: ")), 60)
        self.assertEqual(len({k for k in counts["kids_reading"] if k.startswith("book: ")}), 6)
        self.assertEqual(len(set(re.findall(r"Event (\d+): plan", said("market_days", 0)))), 24)
        self.assertEqual((counts["income_expense"]["money in"], counts["income_expense"]["money out 3"]), (12, 12))
        self.assertEqual(counts["job_search"]["week plan"], 12)

    def test_build_writes_a_whole_book_and_a_bad_one_is_stopped(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = kdp_books.build(8, tmp)
            self.assertEqual({p.name for p in folder.iterdir()}, set(kdp_books.FILES))
            self.assertEqual(kdp_rules.check_book(folder), [])
            self.assertEqual(json.loads((folder / "listing.json").read_text())["trim"], "6x9")
            old = kdp_listing.TEXT["car_log"]["about"]
            kdp_listing.TEXT["car_log"]["about"] = "The bestselling log."
            try:
                with self.assertRaises(kdp_books.BookError):
                    kdp_books.build(8, Path(tmp) / "bad")
            finally:
                kdp_listing.TEXT["car_log"]["about"] = old
            self.assertEqual(list((Path(tmp) / "bad").iterdir()), [])
            with self.assertRaises(kdp_books.BookError):
                kdp_books.build(99, tmp)


if __name__ == "__main__":
    unittest.main()
