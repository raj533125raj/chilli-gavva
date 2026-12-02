"""CNB-1: BIG-14 title rules are active on the LIVE path, before the council.

Live 2 Dec: "Draft #139 auto-rejected: Buyer details inka ready kaaledu. Families Budget Spreadsheet Organizing
Daily Records". Two bypasses found:
1. step_review sent every Draft straight to the council; only the writer checked titles, so Drafts written
   before the rules (#128-#130, #139) and the approved queue never met them;
2. every owner surface replaced an agent Draft's title with a per-format template title that itself was
   the filler "Families Budget Spreadsheet Organizing Daily Records" (buyer_check.TITLES / owner_titles).
"""
import os
import tempfile
import unittest
from unittest import mock

import buyer_check
import draft_titles
import guardrails
import product_council
import product_pipeline
import workforce
from owner_titles import owner_title

DRAFT = """PRODUCT NAME: {title}
BUYER: {buyer}
PRICE: [amount]
PLATFORM: Gumroad
FILE FORMAT: {fmt}
WHAT'S INSIDE: {inside}
HOW TO USE: Step 1 download. Step 2 open it. Step 3 replace the sample rows with your own items.
LISTING TITLE: {title}
LISTING DESCRIPTION: A calm, clean file for one task. Replace the sample rows with your own items. Personal use only.
SEARCH TAGS: budget, bills, spreadsheet, family, planner
"""
D139 = DRAFT.format(title="Families Budget Spreadsheet Organizing Daily Records", buyer="families who pay monthly bills",
                    fmt="XLSX", inside="Tab 1 Monthly Budget (Columns: Category, Planned, Actual), Tab 2 Bills (Columns: Bill, Due Date, Status)")
D128 = DRAFT.format(title="Freelancers Work Spreadsheet Organizing Daily Records", buyer="freelancers who send invoices",
                    fmt="XLSX", inside="Tab 1 Invoices (Columns: Client, Amount, Due Date, Status)")
D129 = DRAFT.format(title="Families Budget Spreadsheet for Remote Creators", buyer="families planning a monthly budget",
                    fmt="Google Sheets", inside="Tab 1 Budget (Columns: Category, Planned, Actual)")
D130 = DRAFT.format(title="Budget Sheet", buyer="students on a small monthly budget", fmt="XLSX",
                    inside="Tab 1 Expenses (Columns: Item, Amount, Date)")
HOPELESS = DRAFT.format(title="Organizing Daily Records", buyer="", fmt="", inside="records")


def titles(text):
    return draft_titles.field(text, ("PRODUCT NAME",)), draft_titles.field(text, ("LISTING TITLE",))


class Rewrite(unittest.TestCase):
    def test_live_shapes_get_buyer_job_and_format(self):
        expected = {id(D139): "Families", id(D128): "Freelancers", id(D129): "Families", id(D130): "Students"}
        for draft in (D139, D128, D129, D130):
            fixed, changed, problems = draft_titles.fix_titles(draft)
            self.assertTrue(changed)
            self.assertEqual(problems, [])
            self.assertEqual(draft_titles.validate(fixed), [], fixed)
            for title in titles(fixed):
                self.assertNotIn("Organizing Daily Records", title)
                self.assertNotIn("Remote Creators", title)
                self.assertTrue(title.startswith(expected[id(draft)]), title)
        self.assertEqual(titles(draft_titles.fix_titles(D139)[0])[0], "Families Budget & Bills Spreadsheet")
        self.assertIn("Invoice", titles(draft_titles.fix_titles(D128)[0])[0])

    def test_good_title_is_untouched_and_hopeless_one_is_dropped(self):
        good = D139.replace("Families Budget Spreadsheet Organizing Daily Records", "Families Monthly Bills Tracker Spreadsheet")
        self.assertEqual(draft_titles.fix_titles(good), (good, False, []))
        fixed, changed, problems = draft_titles.fix_titles(HOPELESS)
        self.assertFalse(changed)
        self.assertTrue(problems)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = os.path.join(self.tmp.name, "agent_data.db")
        guardrails.connect(self.db).close()

    def add(self, payload, status="pending", title="Draft: [Budget Sheets Agent] Family budget (v3, llm)"):
        with guardrails.connect(self.db) as conn:
            return conn.execute("INSERT INTO approvals (ts, kind, title, payload, review, status) VALUES "
                                "('2026-12-01T00:00:00','public_draft',?,?,'Checker: 84/100 | CHECKER: PASS',?)",
                                (title, payload, status)).lastrowid


