"""P1-B-1: council 50% -> pass on complete AI-styled Drafts, rules unchanged. Temporary folders only."""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import draft_labels
import draft_quality
import product_council
import qa_checklist

AI_DRAFT = """**PRODUCT NAME:** Freelancers Invoice Follow-Up Tracker Spreadsheet
**BUYER:** Freelancers who send invoices to several clients. Unpaid invoices are easy to miss.
**PRICE:** [amount] (owner decides)
**WHAT'S INSIDE:**
- Tab 1 Invoices (Columns: Invoice, Client, Amount, Due Date, Status)
- Tab 2 Follow-Ups (Columns: Date, Client, Invoice, Next Step)
- Tab 3 Monthly Totals (Columns: Month, Invoiced Amount, Paid Amount, Notes)
## How To Use
1. Make a copy of the workbook.
2. Replace the example rows.
3. Check totals weekly.
**LISTING TITLE:** Freelancers Invoice Follow-Up Tracker Spreadsheet - XLSX
**LISTING DESCRIPTION:** Unpaid invoices are easy to miss when they live in emails. This spreadsheet keeps them in one place for freelancers.
**SEARCH TAGS:** #invoicetracker #freelancer #overdueinvoices #googlesheets #clientpayments
**FILE FORMAT:** XLSX (opens in Google Sheets and Excel)
**PAGES:** 4 tabs
**ORIENTATION:** Landscape
**LICENSE:** Personal use only
**DELIVERY:** Instant download
FORMAT: sheets
"""


class Labels(unittest.TestCase):
    def test_styled_labels_become_fixed_labels_and_words_stay(self):
        fixed = draft_labels.normalize(AI_DRAFT)
        self.assertIn("WHAT'S INSIDE:\n- Tab 1 Invoices", fixed)
        self.assertIn("HOW TO USE:\n1. Make a copy", fixed)
        self.assertIn("BUYER: Freelancers who send invoices", fixed)
        self.assertNotIn("**", fixed)
        strip = lambda t: [l.split(":", 1)[-1].strip(" *#") for l in t.splitlines()]  # noqa: E731
        self.assertEqual(strip(fixed), strip(AI_DRAFT.replace("## How To Use", "HOW TO USE:")))

    def test_plain_sentences_are_not_labels(self):
        for line in ("Buyer details matter here.", "Pages are printable.", "Format your notes freely."):
            self.assertEqual(draft_labels.normalize(line), line)

    def test_copy_rules_unchanged_but_read_the_fixed_labels(self):
        self.assertIn("missing named contents", draft_quality.validate(AI_DRAFT))      # the rule is the same
        self.assertNotIn("missing named contents", draft_quality.validate(draft_labels.normalize(AI_DRAFT)))

    def test_guide_line_only_when_missing_and_buildable(self):
        added = draft_labels.add_guide_line(AI_DRAFT)
        self.assertIn("A Start here guide explains the intended buyer", added)
        self.assertIn("try Invoices, then replace the example", added)
        self.assertEqual(draft_labels.add_guide_line(added), added)                    # once
        no_format = AI_DRAFT.replace("FORMAT: sheets\n", "")
        self.assertNotIn("Start here", draft_labels.add_guide_line(no_format))


class Council(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db = os.path.join(temp.name, "c.db")
        for target, value in (("guardrails.is_killed", False), ("rest_window.in_rest_window", False),
                              ("guardrails.can_call_llm", True), ("product_council._budget_mode", "normal")):
            patch = mock.patch(target, return_value=value)
            patch.start()
            self.addCleanup(patch.stop)

    def test_precheck_passes_complete_ai_styled_draft(self):
        self.assertEqual(product_council.precheck(AI_DRAFT, "invoice tracker", None, self.db), [])

    def test_precheck_still_stops_a_draft_without_contents(self):
        empty = AI_DRAFT.split("**WHAT'S INSIDE:**")[0] + AI_DRAFT.split("## How To Use")[1]
        self.assertIn("missing named contents", product_council.precheck(empty, "invoice", None, self.db))

    def test_council_passes_pending_ai_draft_without_ai(self):
        written = draft_labels.add_guide_line(AI_DRAFT)          # writer side (P1-HANDOFF-draft-guide-line)
        result = product_council.run_council(None, written, "invoice tracker", ctx={"llm": lambda *a, **k: None},
                                             db_path=self.db)
        self.assertEqual(result["verdict"], "PASS", result)
        self.assertEqual(result["draft_text"], draft_labels.normalize(written))   # the council adds nothing

    def test_council_returns_the_draft_it_judged(self):
        result = product_council.run_council(None, AI_DRAFT, "invoice", ctx={"llm": lambda *a, **k: None},
                                             db_path=self.db, max_rounds=1)
        self.assertNotIn("Start here", result["draft_text"])

    def test_false_claim_still_retries(self):
        risky = AI_DRAFT.replace("Unpaid invoices are easy to miss.", "Designed by finance experts.")
        result = product_council.run_council(None, risky, "invoice", ctx={"llm": lambda *a, **k: None},
                                             db_path=self.db, max_rounds=1)
        self.assertNotEqual(result["verdict"], "PASS")

    def test_twenty_real_like_drafts_reach_80_percent(self):
        import p1_council_reasons
        report = p1_council_reasons.run(20)
        self.assertEqual(report["drafts"], 20)
        self.assertGreaterEqual(report["passed"] / report["drafts"], 0.8, report["reasons"])
        before = p1_council_reasons.run(20, handoff=False)       # labels fixed in the council, no writer handoff
        self.assertGreaterEqual(before["passed"], 10)


if __name__ == "__main__":
    unittest.main()
