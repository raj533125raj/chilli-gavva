"""Q1-G-1: two more private KDP interiors (2027 habit tracker, budget notebook) in 6x9 and 8.5x11: KDP margins,
page count, embedded fonts, real 2027 dates, no amounts, never inside an upload folder. Temporary folders only."""
import calendar
import json
import re
import tempfile
import unittest
from pathlib import Path

import kdp_interior as kdp
import sell_ready
import truth_check

NEW = ("habit_tracker_2027", "budget_notebook")


class RoundTwo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.books = {(k, t): kdp.build(k, t, cls.temp.name) for k in NEW for t in kdp.TRIMS}

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def text(self, folder):
        return " ".join(" ".join(i[4] for i in page["items"])
                        for page in truth_check._pdf_pages(str(folder / "interior.pdf")))

    def test_both_trims_pass_kdp_check(self):
        for (kind, trim), folder in self.books.items():
            self.assertEqual(kdp.check(folder / "interior.pdf", trim), [], (kind, trim))
            facts = json.loads((folder / "KDP_FACTS.json").read_text())
            self.assertTrue(facts["private"])
            self.assertFalse(facts["bleed"])
            self.assertGreaterEqual(facts["page_count"], kdp.MIN_PAGES)
            self.assertEqual(facts["page_count"] % 2, 0)
            self.assertGreaterEqual(facts["margins_in"]["gutter"], kdp.gutter_min(facts["page_count"]))

    def test_habit_2027_has_every_real_day(self):
        text = self.text(self.books[("habit_tracker_2027", "8.5x11")])
        for m, name in enumerate(kdp.MONTHS, 1):
            self.assertIn(f"{name} 2027", text)
        self.assertIn("Days 1-28", text)              # February 2027 has 28 days
        self.assertNotIn("Days 1-29", text)
        self.assertEqual(calendar.weekday(2027, 1, 1), 4)   # Friday: the grid prints F above 1
        self.assertIn("January - December 2027", text)
        self.assertFalse(re.search(r"\b2026\b", text))

    def test_budget_notebook_record_only(self):
        text = self.text(self.books[("budget_notebook", "6x9")])
        for words in ("My money goals", "Month plan: March", "Spending log: December", "Year summary",
                      "not advice"):
            self.assertIn(words, text)
        self.assertIsNone(sell_ready.check_money_text(text))
        self.assertFalse(re.search(r"(?i)guarantee|get rich|financial advice(?! )", text.replace("not advice", "")))

    def test_private_never_in_upload(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                kdp.build("budget_notebook", "6x9", Path(tmp) / "upload")
            with self.assertRaises(ValueError):
                kdp.build("cookbook", "6x9", tmp)


if __name__ == "__main__":
    unittest.main()
