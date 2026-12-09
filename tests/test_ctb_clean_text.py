"""CTB-1 / CTB-2: honest compatibility lines stay, brands go only where they are our product name, and every
garbled sentence a buyer saw on the live store (Cowork, 9 Dec) is blocked by the listing lint."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("CHILLI_TEST", "1")

import listing_lint  # noqa: E402
import title_safety  # noqa: E402

# Broken sentences copied from the public pages (no prices).
LIVE_GARBLED = [
    "Purchase the product on and download.",
    "Templates for, Twitter,,, and personal websites.",
    "Works in PDF, Docs,, and spreadsheet.",
    "This product does not interviews or job placements.",
    "The line summaries shows your total.",
    "The line summaries updates when you add a row.",
    "The Overview overview provides a summary.",
    "Replace all placeholder text (e.g. [Name], [Phone], []).",
    "Download the product package from.",
]


class CleanBrandText(unittest.TestCase):
    def test_compatibility_lines_stay(self):
        for line in ("Works in Microsoft Word.", "Open in Google Sheets.", "Open in Google Docs, Word and PDF.",
                     "Works in PDF, Google Docs, Canva, and Excel.", "Import a copy into Google Sheets.",
                     "Templates for LinkedIn, Twitter, Instagram, Facebook, and personal websites."):
            self.assertEqual(title_safety.sanitize_claim_text(line), line)

    def test_brand_as_our_product_name_goes_without_a_gap(self):
        self.assertEqual(title_safety.clean_brand_text("The GoodNotes planner."), "The planner.")
        self.assertEqual(title_safety.clean_brand_text("The Excel Budget Template for families."),
                         "The Budget Template for families.")
        self.assertEqual(title_safety.clean_brand_text("Google Sheets Subscription Tracker for Busy Parents"),
                         "Subscription Tracker for Busy Parents")

    def test_store_name_never_leaves_an_empty_slot(self):
        self.assertEqual(title_safety.clean_brand_text("Purchase the product on Gumroad and download."),
                         "Purchase the product and download.")
        self.assertEqual(title_safety.clean_brand_text("Download the files from your Gumroad receipt or library."),
                         "Download the files from your receipt or library.")
        out = title_safety.clean_brand_text("Also sold on Etsy and Gumroad today.")
        self.assertEqual(out, "Also sold today.")

    def test_lowercase_word_is_not_a_brand(self):
        self.assertEqual(title_safety.sanitize_claim_text("Write a 50-word bio in your own words."),
                         "Write a 50-word bio in your own words.")
        self.assertEqual(title_safety.title_issues("Word Search Puzzle Pages"), ["brand name used as product name: Word"])
        self.assertEqual(title_safety.title_issues("Fifty word prompts"), [])

    def test_honest_negations_are_never_cut(self):
        for line in ("This product does not guarantee interviews or job placements.",
                     "This is not medical advice.", "It does not diagnose or treat anything."):
            self.assertEqual(title_safety.sanitize_claim_text(line), line)
        self.assertEqual(title_safety.sanitize_claim_text("The best budget tracker."), "The budget tracker.")

    def test_unproven_claim_takes_its_whole_sentence(self):
        out = title_safety.sanitize_claim_text("A line chart summary shows totals. Log each bill.", evidence=["xlsx"])
        self.assertEqual(out, "Log each bill.")

    def test_builder_text_keeps_compat_lines_and_titles_stay_brand_free(self):
        import product_builder
        spec = {"listing": {"title": "Google Sheets Subscription Tracker for Excel Users",
                            "description": "Purchase the product on Gumroad and download. Open the template in "
                                           "Google Sheets. Works in PDF, Google Docs, Canva, and Excel.",
                            "tags": ["subscription tracker", "notion planner"]},
                "instructions": ["Open in Microsoft Word."], "kind": "sheets"}
        facts = {"files": [], "kind": "sheets", "pages": 0, "titles": [], "headings": [], "texts": [],
                 "pdf_sizes": [], "sheets": ["Instructions"], "formulas": 0, "charts": 0, "validations": 0,
                 "csv": {}, "md": {}, "page_items": [], "contents": [], "folder": ""}
        product_builder._buyer_listing(spec, facts, [])
        listing = spec["listing"]
        self.assertIn("Purchase the product and download.", listing["description"])
        self.assertIn("Open the template in Google Sheets.", listing["description"])
        self.assertIn("Works in PDF, Google Docs, Canva, and Excel.", listing["description"])
        self.assertNotRegex(listing["title"], r"(?i)google|excel|sheets for")
        self.assertTrue(listing["title"].startswith("Subscription Tracker"))
        self.assertNotIn("notion planner", listing["tags"])


class GarbleLint(unittest.TestCase):
    def test_every_live_garbled_sentence_fails(self):
        for line in LIVE_GARBLED:
            self.assertTrue(listing_lint.garble_issues(line), line)

    def test_clean_sentences_pass(self):
        for line in ("Log in and start.", "Fill in or print, and so on.", "Open in Google Sheets and print on A4.",
                     "This product does not guarantee interviews or job placements.", "That that is fine."):
            self.assertEqual(listing_lint.garble_issues(line), [], line)

    def test_quality_gate_fails_on_garble_and_allows_compat_line(self):
        base = ("Title: Subscription Cost Tracker Spreadsheet with Renewal Calendar\n\nDescription:\n"
                + "Track every streaming app and gym in one place. " * 8 + "{extra}\n\n"
                "What you get:\n- subscription-tracker.xlsx (4 sheets)\n\nHow to use:\nOpen the file and add rows.\n\n"
                "License:\nPersonal use only.\n\nTags: subscription tracker, bill tracker, budget sheet\n")
        ok = dict((n, lvl) for n, lvl, _ in listing_lint.quality_checks(base.format(extra="Works in Microsoft Excel.")))
        self.assertEqual(ok["brands"], "PASS")
        self.assertEqual(ok["clean text"], "PASS")
        bad = dict((n, lvl) for n, lvl, _ in listing_lint.quality_checks(base.format(extra="Purchase the product on and download.")))
        self.assertEqual(bad["clean text"], "FAIL")
        store = dict((n, lvl) for n, lvl, _ in listing_lint.quality_checks(base.format(extra="Buy it on Gumroad today.")))
        self.assertEqual(store["brands"], "FAIL")
        product = dict((n, lvl) for n, lvl, _ in listing_lint.quality_checks(base.format(extra="The Excel tracker helps.")))
        self.assertEqual(product["brands"], "FAIL")

    def test_misused_brands(self):
        self.assertEqual(listing_lint.misused_brands("Works in Microsoft Excel. Open in Google Sheets."), [])
        self.assertEqual(listing_lint.misused_brands("The Notion planner."), ["Notion"])


if __name__ == "__main__":
    unittest.main()
