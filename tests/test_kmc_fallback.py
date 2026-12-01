"""KMC fallback: if model never returns valid JSON, build a minimal spec from the draft."""
import json
import tempfile
import unittest
from pathlib import Path

import guardrails
import product_builder as pb


BUDGET_DRAFT = """PRODUCT NAME: Simple Budget Tracker
BUYER: people who want a calm monthly view
PRICE: $7
PLATFORM: Gumroad
WHAT'S INSIDE: Instructions tab, Income tab, Expenses tab
HOW TO USE: Make a copy and type numbers.
LISTING TITLE: Simple Budget Tracker for Google Sheets
LISTING DESCRIPTION: A simple monthly budget spreadsheet for Google Sheets. Track income and expenses in one place.
SEARCH TAGS: budget, google sheets, expense tracker, monthly, spreadsheet
"""


class KMCFallbackTests(unittest.TestCase):
    def test_invalid_json_reply_uses_draft_fallback(self):
        calls = []
        def ask(prompt):
            calls.append(prompt)
            return "totally not json at all"
        spec, reason = pb.request_spec(ask, "Budget Sheets Agent", BUDGET_DRAFT)
        self.assertIsNone(reason, reason)
        self.assertIsNotNone(spec)
        self.assertIn("Budget", spec["name"] + " " + spec["listing"].get("title", ""))
        self.assertTrue(spec.get("sheets"))

    def test_no_reply_still_ai_down(self):
        def ask(prompt):
            return None
        spec, reason = pb.request_spec(ask, "Budget Sheets Agent", BUDGET_DRAFT)
        self.assertIsNone(spec)
        self.assertEqual(reason, pb.AI_DOWN)


if __name__ == "__main__":
    unittest.main()
