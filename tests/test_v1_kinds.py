"""V1-G and V1-H: no thin kind left; what a strict buyer complained about stays repaired (docs/V1-KINDS.md)."""
import importlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import planner_kinds
import truth_check

KINDS = {"builder_teacher": 36, "builder_baby": 26, "builder_fitness": 28, "builder_kids": 28, "builder_smallbiz": 34, "builder_adhd_planner": 25,
         "builder_eventplanner": 45, "builder_flashcards": 24, "builder_habit": 26, "builder_study": 30, "builder_recipe": 25}
BRANDS = re.compile(r"GoodNotes|Notability|Apple Pencil|iPad|Canva|Etsy", re.I)
TENGLISH = re.compile(r"\b(?:cheyandi|cheyochu|unnay|kosam|cheskondi|vellandi|meeku|mee)\b", re.I)
ROBOT = re.compile(r"\(Blank\)|Zero-Currency|\[HOST|\[VENUE|VIP|lorem", re.I)


def words(page):
    return " ".join(str(item[-1]) for item in page["items"])


class Packs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.folders = {}
        for name in [*KINDS, "builder_signature"]:
            module = importlib.import_module(name)
            folder = Path(cls.temp.name) / name
            folder.mkdir()
            title = module.FORMAT.replace("_", " ").title()
            module.build({"kind": module.FORMAT, "name": title, "title": title, "pages": [], "listing": {"title": title, "description": "x"}}, str(folder))
            cls.folders[name] = folder
        cls.pages = {name: truth_check._pdf_pages(str(next(p for p in sorted(folder.glob("*.pdf")) if re.search(r"(?i)[-_]a4\.pdf$", p.name) and "ink" not in p.name)))
                     for name, folder in cls.folders.items()}

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    @staticmethod
    def pages_of(name):
        module = importlib.import_module(name)
        with tempfile.TemporaryDirectory() as folder:
            module.build({"kind": module.FORMAT, "name": "Planner", "title": "Planner", "pages": [], "listing": {"title": "Planner", "description": "x"}}, folder)
            return truth_check._pdf_pages(str(next(p for p in sorted(Path(folder).glob("*.pdf")) if re.search(r"(?i)[-_]a4\.pdf$", p.name) and "ink" not in p.name)))

    def test_enough_different_pages_guide_and_example(self):
        for name, least in KINDS.items():
            pages = [words(page) for page in self.pages[name]]
            different = {re.sub(r"\d+", "#", page) for page in pages}
            with self.subTest(name):
                self.assertGreaterEqual(len(different), least)
                self.assertTrue(any("EXAMPLE" in page or "filled example" in page for page in pages))

    def test_every_paper_planner_has_an_ink_copy_with_the_same_pages(self):
        for name in KINDS:
            if name == "builder_flashcards":             # white paper already; the colour cards need their colour
                self.assertNotIn("The file with ink saving", " ".join(words(page) for page in self.pages[name]))
                continue
            files = sorted(p for p in self.folders[name].glob("*.pdf"))
            ink = [p for p in files if "ink" in p.name]
            with self.subTest(name):
                self.assertEqual((len(files), len(ink)), (4, 2))
                a4 = next(p for p in ink if re.search(r"(?i)a4", p.name))
                self.assertEqual(len(truth_check._pdf_pages(str(a4))), len(self.pages[name]))

    def test_the_coloured_file_keeps_the_main_name_in_the_shop(self):
        import builder_habit
        import product_builder
        spec = {"kind": "habit_tracker", "name": "Zen", "title": "Zen", "short_name": "zen-days", "pages": [], "listing": {"title": "Zen", "description": "x"}}
        with tempfile.TemporaryDirectory() as folder:
            builder_habit.build(spec, folder)
            product_builder.standard_pdf_names(folder, spec)
            self.assertEqual(sorted(p.name for p in Path(folder).glob("*.pdf")), ["zen-days-A4.pdf", "zen-days-Letter.pdf", "zen-days-ink-saving-A4.pdf", "zen-days-ink-saving-Letter.pdf"])
            self.assertIn("re f", (Path(folder) / "zen-days-A4.pdf").read_bytes().decode("latin-1"))

    def test_a_buyer_reads_english_and_no_brand_or_robot_words(self):
        for name, folder in self.folders.items():
            texts = [p.read_text(encoding="utf-8") for p in folder.iterdir() if p.suffix in (".txt", ".md")] + [words(page) for page in self.pages[name]]
            with self.subTest(name):
                whole = "\n".join(texts)
                self.assertIsNone(BRANDS.search(whole))
                self.assertIsNone(TENGLISH.search(whole))
                self.assertIsNone(ROBOT.search(whole))

    def test_readme_names_the_real_number_of_pages(self):
        for name in ("builder_teacher", "builder_baby", "builder_fitness", "builder_kids", "builder_smallbiz"):
            readme = next(self.folders[name].glob("README*")).read_text()
            self.assertIn(f"{len(self.pages[name])} p", readme, name)

    def test_links_and_bookmarks_stay_inside(self):
        for name in KINDS:
            data = next(p for p in sorted(self.folders[name].glob("*.pdf")) if re.search(r"(?i)[-_]a4\.pdf$", p.name) and "ink" not in p.name).read_bytes()
            links = truth_check.pdf_link_facts(data)
            self.assertEqual((links["bad"], links["external"]), (0, 0), name)
            self.assertGreater(links["links"], 20, name)

    def test_the_signature_pack_makes_the_signature_for_you(self):
        folder = self.folders["builder_signature"]
        page = (folder / "signature-maker.html").read_text(encoding="utf-8")
        designs = json.loads(re.search(r"DESIGNS=(\[.*?\]), COLOURS=", page, re.S).group(1).replace("<\\/", "</"))
        self.assertEqual(len(designs), 6)
        self.assertTrue(all("[NAME]" in d["html"] and d["accent"] in d["html"] for d in designs))
        self.assertNotRegex(page, r"(?:src|href)=\"https?://(?!\[)")               # nothing is loaded from the internet
        self.assertIn("THE QUICK WAY", (folder / "README-HOW-TO-INSTALL.txt").read_text())


