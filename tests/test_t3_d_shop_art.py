"""T3-D/E/F/G: the square, the cover and the five previews: readable, true, one look per shelf, same input = same bytes."""
import test_cache  # a pack another test already built is only copied
import os
import re
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cover_shop as cs

try:
    import mockups
    from PIL import Image
    READY = mockups.available()
except Exception:
    READY = False


class Words(unittest.TestCase):
    def test_short_name_is_real_words_with_right_capitals(self):
        for name, want in {
                "spreadsheet Musician Gear Budget Planner": "Musician Gear Budget Planner",
                "Family Monthly Budget Spreadsheet - 12 Tabs": "Family Monthly Budget",
                "freelancers and small online shop owners pack": "Freelancers & Small Online Shop Owners",
                "Energy-Based Daily Planner Printable": "Energy-Based Daily Planner",
                "ADHD Daily Planner: Undated Pages": "ADHD Daily Planner",
                "Budget Spreadsheet": "Budget Spreadsheet",
                "Free sample: Teacher Planner Printable": "Teacher Planner"}.items():
            self.assertEqual(cs.short_name(name), want)
        long = cs.short_name("Debt Snowball and Avalanche Payoff Tracker for Two People with Very Long Plans")
        self.assertLessEqual(len([w for w in long.split() if w != "&"]), 5)
        self.assertNotIn(long.split()[-1].lower(), cs._LOOSE)
        self.assertNotIn("Excel", cs.real_name("Budget Planner for Excel"))

    def test_every_shelf_and_its_own_look(self):
        for name, want in {"Debt Payoff Tracker": "Money", "ATS Resume Bundle": "Job search", "Client CRM": "Small business",
                           "Exam and Study Planner": "Students", "Baby Tracker": "Planners"}.items():
            self.assertEqual(cs.shelf(name), want)
        self.assertEqual(cs.shelf("Budget", bundle=True), "Bundles")
        self.assertEqual(cs.shelf("Budget", sample=True), "Free samples")
        looks = list(cs.SHELVES.values())
        self.assertEqual(len({v[0] for v in looks}), 7)
        self.assertEqual(len({v[3] for v in looks}), 7)


