"""CTC-1 / CTC-2: facts read from the real buyer files; every claim must match a fact or the store policy."""
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("CHILLI_TEST", "1")

import claim_check  # noqa: E402
import file_facts  # noqa: E402
import listing_lint  # noqa: E402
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


class FileFacts(Base):
    def test_xlsx_sheet_names_and_counts(self):
        f = self.facts[32]
        self.assertEqual(f["sheets"]["subscription-cost-monitor.xlsx"],
                         ["Instructions", "Dashboard", "Subscriptions", "Calendar", "Dashboard 2"])
        self.assertEqual(f["sheet_count"], 5)
        self.assertEqual(f["formats"], ["xlsx"])
        self.assertTrue(f["has_license"] and f["license_personal"] and f["has_readme"])
        self.assertEqual(f["product_name"], "Subscription Cost Monitor for Busy Parents")

    def test_docx_and_pdf_pages(self):
        self.assertEqual(self.facts[90]["pages"]["remote-resume-pack-resume.docx"], 2)
        self.assertEqual(self.facts[62]["pages"]["habit-tracker-A4.pdf"], 12)
        self.assertEqual(self.facts[62]["pdf_sizes"], ["A4", "Letter"])

    def test_buyer_files_skip_readme_and_license(self):
        self.assertEqual(self.facts[31]["buyer_files"], ["pet-care-expense-tracker.xlsx"])
        self.assertIn("LICENSE.txt", self.facts[31]["files"])

    def test_missing_zip_and_symlink_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                file_facts.read(tmp)
            link = Path(tmp) / "product.zip"
            link.symlink_to(self.packs[31] / "product.zip")
            with self.assertRaises(ValueError):
                file_facts.read(tmp)

    def test_every_section_comes_from_facts(self):
        parts = file_facts.sections(self.facts[57])
        self.assertIn("social-media-optimizer-resume.docx: Word document (.docx), 2 pages", parts["what_you_get"])
        self.assertTrue(any("2 tabs (Instructions and Job Applications)" in line for line in parts["what_you_get"]))
        self.assertEqual(parts["who_for"], ["Job seekers who want a ready resume, cover letter and job tracker."])
        self.assertIn("Download product.zip from your receipt and unzip it.", parts["how_it_works"])
        self.assertFalse(any("social" in line.lower() and "media" in line.lower()
                             for line in parts["who_for"] + parts["how_it_works"]))
        self.assertEqual(file_facts.opening(self.facts[31]),
                         "A pet care expense tracker spreadsheet with 3 tabs, including Dashboard and Supplies Tracker.")

    def test_all_twelve_descriptions_pass_claims_and_lint_and_open_differently(self):
        openings = set()
        for aid, facts in self.facts.items():
            text = file_facts.description(facts)
            kept, removed = claim_check.check(text, facts)
            self.assertEqual(removed, [], aid)
            self.assertEqual(listing_lint.garble_issues(text), [], aid)
            openings.add(text.split("\n")[0])
        # Kits with the same file layout still differ by their own file names (product_name / buyer).
        self.assertGreaterEqual(len(openings), 9)


class ClaimCheck(Base):
    def removed(self, aid, text):
        return claim_check.check(text, self.facts[aid])[1]

    def test_count_claims(self):
        self.assertTrue(self.removed(90, "The pack has seven fully editable templates."))
        self.assertFalse(self.removed(90, "You get 3 files: a resume, a cover letter and a tracker."))
        self.assertFalse(self.removed(32, "The workbook has 5 tabs."))
        self.assertTrue(self.removed(32, "The workbook has 7 tabs."))
        self.assertFalse(self.removed(62, "Twelve monthly habit pages to print."))
        self.assertTrue(self.removed(62, "Thirty pages to print."))
        self.assertFalse(self.removed(90, "2 Word documents and 1 Excel workbook."))

    def test_format_claims(self):
        self.assertTrue(self.removed(89, "Includes a printable PDF, a Slides copy and PNG export presets."))
        self.assertTrue(self.removed(32, "Includes a Sheets (.gsheet) file."))
        self.assertTrue(self.removed(35, "Both spreadsheet and Sheets versions are included."))
        self.assertTrue(self.removed(17, "Print the image files to keep on the fridge."))
        self.assertFalse(self.removed(90, "Save the files and export to PDF if you need one."))
        self.assertFalse(self.removed(62, "Open the PDF in any PDF reader."))

    def test_tab_claims(self):
        out = self.removed(31, "Use the Grooming and Vet tabs to log visits.")
        self.assertIn("tab not in files: Grooming", out[0][1])
        self.assertFalse(self.removed(31, "Use the Supplies Tracker tab to log costs."))
        self.assertFalse(self.removed(17, "See the Seasonal Maintenance and Expense Tracker tabs."))

    def test_bonus_claims(self):
        self.assertTrue(self.removed(58, "Download the PDF guide and printable flashcards."))
        self.assertTrue(self.removed(35, "Includes a payment log and a cash-flow forecast."))
        self.assertTrue(self.removed(57, "A 30-day content calendar with post ideas."))
        self.assertFalse(self.removed(58, "A job tracker for every application."))

    def test_service_promises_need_the_policy_file(self):
        for line in ("7 days refund, no questions asked.", "Email support for 30 days.",
                     "Join our private community forum.", "Free lifetime updates."):
            self.assertTrue(self.removed(57, line), line)
        policy = dict(claim_check.load_policy(), refund_promise=True)
        self.assertEqual(claim_check.check("Refunds within 7 days.", self.facts[57], policy)[1], [])
        self.assertFalse(self.removed(57, "There is no refund promise beyond the store's own terms."))

    def test_policy_file_is_safe_by_default(self):
        policy = claim_check.load_policy()
        self.assertTrue(policy["personal_use_license"])
        for key in ("refund_promise", "email_support", "community", "updates"):
            self.assertIs(policy[key], False)

    def test_removal_is_whole_sentence_and_logged(self):
        text = "Track supplies. Use the Grooming and Vet tabs to log visits. Log each cost."
        kept, removed = claim_check.check(text, self.facts[31])
        self.assertEqual(kept, "Track supplies. Log each cost.")
        self.assertEqual(len(removed), 1)
        with tempfile.TemporaryDirectory() as tmp:
            db = os.path.join(tmp, "t.db")
            self.assertEqual(claim_check.record(db, "p31", removed), 1)
            import sqlite3
            with sqlite3.connect(db) as conn:
                self.assertEqual(conn.execute("SELECT COUNT(*) FROM claim_removals").fetchone()[0], 1)

    def test_live_seven_templates_gap_closed(self):
        facts = {"files": ["resume.docx", "cover-letter.docx"], "formats": ["docx"], "sheets": [], "pages": {}}
        self.assertTrue(claim_check.check("The pack has seven fully editable templates.", facts)[1])


if __name__ == "__main__":
    unittest.main()
