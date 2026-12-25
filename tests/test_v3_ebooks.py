"""V3-C and V3-D: how-to books - text rules, EPUB, print pages, covers, shop folders."""
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

import ebook_covers
import ebook_kit
import ebook_reader
import ebook_shelf
import ebook_words
import kdp_rules

KEY = "calm-job-search"


class Books(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.all = {k: ebook_kit.load(k) for k in ebook_kit.keys()}
        cls.book = cls.all[KEY]

    def test_every_book_passes_the_strict_reader(self):
        self.assertGreaterEqual(len(self.all), 10)
        for key, book in self.all.items():
            with self.subTest(key):
                self.assertEqual(ebook_reader.problems(book, [b for k, b in self.all.items() if k != key]), [])
                self.assertGreaterEqual(ebook_reader.measure(book)["words"], 12000)

    def test_reader_finds_a_copied_book(self):
        self.assertTrue(ebook_reader.problems(self.book, [self.book]))

    def test_shop_words_are_true_and_allowed(self):
        phrases = []
        for key in self.all:
            with self.subTest(key):
                data = ebook_shelf.words_of(key)
                self.assertEqual(ebook_shelf.check_words(data) + ebook_shelf.check_claims(data, self.all[key]), [])
                self.assertTrue(1 <= data["sample"] <= len(data["chapters"]))
                self.assertIn("AI tool", data["description"])
                phrases += data["keywords"]
        self.assertEqual(len(phrases), len(set(phrases)))

    def test_formulas_keep_straight_quotes(self):
        self.assertEqual(ebook_kit.curly('=IF(A2="", "ORDER", "ok")+SUM("a")'), '=IF(A2="", "ORDER", "ok")+SUM("a")')
        self.assertEqual(ebook_kit.curly('Say "yes" to =SUM(K:K) now'), 'Say \u201cyes\u201d to =SUM(K:K) now')

    def test_wrong_claims_are_stopped(self):
        data = ebook_shelf.words_of(KEY)
        data["proof"] = ["a purple elephant"]
        data["description"] += " It has 99 chapters."
        self.assertEqual(len(ebook_shelf.check_claims(data, self.book)), 2)
        data["keywords"] = ["calm job search"] + data["keywords"][1:]
        self.assertTrue(any("only what the title says" in b for b in ebook_shelf.check_words(data)))

    def test_an_address_in_a_formula_is_not_money(self):
        self.assertEqual(ebook_reader.ANCHOR.sub("", "=D2/SUM(D$2:$D$11)"), "=D2/SUM(:)")
        for money in ("It costs $5.", "$ 20", "US$30", "$A lot"):
            self.assertIn("$", ebook_reader.ANCHOR.sub("", money))

    def test_only_a_cell_address_gets_its_sign_back(self):
        turn = lambda t: ebook_kit.CELL.sub(lambda m: m.group().replace("&#36;", "$"), t)
        self.assertEqual(turn("=D2/SUM(D&#36;2:&#36;D&#36;11)"), "=D2/SUM(D$2:$D$11)")
        for money in ("&#36;20", "US&#36;20.50", "only &#36; 5"):
            self.assertNotIn("$", turn(money))
        book = ebook_kit.load("spreadsheet-exercises")
        self.assertIn("D$2:D$11", str(book))
        self.assertNotIn("&#36;", str(book))

    def test_a_picture_that_does_not_exist_is_named(self):
        book = ebook_kit.parse("title: T\nsubtitle: S\nauthor: A\n---\n# One\n{pic calendar-2027: A year}\n")
        self.assertIn("One: there is no picture 'calendar-2027'", ebook_reader.problems(book))

    def test_no_picture_touches_the_words_of_a_cover(self):
        for key, book in self.all.items():
            for high in (160, 150):
                self.assertEqual(ebook_covers.crowded(book, high), [], (key, high))

    def test_folders_of_one_book(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = ebook_shelf.build(KEY, tmp)
            self.assertEqual(ebook_shelf.check_folder(out), [])
            page = (out / "kindle" / "UPLOAD.html").read_text(encoding="utf-8")
            self.assertIn("AI-generated content", page)
            self.assertIn("Do not tick it", page)
            for text in out.rglob("*.html"):
                self.assertNotRegex(text.read_text(encoding="utf-8"), r"[$\u20ac\u20b9]\s?\d")
            data = json.loads((out / "book.json").read_text(encoding="utf-8"))
            self.assertGreater(data["pages"], 50)
            with zipfile.ZipFile(out / "kindle" / "book.epub") as z:
                self.assertEqual(z.namelist()[0], "mimetype")
            (out / "google-play" / "cover.jpg").unlink()
            self.assertTrue(ebook_shelf.check_folder(out))

    def test_paperback_keeps_the_rules(self):
        with tempfile.TemporaryDirectory() as tmp:
            out, pages = ebook_shelf.paper(KEY, tmp)
            self.assertEqual(kdp_rules.check_inside(out / "interior.pdf", "6x9"), [])
            self.assertEqual(kdp_rules.check_cover(out / "cover.pdf", "6x9", pages), [])
            text = (out / "UPLOAD.txt").read_text(encoding="utf-8")
            self.assertIn("do NOT tick", text)
            self.assertNotIn("inside.pdf", text)


if __name__ == "__main__":
    unittest.main()