class ProblemPages(unittest.TestCase):
    def test_ten_pages_fit_on_four_papers(self):
        import pdf_book
        import planner_ideas
        self.assertEqual(len(planner_ideas.PAGES), 10)
        used = {key for keys in planner_ideas.SETS.values() for key in keys}
        self.assertEqual(used, set(planner_ideas.PAGES))                       # no page without a planner
        for size in ("A4", "Letter"):
            book = pdf_book.Book(size, "Ideas", "ocean")
            for title, page, sub in planner_ideas.PAGES.values():
                book.page(title, sub, "Problem solvers")
                planner_ideas.draw(book, page)
            self.assertEqual(len(book.pdf.pages), 10)

    def test_the_folding_page_stays_free_of_automatic_lines(self):
        import planner_ideas
        for module in ("builder_kids", "builder_habit", "builder_teacher"):
            for page in Packs.pages_of(module):
                if planner_ideas.PAGES["pocket"][0] in words(page) and "Wednesday" in words(page):
                    self.assertNotIn("Notes", words(page).split())
                    break
            else:
                self.fail(module)

    def test_folding_order_makes_a_booklet(self):
        """Fold along the middle: the upper page behind Sunday is Saturday, behind Tuesday is Wednesday."""
        import inspect
        import planner_ideas
        self.assertIn('[["Sunday", "My week", "Monday", "Tuesday"], ["Saturday", "Friday", "Thursday", "Wednesday"]]', inspect.getsource(planner_ideas.pocket))


class WallArt(unittest.TestCase):
    def test_six_prints_and_nothing_but_the_picture(self):
        import builder_wallart
        _title, designs, palette, _key = builder_wallart.normalize_spec({"kind": "wall_art", "count": 6})
        self.assertEqual(len({d["quote"] for d in designs}), 6)
        with tempfile.TemporaryDirectory() as temp:
            path = os.path.join(temp, "art-A4.pdf")
            builder_wallart.build_vector_pdf(path, "A4", designs, palette, "Set")
            for page in truth_check._pdf_pages(path):
                self.assertNotRegex(words(page), r"(?i)chilli|personal use|print no")
            self.assertEqual(truth_check.file_quality(truth_check.facts(temp)), [])
        self.assertEqual(len({d["motif"] for d in designs}), 6)


class Drawing(unittest.TestCase):
    def test_ink_copy_keeps_words_dark_and_drops_areas(self):
        area = "0.200 0.400 0.600 rg 10.0 10.0 200.0 50.0 re f 0 g"
        self.assertIn("re S", planner_kinds._paper(area))
        self.assertEqual(planner_kinds._paper("1.000 1.000 1.000 rg"), "0.130 0.130 0.130 rg")
        tick = "0.200 0.400 0.600 rg 10.0 10.0 6.0 9.0 re f 0 g"
        self.assertIn("re f", planner_kinds._paper(tick))                       # a filled example mark stays visible
        self.assertEqual(planner_kinds.ink_name("wedding-planner-A4.pdf"), "wedding-planner-ink-saving-A4.pdf")
        self.assertEqual(planner_kinds.ink_name("habit_tracker_letter.pdf", "zen-days"), "zen-days-ink-saving-Letter.pdf")

    def test_pages_of_one_set_have_their_own_names(self):
        for kind in ("wedding", "event", "teacher_planner", "small_business_log", "fitness_planner", "baby_tracker", "kids_chore_reward", "adhd_planner", "flashcards"):
            names = [name for _group, name, _node, _sub in planner_kinds.sets(kind)]
            self.assertEqual(len(names), len(set(names)), kind)
            self.assertNotRegex(" ".join(names), r"20\d\d")


if __name__ == "__main__":
    unittest.main()
