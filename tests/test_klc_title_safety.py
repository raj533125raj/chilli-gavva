import unittest
import title_safety
import mockups


class TitleSafetyTests(unittest.TestCase):
    def test_brand_as_product_name_is_blocked_and_rewritten(self):
        title = "Notion Budget Planner for Students"
        safe, issues = title_safety.sanitize_title(title)
        self.assertTrue(issues)
        self.assertNotIn("Notion", safe)
        self.assertIn("Planner", safe)

    def test_brand_allowed_in_for_context(self):
        title = "Budget Planner for Notion Users"
        safe, issues = title_safety.sanitize_title(title)
        self.assertEqual(issues, [])
        self.assertEqual(safe, title)

    def test_medical_and_hype_blocked(self):
        for title in ("Cure Anxiety Planner", "Best #1 Guaranteed Budget Tracker"):
            safe, issues = title_safety.sanitize_title(title)
            self.assertTrue(issues)
            self.assertTrue(safe == "" or "cure" not in safe.lower())

    def test_claim_text_strips_markdown_and_unproven_claims(self):
        text = "Includes **charts** and MRR tracker and CurrencyRates tab and stickers."
        cleaned = title_safety.sanitize_claim_text(text, evidence=["pdf", "pages", "planner"])
        self.assertNotIn("**", cleaned)
        self.assertNotIn("MRR", cleaned)
        self.assertNotIn("CurrencyRates", cleaned)
        self.assertNotIn("stickers", cleaned.lower())

    def test_mockups_plain_strips_markdown(self):
        self.assertEqual(mockups.plain("**Bold** and *italic* and `code`"), "Bold and italic and code")


if __name__ == "__main__":
    unittest.main()
