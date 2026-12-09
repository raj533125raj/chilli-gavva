"""CTD-1 / CTD-2: titles are buyer + job + format from the real files, never a wrong category word, and no two
live / ready listings share a title or a first sentence."""
import os
import sys
import tempfile
import unittest
import unittest.mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("CHILLI_TEST", "1")

import file_facts  # noqa: E402
import listing_truth  # noqa: E402
import truth_packs  # noqa: E402


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.packs = truth_packs.make_all(cls.tmp.name)
        cls.facts = {aid: file_facts.read(path) for aid, path in cls.packs.items()}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def all_titles(self):
        taken, out = [], {}
        for row in truth_packs.PACKS:
            title = listing_truth.true_title(self.facts[row[0]], taken)
            taken.append(title)
            out[row[0]] = title
        return out


class TrueTitles(Base):
    def test_titles_name_the_real_thing_buyer_and_format(self):
        titles = self.all_titles()
        self.assertEqual(titles[31], "Pet Care Expense Tracker Spreadsheet for Pet Owners")
        self.assertEqual(titles[32], "Subscription Cost Monitor Spreadsheet for Busy Parents")
        self.assertEqual(titles[16], "College Textbook Expense Tracker Spreadsheet for Students")
        self.assertEqual(titles[35], "Event Planner Budget Tracker Spreadsheet for Event Planners")
        self.assertEqual(titles[62], "Habit Tracker Printable PDF for Adults")
        self.assertIn("Job Application Tracker", titles[90])   # research keyword, backed by the Job Applications tab

    def test_every_title_short_true_and_unique(self):
        titles = self.all_titles()
        for aid, title in titles.items():
            self.assertTrue(title, aid)
            self.assertLessEqual(len(title), 70, title)
            self.assertEqual(listing_truth.wrong_words(title, self.facts[aid]), [], title)
        values = list(titles.values())
        for i, a in enumerate(values):
            for b in values[i + 1:]:
                self.assertLess(listing_truth.title_overlap(a, b), 0.8, (a, b))

    def test_wrong_category_words_blocked(self):
        f = self.facts
        self.assertTrue(listing_truth.wrong_words("Families Budget Spreadsheet Template", f[31]))
        self.assertTrue(listing_truth.wrong_words("Freelancers Budget Spreadsheet Template", f[35]))
        self.assertTrue(listing_truth.wrong_words("Applicants Resume Bundle Pack", f[57]))
        self.assertTrue(listing_truth.wrong_words("Families Budget Spreadsheet Organizing Daily Records", f[17]))
        self.assertTrue(listing_truth.wrong_words("Resume Template for Job Seekers", f[62]))
        self.assertEqual(listing_truth.wrong_words("Debt Payoff Tracker Spreadsheet for Families", f[41]), [])
        self.assertEqual(listing_truth.wrong_words("Freelance Invoice Tracker for Freelancers", f[70]), [])

    def test_no_truthful_unique_title_gives_empty(self):
        taken = listing_truth.candidates(self.facts[31])
        self.assertEqual(listing_truth.true_title(self.facts[31], taken), "")

    def test_selltest_profile_gap_closed(self):
        facts = {"files": ["pet-care-expense-tracker.xlsx"], "buyer_files": ["pet-care-expense-tracker.xlsx"],
                 "sheets": {"pet-care-expense-tracker.xlsx": ["Instructions", "Dashboard", "Supplies Tracker"]},
                 "formats": ["xlsx"], "topic": "pet care expense tracker", "buyer": "Pet Owners",
                 "product_name": "Pet Care Expense Tracker for Pet Owners"}
        self.assertNotIn("Families Budget", listing_truth.true_title(facts))


class StoreWideUniqueness(Base):
    def test_old_live_rows_have_duplicate_titles_and_openings(self):
        problems = listing_truth.uniqueness_problems(truth_packs.live_products())
        self.assertIn(("p31", "p32", "same title"), problems)
        self.assertIn(("p90", "p89", "same title"), problems)
        self.assertIn(("p31", "p17", "same first sentence"), problems)

    def test_facts_built_rows_are_unique(self):
        titles = self.all_titles()
        rows = [{"id": aid, "name": titles[aid], "description": file_facts.description(self.facts[aid])}
                for aid in titles]
        self.assertEqual(listing_truth.uniqueness_problems(rows), [])

    def test_check_flags_same_title_and_opening(self):
        f = self.facts[31]
        desc = file_facts.description(f)
        others = [{"name": "Pet Care Expense Tracker Spreadsheet for Pet Owners", "description": desc}]
        reasons = listing_truth.check("Pet Care Expense Tracker Spreadsheet for Pet Owners", desc, f, others)
        self.assertIn("same title as another listing", reasons)
        self.assertIn("same first sentence as another listing", reasons)


class BuyerCheckUsesFacts(Base):
    def test_title_and_opening_choice_from_files(self):
        import buyer_check
        title, buyer = buyer_check.title_choice(self.packs[31], "sheets")
        self.assertEqual(title, "Pet Care Expense Tracker Spreadsheet for Pet Owners")
        self.assertEqual(buyer, "Pet Owners")
        self.assertTrue(buyer_check.problem_choice(self.packs[31], "sheets").startswith("A pet care expense tracker"))
        self.assertFalse(buyer_check.short_title("Families Budget Spreadsheet Template", "sheets", "Families",
                                                 self.packs[31]))
        self.assertTrue(buyer_check.short_title(title, "sheets", buyer, self.packs[31]))



class FitTitle(unittest.TestCase):
    def test_short_title_lengthened_only_with_file_facts(self):
        facts = {"pdf_sizes": ["A4", "Letter"], "pages": {"a.pdf": 3, "b.pdf": 3}, "sheet_count": 0,
                 "buyer": "adults", "product_name": "Focus Planner", "formats": ["pdf"], "buyer_files": ["a.pdf"]}
        with unittest.mock.patch.object(listing_truth, "wrong_words", return_value=[]):
            out = listing_truth.fit_title("Focus Planner Printable PDF", facts)
            self.assertEqual(out, "Focus Planner Printable PDF in A4 and Letter Sizes")
            self.assertEqual(listing_truth.fit_title("Monthly Household Budget Sheet", {"sheet_count": 2}),
                             "Monthly Household Budget Sheet with 2 Tabs")
            self.assertEqual(listing_truth.fit_title("Budget Sheet", {}), "Budget Sheet")      # nothing proven
            long = "A" * 45
            self.assertEqual(listing_truth.fit_title(long, facts), long)
        with unittest.mock.patch.object(listing_truth, "wrong_words", return_value=["no"]):
            self.assertEqual(listing_truth.fit_title("Budget Sheet", {"sheet_count": 2}), "Budget Sheet")


if __name__ == "__main__":
    unittest.main()
