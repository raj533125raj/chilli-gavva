import datetime as dt
import os
import tempfile
import unittest
from unittest import mock

import auto_approve
import draft_writer
import guardrails

NOW = dt.datetime(2026, 12, 28, 9, tzinfo=dt.timezone.utc)


class LookedTest(unittest.TestCase):
    """Nobody says "ok" about something he could not look at."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = os.path.join(self.tmp.name, 'a.db')
        spec = next(s for s in draft_writer.PROVEN if s['kind'] == 'sheets')
        self.aid = guardrails.request_approval('public_draft', 'Draft: [Budget Sheets Agent] x (v1, llm)', draft_writer.compose(spec, spec['angles'][0]), db_path=self.db)
        with guardrails.connect(self.db) as conn:
            conn.execute("UPDATE approvals SET ts=?, review='score 90/100 (checklist v2) | Checker: 90/100 | CHECKER: PASS (AI 90)' WHERE id=?",
                         ((NOW - dt.timedelta(hours=30)).isoformat(), self.aid))

    def decide(self):
        auto_approve.auto_decide_drafts(self.db, NOW)
        return guardrails.get_approval(self.aid, self.db)['status']

    def test_a_comparison_that_failed_is_no_yes(self):
        with mock.patch.object(auto_approve, 'jaccard_similarity', side_effect=ValueError):
            guardrails.request_approval('public_draft', 'Draft: old', 'some old text of another product that was made', db_path=self.db)
            with guardrails.connect(self.db) as conn:
                conn.execute("UPDATE approvals SET status='approved', ts=?, decided_ts=? WHERE id<>?", (NOW.isoformat(), NOW.isoformat(), self.aid))
            self.assertEqual(self.decide(), 'pending')
        self.assertEqual(self.decide(), 'approved', 'the next run looks again')

    def test_a_count_that_failed_is_no_free_place(self):
        with mock.patch.object(auto_approve, '_approved_today', return_value=None):
            self.assertEqual(self.decide(), 'pending')
        self.assertEqual(self.decide(), 'approved')

    def test_a_broken_guard_is_not_clean(self):
        import injection_guard
        import llm_router
        self.assertEqual(llm_router._high_guard_reasons('a budget sheet for families'), [])
        with mock.patch.object(injection_guard, 'scan_text', side_effect=ValueError):
            self.assertEqual(llm_router._high_guard_reasons('anything'), ['guard_not_working'])

    def test_pictures_nobody_could_draw_are_a_problem(self):
        import mockups
        import truth_check
        with mock.patch.object(mockups, 'available', return_value=True), mock.patch.object(mockups, 'make_images', side_effect=ValueError):
            self.assertIsNone(truth_check._drawn_texts(self.tmp.name))
            self.assertEqual(truth_check.image_texts(self.tmp.name), [])


if __name__ == '__main__':
    unittest.main()
