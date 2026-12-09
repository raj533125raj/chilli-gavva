"""CTF-1: a page that talks about another topic than its files (pack-57: social media page, resume files) is
detected and relisted as what the files really are, through the guarded repair path (truth_plan)."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("CHILLI_TEST", "1")

import file_facts  # noqa: E402
import listing_repairs  # noqa: E402
import listing_truth  # noqa: E402
import truth_packs  # noqa: E402


class Mismatch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.packs = truth_packs.make_all(cls.tmp.name)
        cls.facts = {aid: file_facts.read(path) for aid, path in cls.packs.items()}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_pack57_page_is_social_media_files_are_resume_kit(self):
        page = next(r[6] for r in truth_packs.PACKS if r[0] == 57)
        self.assertEqual(listing_truth.topic_mismatch(page, self.facts[57]), ["social media"])

    def test_shared_name_prefix_is_not_evidence(self):
        # The file names start with "social-media-optimizer-": that prefix does not make it a social media kit.
        self.assertNotIn("social media", file_facts.core_evidence(self.facts[57]))
        self.assertIn("resume", file_facts.core_evidence(self.facts[57]))

    def test_honest_pages_are_not_flagged(self):
        self.assertEqual(listing_truth.topic_mismatch(
            "A resume and cover letter in Word, plus a job application tracker. Add your LinkedIn link to the "
            "resume header.", self.facts[57]), [])
        self.assertEqual(listing_truth.topic_mismatch(
            "Track pet supplies and costs in one spreadsheet.", self.facts[31]), [])
        self.assertEqual(listing_truth.topic_mismatch(file_facts.description(self.facts[32]), self.facts[32]), [])

    def test_other_mismatches(self):
        self.assertTrue(listing_truth.topic_mismatch(
            "Plan your wedding: guest list, bride checklist and wedding budget.", self.facts[62]))
        self.assertTrue(listing_truth.topic_mismatch("A meal plan with recipes and a grocery list.", self.facts[70]))

    def test_relist_as_what_the_files_are(self):
        live = truth_packs.live_products()
        product = next(p for p in live if p["id"] == "p57")
        fields, reasons = listing_repairs.truth_plan(product, self.packs[57], live)
        self.assertIn("page talks about social media, files are not", reasons)
        self.assertIn("Resume", fields["name"])
        self.assertNotIn("Applicants", fields["name"])
        text = listing_truth._plain(fields["description"]).lower()
        for gone in ("social media profiles", "content calendar", "hashtags", "analytics", "community", "refund"):
            self.assertNotIn(gone, text)
        self.assertIn("social-media-optimizer-resume.docx", text)     # real file names stay as they are
        self.assertIn("cover letter", text)
        self.assertEqual(listing_truth.topic_mismatch(fields["description"], self.facts[57]), [])

    def test_clean_listing_gets_no_plan(self):
        facts = self.facts[62]
        product = {"id": "p62", "name": listing_truth.true_title(facts),
                   "description": "<p>" + file_facts.description(facts).replace("\n\n", "</p><p>") + "</p>"}
        self.assertEqual(listing_repairs.truth_plan(product, self.packs[62], [product]), ({}, []))


if __name__ == "__main__":
    unittest.main()
