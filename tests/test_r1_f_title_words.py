"""R1-PATH-F: doubled words ("spreadsheet Spreadsheet") and health words ("ADHD") are caught in packs, Drafts and live names."""
import copy
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import draft_titles
import gumroad_retitle as retitle
import guardrails
import owner_titles
import product_builder
import title_safety
from tests import test_csb1_title_truth as truth_fixture
from tools import title_scan

DRAFT = ("PRODUCT NAME: {title}\nLISTING TITLE: {title}\nBUYER: students who plan study weeks\n"
         "WHAT'S INSIDE: weekly study planner pages\nFILE FORMAT: PDF\n")


class Check(unittest.TestCase):
    def test_both_kinds_are_issues_and_have_a_safe_rewrite(self):
        for bad, good in (("Families Budget spreadsheet Spreadsheet", "Families Budget Spreadsheet"),
                          ("Teachers Lesson Planner Planners", "Teachers Lesson Planner"),
                          ("ADHD Student Weekly Planner", "Student Weekly Planner"),
                          ("Student ADHD Planner Planner", "Student Focus Planner")):
            with self.subTest(bad=bad):
                self.assertTrue(title_safety.title_issues(bad))
                self.assertEqual(title_safety.sanitize_title(bad)[0], good)

    def test_clean_titles_stay_untouched(self):
        for title in ("Families Budget Spreadsheet", "Bye Bye Debt Tracker", "Planner and Plan Pack for Teachers",
                      "Meal Planner - Weekly Planner Pages"):
            self.assertEqual(title_safety.sanitize_title(title), (title, []))

    def test_owner_sees_the_safe_title(self):
        self.assertNotIn("ADHD", owner_titles.owner_title("ADHD Student Weekly Study Planner Printable Pack"))
        self.assertEqual(owner_titles.owner_title("Families Monthly Budget And Bills spreadsheet Spreadsheet"),
                         "Families Monthly Budget And Bills Spreadsheet")


class Source(unittest.TestCase):
    def test_excel_swap_no_longer_doubles_the_word_and_adhd_never_reaches_a_new_title(self):
        # The brand word Excel was swapped for "spreadsheet" beside the word Spreadsheet itself.
        for source in ("Student Budget Spreadsheet Excel Monthly Bills", "Budget Tracker - Excel, Spreadsheet Monthly Bills",
                       "Family Budget Tracker for Excel Spreadsheet users", "ADHD Student Budget Spreadsheet For Monthly Bills"):
            with self.subTest(source=source):
                self.build(source)

    def build(self, source):
        spec = {"listing": {"title": source, "buyer": "students",
                            "description": "Track bills.", "tags": ["budget excel spreadsheet", "adhd planner"], "platform": "Gumroad"},
                "instructions": ["Open the file."], "kind": "sheets"}
        with mock.patch.object(product_builder, "_delivery_text", side_effect=lambda text, *a, **k: str(text)):
            product_builder._buyer_listing(spec, {"contents": ["budget.xlsx"], "details": []}, ["budget.xlsx"])
        self.assertIn("Budget", spec["listing"]["title"])
        for text in (spec["listing"]["title"], *spec["listing"]["tags"]):
            self.assertEqual(title_safety.doubled_words(text), [], text)
            self.assertNotRegex(text, r"(?i)adhd")


class Drafts(unittest.TestCase):
    def test_new_draft_is_refused_then_repaired(self):
        for title, word in (("ADHD Student Weekly Study Planner", "health"), ("Student Study Planner Planner", "doubled")):
            text = DRAFT.format(title=title)
            self.assertTrue(any(word in reason for reason in draft_titles.validate(text)), title)
            fixed, changed, problems = draft_titles.fix_titles(text)
            self.assertTrue(changed)
            self.assertEqual(problems, [])
            self.assertEqual([r for r in draft_titles.validate(fixed) if "title" in r], [])
            self.assertNotRegex(fixed, r"(?i)adhd|planner planner")


class LiveNames(truth_fixture.RetitleMismatch):
    test_live_titles_that_lie_are_fixed_three_a_day_urls_kept = None

    def test_unsafe_live_names_use_the_same_guarded_path(self):
        self.remote = {pid: row for pid, row in self.remote.items() if pid == "p40"}
        for bad in ("Families Debt Payoff Tracker spreadsheet Spreadsheet", "ADHD Families Debt Payoff Tracker Spreadsheet"):
            self.assertTrue(retitle.needs_retitle({"name": bad}, []))
        self.remote["p40"]["name"] = "Families Debt Payoff Tracker spreadsheet Spreadsheet"
        url = self.remote["p40"]["short_url"]
        before = copy.deepcopy(self.remote)
        guardrails.set_paused(True, db_path=self.db)
        self.assertEqual(retitle.run(self.db, self.products, truth_fixture.NOW, self.client), [])
        self.assertEqual(self.remote, before)
        guardrails.set_paused(False, db_path=self.db)
        self.assertEqual(retitle.run(self.db, self.products, truth_fixture.NOW, self.client), [40])
        self.assertEqual(title_safety.title_issues(self.remote["p40"]["name"]), [])
        self.assertEqual(self.remote["p40"]["short_url"], url)


class Scan(unittest.TestCase):
    def test_finds_packs_drafts_and_live_names_without_changing_anything(self):
        import gumroad_autolist as auto
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            db = root / "robot.db"
            pack = root / "products" / "upload" / "7-plan"
            pack.mkdir(parents=True)
            (pack / "listing.txt").write_text("Title: ADHD Student Weekly Planner\n\nDescription:\nPages.\n", encoding="utf-8")
            guardrails.request_approval("public_draft", "Draft: Study Planner Planner", DRAFT.format(title="Student Study Planner"),
                                        db_path=str(db))
            with auto.connect(str(db)) as conn:
                conn.execute("INSERT INTO gumroad_attempts VALUES(9,1,'2026-12-01','listed','p9','https://example.com','sheets',"
                             "'Budget spreadsheet Spreadsheet')")
            before = db.read_bytes()
            found = title_scan.scan(db, root / "products")
            self.assertEqual([(w, a, p) for w, a, _t, p in found],
                             [("pack", "7", ["health word"]), ("draft", "1", ["doubled word"]), ("live", "9", ["doubled word"])])
            self.assertEqual(db.read_bytes(), before)
            self.assertEqual(title_scan.scan(root / "none.db", root / "none"), [])
            self.assertFalse((root / "none.db").exists())



if __name__ == "__main__":
    unittest.main()
