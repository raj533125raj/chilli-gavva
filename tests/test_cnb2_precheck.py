"""CNB-2: Drafts reach the AI council only after the no-AI pre-check; the evening card shows the pass rate."""
import datetime as dt
import os
import sys
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import guardrails
import message_diet
import product_council
import workforce
from tests.test_cnb1_titles import DRAFT  # noqa: F401

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import factory_rehearsal  # noqa: E402

GOOD = factory_rehearsal._payload(*factory_rehearsal.NEW_DRAFTS[0][1:])
THIN = "PRODUCT NAME: Families Monthly Bills Tracker Spreadsheet\nLISTING TITLE: Families Monthly Bills Tracker Spreadsheet\n"
NOW = dt.datetime.now(dt.timezone.utc)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = os.path.join(self.tmp.name, "agent_data.db")
        guardrails.connect(self.db).close()

    def add(self, payload):
        with guardrails.connect(self.db) as conn:
            return conn.execute("INSERT INTO approvals (ts, kind, title, payload, status) VALUES "
                                "(?, 'public_draft', 'Draft: Family bills (v1, llm)', ?, 'pending')",
                                (NOW.replace(tzinfo=None).isoformat(), payload)).lastrowid


class Precheck(Base):
    def test_rules_only_and_recorded(self):
        with mock.patch.object(product_council, "_ask_stage", side_effect=AssertionError("no AI")):
            self.assertEqual(product_council.precheck(GOOD, "bills", 1, self.db), [])
            reasons = product_council.precheck(THIN, "bills", 2, self.db)
        self.assertTrue(reasons)
        self.assertEqual(product_council.precheck_counts(self.db, NOW), (1, 1))

    def test_latest_outcome_per_draft(self):
        product_council.precheck(THIN, "bills", 7, self.db)
        product_council.precheck(GOOD, "bills", 7, self.db)
        self.assertEqual(product_council.precheck_counts(self.db, NOW), (1, 0))


class ReviewStep(Base):
    def run_review(self, aid):
        calls = []
        with mock.patch.object(product_council, "run_council",
                               side_effect=lambda *a, **k: calls.append(a[1]) or {"verdict": "PASS", "draft_text": a[1]}), \
                mock.patch("checker.check_draft", return_value={"score": 85, "verdict": "pass", "reasons": []}):
            result = workforce.step_review({"payload": {"approval_id": aid, "topic": "Family bills"}},
                                           {"db_path": self.db, "llm": None})
        return result, calls

    def test_failed_precheck_never_reaches_the_council(self):
        aid = self.add(THIN)
        result, calls = self.run_review(aid)
        self.assertEqual(calls, [])                         # no council AI calls
        self.assertIn(result["checker"], ("pass", "revise", "reject"))   # the checker still decides as before
        with guardrails.connect(self.db) as conn:
            self.assertEqual(conn.execute("SELECT ok FROM council_prechecks WHERE approval_id=?", (aid,)).fetchone()[0], 0)

    def test_passing_draft_reaches_the_council(self):
        aid = self.add(GOOD)
        result, calls = self.run_review(aid)
        self.assertEqual(len(calls), 1)
        self.assertEqual(result["checker"], "pass")

    def test_template_title_is_fixed_then_prechecked(self):
        aid = self.add(GOOD.replace("Families Monthly Budget Spreadsheet", "Families Budget Spreadsheet Organizing Daily Records"))
        _result, calls = self.run_review(aid)
        self.assertEqual(len(calls), 1)
        self.assertNotIn("Organizing Daily Records", calls[0])


class EveningCard(Base):
    def test_card_shows_council_pass_rate_and_precheck_stops(self):
        product_council.precheck(THIN, "bills", 3, self.db)
        product_council.precheck(GOOD, "bills", 4, self.db)
        product_council.log_debate(4, 1, "council_summary", "PASS", "ok", db_path=self.db)
        with mock.patch("notification_hours.local_now", side_effect=lambda now=None: NOW):
            text = message_diet.card("evening", self.db, NOW)
        self.assertIn("Council pass 100% (1/1)", text)
        self.assertIn("Pre-check stop 1", text)
        self.assertLessEqual(len(text.splitlines()), 6)
        self.assertEqual(text.count("Next:"), 1)


if __name__ == "__main__":
    unittest.main()
