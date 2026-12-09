"""CTA-1: the six live listing problems (Cowork read of the public store, 9 Dec) as tests.

Each test copies only the broken sentence (never prices). Tests marked expectedFailure are the gaps
the later CC-BIG-9 paths close; each path removes the marker when it fixes its problem.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("CHILLI_TEST", "1")

import title_safety  # noqa: E402


def _facts(**extra):
    base = {"files": [], "kind": "sheets", "pages": 0, "titles": [], "headings": [], "texts": [],
            "pdf_sizes": [], "sheets": ["Instructions"], "formulas": 0, "charts": 0, "validations": 0,
            "csv": {}, "md": {}, "page_items": [], "contents": [], "folder": ""}
    base.update(extra)
    return base


def _builder_description(text):
    import product_builder
    spec = {"listing": {"title": "Subscription Cost Monitor for Busy Parents", "description": text,
                        "tags": ["subscription tracker"]}, "instructions": ["Open the file."], "kind": "sheets"}
    product_builder._buyer_listing(spec, _facts(), [])
    return title_safety.sanitize_claim_text(spec["listing"]["description"])


class Problem1Garbled(unittest.TestCase):
    """Root causes: product_builder._buyer_listing deletes brand words (pin_ready.BRAND_CHECK.sub('')) and
    title_safety.sanitize_claim_text swaps Word -> 'document editor' and deletes 'guarantee' in a negation."""

    def test_purchase_on_gumroad_never_becomes_on_and(self):
        out = _builder_description("Purchase the product on Gumroad and download the files.")
        self.assertNotIn("on and", out)

    def test_brand_list_never_leaves_empty_commas(self):
        out = _builder_description("Templates for LinkedIn, Twitter, Instagram, Facebook, and personal websites.")
        self.assertNotRegex(out, r",\s*,|for\s*,")

    def test_honest_word_line_is_not_document_editor(self):
        out = title_safety.sanitize_claim_text("Open in Google Docs, Word and PDF.")
        self.assertNotIn("document editor", out)

    def test_negated_guarantee_is_not_cut(self):
        out = title_safety.sanitize_claim_text("This product does not guarantee interviews or job placements.")
        self.assertNotIn("does not interviews", out)

    def test_lint_catches_garbled_sentences(self):
        import listing_lint
        bad = "Purchase the product on and download. Works in PDF, Docs,, and spreadsheet."
        self.assertTrue(listing_lint.garble_issues(bad))


class Problem2TitlesThatLie(unittest.TestCase):
    """title_truth.truth_reasons already catches these at autolist/retitle time (CSB-1); the owner's manual
    sell-test kit (selltest_listings.PROFILES) still gives every 'sheets' pack the same 'Budget Spreadsheet'."""

    def test_selltest_profile_keyword_is_not_family_budget_for_every_sheet(self):
        import listing_truth
        facts = {"files": ["pet-care-expense-tracker.xlsx"], "sheets": ["Instructions", "Dashboard", "Supplies Tracker"],
                 "formats": ["xlsx"], "topic": "pet care expense tracker"}
        self.assertNotIn("Families Budget", listing_truth.true_title(facts))

    def test_title_truth_flags_families_budget_on_event_planner(self):
        import tempfile
        import zipfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp:
            pack = Path(tmp) / "35-event-planner"
            pack.mkdir()
            (pack / "README.md").write_text("# Event Planner Budget Tracker\n")
            with zipfile.ZipFile(pack / "product.zip", "w") as z:
                z.writestr("event-planner-budget-tracker.xlsx", b"x")
            import title_truth
            self.assertTrue(title_truth.truth_reasons("Freelancers Budget Spreadsheet Template", pack))


class Problem3ClaimsNotInFiles(unittest.TestCase):
    def test_seven_templates_with_two_files(self):
        import claim_check
        facts = {"files": ["resume.docx", "cover-letter.docx"], "formats": ["docx"], "sheets": [], "pages": {}}
        kept, removed = claim_check.check("The pack has seven fully editable templates.", facts)
        self.assertTrue(removed)


class Problem4PageVsFiles(unittest.TestCase):
    def test_social_media_page_for_resume_files(self):
        import listing_truth
        facts = {"files": ["social-media-optimizer-resume.docx", "social-media-optimizer-cover-letter.docx",
                           "social-media-optimizer-job-tracker.xlsx"], "formats": ["docx", "xlsx"],
                 "sheets": ["Instructions", "Job Applications"], "topic": "resume cover letter job tracker"}
        text = "Templates for social media profiles, a 30-day content calendar with post ideas and hashtags."
        self.assertTrue(listing_truth.topic_mismatch(text, facts))


class Problem5SameOpening(unittest.TestCase):
    def test_same_first_sentence_on_two_listings(self):
        import listing_truth
        line = "Scattered records make your next financial check harder than it needs to be."
        rows = [{"id": "a", "name": "Pet Expense Tracker", "description": line + " Pets."},
                {"id": "b", "name": "Subscription Tracker", "description": line + " Subs."}]
        self.assertTrue(listing_truth.uniqueness_problems(rows))


class Problem6PublicCount(unittest.TestCase):
    def test_public_page_count_compared_with_api(self):
        import public_store
        html = '<a href="https://example.gumroad.com/l/pack-31">x</a>'
        self.assertEqual(public_store.visible_permalinks(html), {"pack-31"})


# Mark the gaps that later paths close. A path removes a name from this list when it fixes it.
GAPS = [
    (Problem1Garbled, "test_purchase_on_gumroad_never_becomes_on_and"),
    (Problem1Garbled, "test_brand_list_never_leaves_empty_commas"),
    (Problem1Garbled, "test_honest_word_line_is_not_document_editor"),
    (Problem1Garbled, "test_negated_guarantee_is_not_cut"),
    (Problem1Garbled, "test_lint_catches_garbled_sentences"),
    (Problem2TitlesThatLie, "test_selltest_profile_keyword_is_not_family_budget_for_every_sheet"),
    (Problem3ClaimsNotInFiles, "test_seven_templates_with_two_files"),
    (Problem4PageVsFiles, "test_social_media_page_for_resume_files"),
    (Problem5SameOpening, "test_same_first_sentence_on_two_listings"),
    (Problem6PublicCount, "test_public_page_count_compared_with_api"),
]
for _cls, _name in GAPS:
    setattr(_cls, _name, unittest.expectedFailure(getattr(_cls, _name)))
del _cls, _name


if __name__ == "__main__":
    unittest.main()
