"""CTI-1: the download wording matches what the buyer really downloads (the store's own file list):
product.zip -> "Download product.zip ... unzip it"; separate files -> "nothing to unzip"."""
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

SEPARATE = [{"name": "LICENSE.txt"}, {"name": "README.md"}, {"name": "pet-care-expense-tracker.xlsx"}]


class Delivery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.packs = truth_packs.make_all(cls.tmp.name)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_what_the_store_delivers(self):
        self.assertEqual(file_facts.delivered({"files": [{"name": "product.zip"}]}),
                         {"mode": "zip", "names": ["product.zip"]})
        self.assertEqual(file_facts.delivered({"files": SEPARATE})["mode"], "files")
        self.assertIsNone(file_facts.delivered({"files": []}))

    def test_wording_problems(self):
        files = file_facts.delivered({"files": SEPARATE})
        self.assertTrue(file_facts.delivery_problems("Download product.zip and unzip it.", files))
        self.assertEqual(file_facts.delivery_problems("Download the files from your receipt.", files), [])
        zipped = file_facts.delivered({"files": [{"name": "product.zip"}]})
        self.assertEqual(file_facts.delivery_problems("Download product.zip and unzip it.", zipped), [])
        self.assertTrue(file_facts.delivery_problems("Download bundle.zip and unzip it.", zipped))
        self.assertTrue(file_facts.delivery_problems("Click the Sheets link provided after purchase.", zipped))

    def test_sections_follow_the_delivery(self):
        facts = file_facts.read(self.packs[31])
        self.assertEqual(file_facts.sections(facts)["how_it_works"][0],
                         "Download product.zip from your receipt and unzip it.")
        facts["delivered"] = file_facts.delivered({"files": SEPARATE})
        parts = file_facts.sections(facts)
        self.assertIn("nothing to unzip", parts["how_it_works"][0])
        self.assertIn("as separate files: LICENSE.txt, README.md and pet-care-expense-tracker.xlsx", parts["faq"][0][1])
        text = file_facts.description(facts)
        self.assertEqual(file_facts.delivery_problems(text, facts["delivered"]), [])

    def test_live_repair_matches_separate_file_delivery(self):
        live = truth_packs.live_products()
        product = next(p for p in live if p["id"] == "p31")
        product["files"] = SEPARATE
        fields, reasons = listing_repairs.truth_plan(product, self.packs[31], live)
        self.assertIn("download text says zip, buyer gets separate files", reasons)
        text = listing_truth._plain(fields["description"])
        self.assertIn("nothing to unzip", text)
        self.assertNotIn("product.zip", text)

    def test_zip_delivery_keeps_zip_wording(self):
        live = truth_packs.live_products()
        product = next(p for p in live if p["id"] == "p32")
        fields, _ = listing_repairs.truth_plan(product, self.packs[32], live)
        self.assertIn("Download product.zip from your receipt and unzip it.", listing_truth._plain(fields["description"]))

    def test_readme_default_step_is_true_for_both(self):
        import product_builder
        spec = {"listing": {"title": "Pet Care Expense Tracker Spreadsheet", "description": "Track pet costs.",
                            "tags": ["pet tracker"]}, "instructions": [], "kind": "sheets"}
        facts = {"files": [], "kind": "sheets", "pages": 0, "titles": [], "headings": [], "texts": [],
                 "pdf_sizes": [], "sheets": ["Instructions"], "formulas": 0, "charts": 0, "validations": 0,
                 "csv": {}, "md": {}, "page_items": [], "contents": [], "folder": ""}
        product_builder._buyer_listing(spec, facts, [])
        self.assertNotIn("extract the archive", spec["instructions"][0])
        self.assertIn("if you downloaded product.zip, unzip it first", spec["instructions"][0])


if __name__ == "__main__":
    unittest.main()