@unittest.skipUnless(READY, "needs Pillow + poppler")
class Pictures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import product_builder as pb
        import test_mockups as fixture
        cls.tmp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.tmp.name)
        cls.packs, cls.products = {}, {}
        for i, (key, niche) in enumerate({"sheet": "Budget Sheets Agent", "pages": "ADHD Planners Agent",
                                          "docs": "Resume Templates Agent"}.items()):
            if niche not in fixture.REPLIES:
                continue
            spec, reason = pb.parse_spec(fixture._reply(niche.split()[0].lower(), fixture.REPLIES[niche]), niche)
            assert reason is None, reason
            cls.packs[key] = cls.root / test_cache.build_product(spec, 30 + i, str(cls.root))
        cls.products = {k: cs.read(v) for k, v in cls.packs.items()}
        two = list(cls.packs.values())[:2]
        cls.products["bundle"] = cs.read(two[0], "Starter Bundle: Two Tools", two)
        cls.products["sample"] = cs.read(cls.packs["pages"], "Free sample: ADHD Daily Planner", sample=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_square_can_be_read_at_140_200_and_300(self):
        for key, product in self.products.items():
            board = cs.square(product)
            self.assertEqual(board.im.size, (1200, 1200))
            names = [t for t in board.texts if t[0] == "name"]
            self.assertTrue(1 <= len(names) <= 3, key)
            self.assertEqual(" ".join(t[1] for t in names), product["short"], key)               # no cut word
            cap = lambda t: mockups.font("bold", t[2]).getbbox("H")[3] - mockups.font("bold", t[2]).getbbox("H")[1]
            for t in names:
                self.assertGreaterEqual(cap(t) * 140 / 1200, 11, (key, t[1]))
            for t in board.texts:
                if t[0] in ("badge", "fact", "ribbon"):
                    self.assertGreaterEqual(cap(t) * 300 / 1200, 9, (key, t[1]))
                self.assertGreaterEqual(t[4], 4.5, (key, t[1]))
                x0, y0, x1, y1 = t[3]
                self.assertTrue(x0 >= 72 and y0 >= 72 and x1 <= 1128 and y1 <= 1128, (key, t[1], t[3]))
            self.assertNotIn("Made for", " ".join(t[1] for t in board.texts))

    def test_bundle_shows_members_and_sample_has_a_free_ribbon(self):
        bundle = cs.square(self.products["bundle"])
        self.assertGreaterEqual(sum(t[0] == "member" for t in bundle.texts), 2)
        self.assertIn("FREE", [t[1] for t in cs.square(self.products["sample"]).texts])
        self.assertIn("FREE", [t[1] for t in cs.cover(self.products["sample"]).texts])

    def test_cover_has_the_whole_name_and_never_an_instructions_page(self):
        for key, product in self.products.items():
            board = cs.cover(product)
            self.assertEqual(" ".join(t[1] for t in board.texts if t[0] == "name"), product["title"])
            self.assertTrue(all(t[2] >= 28 and t[4] >= 4.5 for t in board.texts), key)
            self.assertNotRegex(product["shots"][0].title, r"(?i)instruction|start here|how to")

    def test_previews_have_large_true_words(self):
        for key, product in self.products.items():
            drawn = {n: b for n, b in cs.boards(product).items() if n.startswith("previews/")}
            self.assertEqual(list(drawn), ["previews/" + n for n in cs.NAMES])
            for name, board in drawn.items():
                self.assertEqual(board.im.size, (1280, 720))
                for t in board.texts:
                    self.assertGreaterEqual(t[2], 28, (key, name, t[1]))
                    self.assertGreaterEqual(t[4], 4.5, (key, name, t[1]))
                    self.assertTrue(t[3][0] >= 0 and t[3][2] <= 1280 and t[3][3] <= 720, (key, name, t[1]))
                words = " ".join(t[1] for t in board.texts)
                self.assertNotRegex(words, r"(?i)[$€₹]|\(formula\)|excel|google|notion|review")
            if key in ("sheet", "pages"):
                self.assertIn("EXAMPLE", [t[1] for t in drawn["previews/3-example.png"].texts])
        import truth_check
        real = truth_check.facts(str(self.packs["pages"]))["pages"]
        self.assertIn(f"{real} pages", self.products["pages"]["fact"])
        with zipfile.ZipFile(next(self.packs["sheet"].glob("*.xlsx"))) as z:
            tabs = len(re.findall(r"<sheet ", z.read("xl/workbook.xml").decode()))
        self.assertIn(f"{tabs} tabs", self.products["sheet"]["fact"])

    def test_same_input_same_picture_and_small_files(self):
        pack = self.packs["sheet"]
        one, two = cs.write(pack, self.root / "a"), cs.write(pack, self.root / "b")
        for a, b in zip(one["covers"] + [one["thumb"], one["pin"]], two["covers"] + [two["thumb"], two["pin"]]):
            self.assertEqual(a.read_bytes(), b.read_bytes())
            self.assertLess(a.stat().st_size, 500 * 1024)
        self.assertEqual(len(one["covers"]), 6)

    def test_large_letters_are_never_cut_at_the_top_or_bottom(self):
        from PIL import ImageDraw
        page = Image.new("RGB", (800, 1130), "white")
        d = ImageDraw.Draw(page)
        for y in (300, 560, 820):
            d.rectangle([200, y, 600, y + 120], fill="black")
        for h in (200, 330, 500):
            im = cs._crop_top(page, 1000, h, seek=True).convert("L")
            edge = lambda y: min(im.crop((0, y, 1000, y + 1)).getdata())
            self.assertGreater(edge(0), 200, h)
            self.assertGreater(edge(h - 1), 200, h)
            self.assertLess(min(im.getdata()), 60, h)

    def test_shop_view_shows_an_empty_box_for_a_product_without_picture(self):
        im = cs.shop_view([("A", None), ("B", None), ("C", None)], 2, 390)
        self.assertEqual(im.width, 390)
        self.assertEqual(im.getpixel((60, 60)), (255, 144, 232))


if __name__ == "__main__":
    unittest.main()
