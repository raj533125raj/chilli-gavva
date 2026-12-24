"""U1-C: the insides of the shelf: length, page types, line distance, no shared pages between books, KDP margins."""
import collections
import tempfile
import unittest
from pathlib import Path

try:
    import PIL  # noqa: F401
    import kdp_books
    import kdp_pages
    import kdp_pdf
    import kdp_rules
except ImportError:
    PIL = None

MM7 = 7 / 25.4 * 72


class Shelf(unittest.TestCase):
    """All books drawn once; the two halves of the shelf are written as files in two classes that can run side by side."""
    @classmethod
    def setUpClass(cls):
        cls.books = {}
        for book in kdp_books.SHELF:
            pages = kdp_books.pages_of(book)
            cls.books[book["key"]] = (book, pages, kdp_pages.draw_book(pages, book["trim"], book["look"]))

    def files_pass(self, part):
        with tempfile.TemporaryDirectory() as tmp:
            for key, (book, pages, sheets) in list(self.books.items())[part::2]:
                path = Path(tmp) / f"{key}.pdf"
                kdp_pdf.write(path, sheets)
                self.assertEqual(kdp_rules.check_inside(path, book["trim"]), [], key)


@unittest.skipUnless(PIL, "Pillow needed")
class KdpFilesA(Shelf):
    def test_finished_files_pass_kdp_rules(self):
        self.files_pass(0)


@unittest.skipUnless(PIL, "Pillow needed")
class KdpFilesB(Shelf):
    def test_finished_files_pass_kdp_rules(self):
        self.files_pass(1)


@unittest.skipUnless(PIL, "Pillow needed")
class KdpInsides(Shelf):
    def test_length_and_page_types(self):
        for key, (book, pages, _) in self.books.items():
            with self.subTest(key):
                self.assertTrue(110 <= len(pages) <= 160, len(pages))
                self.assertEqual(len(pages) % 2, 0)
                kinds = collections.Counter(p["kind"] for p in pages)
                self.assertGreaterEqual(len(kinds), 6)
                self.assertLessEqual(max(kinds.values()), 0.7 * len(pages), kinds.most_common(1))
                self.assertEqual([p["kind"] for p in pages[:2]], ["title", "contents"])

    def test_two_page_spreads_start_on_the_left(self):
        for key, (_, pages, _) in self.books.items():
            for number, page in enumerate(pages, 1):
                if page["left"]:
                    self.assertEqual(number % 2, 0, (key, number, page["kind"]))

    def test_contents_name_the_right_pages(self):
        for key, (_, pages, sheets) in self.books.items():
            texts = [o[3] for o in sheets[1].ops if o[0] == "text"]
            known = {p["part"] for p in pages if p["part"]}
            listed = [(a, int(b)) for a, b in zip(texts, texts[1:]) if a in known and b.isdigit()]
            self.assertGreaterEqual(len(listed), 5, key)
            for name, number in listed:
                self.assertEqual(pages[number - 1]["part"], name, (key, number))

    def test_writing_lines_are_seven_mm_apart(self):
        """Full lines that lie under each other over the same stretch, on every page of every book."""
        for key, (_, pages, sheets) in self.books.items():
            for number, sheet in enumerate(sheets, 1):
                if pages[number - 1]["kind"] == "title":
                    continue
                rows = collections.defaultdict(list)
                for o in sheet.ops:
                    if o[0] == "line" and o[2] == o[4] and abs(o[3] - o[1]) > 60 and o[5] == kdp_pages.LINE:
                        rows[(round(o[1]), round(o[3]))].append(o[2])
                for span, ys in rows.items():
                    ys.sort()
                    close = [b - a for a, b in zip(ys, ys[1:]) if 7.5 < b - a < MM7 - 0.05]
                    self.assertFalse(close, (key, number, pages[number - 1]["kind"], span, close[:3]))

    def test_the_seven_day_names_of_a_month_have_one_form(self):
        """Lead push139: the large print planner said "Monday, Tuesday, Wed, Thu, Friday": all in full or all short."""
        import kdp_pages
        for size in (9, 12, 16, 17):
            said = []

            class Pen:
                def text(self, _x, _y, text, *_a):
                    said.append(text)

                def fill(self, *_a):
                    pass
                line = fill
            look = type('K', (), {'label': size, 'big': 1.0})()
            _least, _share, draw = kdp_pages.month_grid(2027, 1)(look, 600)
            draw(Pen(), 30, 580, 700, 600)
            names = said[:7]
            self.assertIn(names, [list(kdp_pages.DAYS), [d[:3] for d in kdp_pages.DAYS]], size)

    def test_no_two_books_share_pages(self):
        keys = {k: [kdp_pages.content_key(s, p["part"]) for s, p in zip(sheets, pages)] for k, (_, pages, sheets) in self.books.items()}
        worst = 0
        for a in keys:
            for b in keys:
                if a != b:
                    other = set(keys[b])
                    worst = max(worst, sum(x in other for x in keys[a]) / len(keys[a]))
        self.assertLessEqual(worst, 0.30)

    def test_no_food_fish_or_health_pages(self):
        import re
        for key, (_, _, sheets) in self.books.items():
            said = " ".join(o[3] for s in sheets for o in s.ops if o[0] == "text").lower()
            self.assertIsNone(re.search(r"\b(recipes?|meals?|fish\w*|diet\w*|calor\w*|blood|medicin\w*|dose|weight loss)\b", said), key)
            self.assertNotIn("$", said)


if __name__ == "__main__":
    unittest.main()