class LivePathBeforeCouncil(Base):
    def test_review_step_rewrites_before_the_council(self):
        aid = self.add(D139)
        seen = []

        def council(approval_id, text, *a, **k):
            seen.append(text)
            raise RuntimeError("stop after council input is known")
        with mock.patch.object(product_council, "run_council", side_effect=council), \
                mock.patch.object(product_council, "precheck", return_value=[]):   # CNB-2 gate tested on its own
            with self.assertRaises(RuntimeError):
                workforce.step_review({"payload": {"approval_id": aid, "topic": "Family budget"}},
                                      {"db_path": self.db, "llm": None})
        self.assertNotIn("Organizing Daily Records", seen[0])
        self.assertIn("PRODUCT NAME: Families Budget & Bills Spreadsheet", seen[0])
        self.assertIn("Families Budget & Bills Spreadsheet", guardrails.get_approval(aid, self.db)["payload"])

    def test_review_step_drops_a_draft_it_cannot_fix_without_the_council(self):
        aid = self.add(HOPELESS)
        with mock.patch.object(product_council, "run_council", side_effect=AssertionError("no council")):
            result = workforce.step_review({"payload": {"approval_id": aid, "topic": "x"}}, {"db_path": self.db})
        self.assertEqual(result["checker"], "dropped")
        with guardrails.connect(self.db) as conn:
            status, reason = conn.execute("SELECT status, reason FROM approvals WHERE id=?", (aid,)).fetchone()
        self.assertEqual(status, "rejected")
        self.assertIn("Template title", reason)

    def test_approved_queue_rewrites_before_the_council(self):
        aid = self.add(D128, status="approved")
        seen = []
        with mock.patch.object(product_pipeline, "_allowed", return_value=True), \
                mock.patch.object(product_council, "get_council_summary", return_value=None), \
                mock.patch.object(product_council, "review_approved",
                                  side_effect=lambda a, text, *x, **k: seen.append(text) or
                                  {"verdict": "NEEDS YOU", "status": "rejected", "reason": "x"}), \
                mock.patch("notify.send", return_value=True):
            product_pipeline.run_pending(db_path=self.db, out_dir=os.path.join(self.tmp.name, "p"),
                                         llm=lambda *a, **k: "", day="2026-12-02", notify_fn=lambda t: None)
        self.assertTrue(seen)
        self.assertNotIn("Organizing Daily Records", seen[0])
        self.assertEqual(draft_titles.validate(seen[0]), [])


class OwnerSurfaces(Base):
    def test_owner_title_shows_the_drafts_own_title(self):
        fixed = draft_titles.fix_titles(D139)[0]
        shown = owner_title({"title": "Draft: [Budget Sheets Agent] Family budget (v3, llm)", "payload": fixed,
                             "kind": "public_draft"})
        self.assertIn("Families Budget & Bills Spreadsheet", shown)

    def test_template_titles_are_never_filler(self):
        for kind, title in buyer_check.TITLES.items():
            self.assertFalse(draft_titles.FILLER.search(title), kind)
        shown = owner_title({"title": "Draft: [Budget Sheets Agent] x (v1, llm)", "payload": HOPELESS,
                             "kind": "public_draft"})
        self.assertNotIn("Organizing Daily Records", shown)

    def test_auto_reject_card_names_the_real_title(self):
        import auto_approve
        fixed = draft_titles.fix_titles(D139)[0]
        line = auto_approve.owner_title({"title": "Draft: [Budget Sheets Agent] Family budget (v3, llm)",
                                         "payload": fixed, "kind": "public_draft"})
        self.assertNotIn("Organizing Daily Records", line)


if __name__ == "__main__":
    unittest.main()
