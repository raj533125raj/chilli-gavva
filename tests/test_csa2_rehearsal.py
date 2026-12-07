"""CC-BIG-6 CSA-2: 7-day live-shaped rehearsal + Drafts checked while the AI was down are re-checked, not rejected."""
import datetime as dt
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import auto_approve
import guardrails
import workforce

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import csa2_rehearsal  # noqa: E402

UNAVAILABLE = ("score 82/100 (checklist v2) | Checker: 84/100 | CHECKER: unavailable (checklist only) | "
               "top: Clear audience and features")


class Rehearsal(unittest.TestCase):
    def test_seven_live_shaped_days_pass_the_bar(self):
        with tempfile.TemporaryDirectory() as temp:
            report = csa2_rehearsal.rehearse(temp)
        self.assertGreaterEqual(report["drafts"], 7, report)
        self.assertGreaterEqual(report["approve_rate"], 0.5, report)
        self.assertEqual(report["format_cannot_make"], 0, report)
        self.assertEqual(report["generic_titles"], [], report)
        self.assertEqual(report["reused_titles"], [], report)
        # Even with the worst AI (only live reject shapes), nothing was written as a near copy or filler.
        self.assertFalse(any("Organizing" in t or "Mobile App" in t for t in report["titles"]), report["titles"])


class CheckerDownWait(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db = str(Path(temp.name) / "robot.db")
        self.now = dt.datetime.now(dt.timezone.utc)
        self.aid = guardrails.request_approval("public_draft", "Draft: [Budget Sheets Agent] couples budget (v1, rules)",
                                               "PRODUCT NAME: Couples Shared Bills Budget Spreadsheet\n", db_path=self.db)
        guardrails.set_review(self.aid, UNAVAILABLE, self.db)

    def _age(self, hours):
        with guardrails.connect(self.db) as conn:
            conn.execute("UPDATE approvals SET ts=? WHERE id=?",
                         ((self.now - dt.timedelta(hours=hours)).isoformat(), self.aid))

    def test_unavailable_checker_waits_then_rejects_honestly_after_72h(self):
        self._age(30)
        report = auto_approve.waiting_report(self.db, self.now)
        self.assertEqual(report["drafts"][0]["why"], "checker_wait")
        self.assertIn("AI checker down", report["drafts"][0]["why_text"])
        self.assertEqual(auto_approve.auto_decide_drafts(self.db, self.now), [])
        self.assertEqual(guardrails.get_approval(self.aid, self.db)["status"], "pending")
        self._age(73)
        rows = auto_approve.auto_decide_drafts(self.db, self.now)
        self.assertEqual(rows[0]["action"], "rejected")
        with guardrails.connect(self.db) as conn:
            reason = conn.execute("SELECT reason FROM approvals WHERE id=?", (self.aid,)).fetchone()[0]
        self.assertEqual(reason, "checker problem")
        self.assertNotIn("Buyer details", reason)

    def test_real_checker_revise_still_rejects_at_24h(self):
        guardrails.set_review(self.aid, UNAVAILABLE.replace("unavailable (checklist only)", "REVISE (AI 60)"), self.db)
        self._age(30)
        rows = auto_approve.auto_decide_drafts(self.db, self.now)
        self.assertEqual(rows[0]["action"], "rejected")

    def test_recheck_is_queued_once_per_three_hours_and_runs_the_review(self):
        workforce._mark_recheck(self.aid, self.db, self.now - dt.timedelta(hours=1))   # the review just ran
        self.assertEqual(workforce.requeue_unavailable_reviews(self.db, self.now), [])
        self.assertEqual(workforce.requeue_unavailable_reviews(self.db, self.now + dt.timedelta(hours=2)), [self.aid])
        self.now += dt.timedelta(hours=2)
        self.assertEqual(workforce.requeue_unavailable_reviews(self.db, self.now), [])   # already queued
        with workforce.connect(self.db) as conn:
            conn.execute("UPDATE tasks SET status='done'")
        self.assertEqual(workforce.requeue_unavailable_reviews(self.db, self.now + dt.timedelta(hours=1)), [])
        self.assertEqual(workforce.requeue_unavailable_reviews(self.db, self.now + dt.timedelta(hours=4)), [self.aid])
        with workforce.connect(self.db) as conn:
            payload = conn.execute("SELECT payload FROM tasks WHERE status='queued'").fetchone()[0]
        self.assertIn('"topic": "[Budget Sheets Agent] couples budget"', payload)
        self.assertIn('"recheck": true', payload)

    def test_run_once_rechecks_with_the_ai_back(self):
        calls = []

        def ai(prompt, size=None):
            calls.append(prompt)
            if "QA Checker" in prompt:
                return '{"score": 80, "verdict": "pass", "issues": []}'
            return None
        with patch("rest_window.in_rest_window", return_value=False):
            workforce.run_once(max_tasks=3, db_path=self.db, llm=ai)
        self.assertTrue(any("QA Checker" in c for c in calls))
        self.assertNotIn("unavailable", guardrails.get_approval(self.aid, self.db)["review"])


if __name__ == "__main__":
    unittest.main()
