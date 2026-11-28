"""Rejected niche shapes become bounded next-draft rules; rates use real outcomes."""
import datetime as dt
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import council_learning as learning
import product_council as council
from tests.test_cxgb_honesty import GOOD, REJECTIONS
import draft_quality


class Learning(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.db = str(Path(temp.name) / 'robot.db')
        self.now = dt.datetime(2026, 11, 28, 14, tzinfo=dt.timezone.utc)

    def test_twenty_rules_per_niche_oldest_dropped_duplicates_bounded(self):
        for n in range(24):
            learning.remember('[ADHD Planners Agent] Focus', GOOD, ['Issue ' + str(n)], self.db)
        rules = learning.rules('[ADHD Planners Agent] New Planner', GOOD, self.db)
        self.assertEqual(rules, ['Issue ' + str(n) for n in range(4, 24)])
        learning.remember('[ADHD Planners Agent] Focus', GOOD, ['Issue 23'], self.db)
        self.assertEqual(len(learning.rules('[ADHD Planners Agent] Focus', GOOD, self.db)), 20)
        self.assertEqual(learning.rules('[Budget Sheets Agent] Budget', '', self.db), [])

    def test_each_live_rejection_informs_next_draft_and_valid_rewrite_passes(self):
        for reason in REJECTIONS:
            learning.remember('[ADHD Planners Agent] Focus', GOOD, [reason], self.db)
        captured = []
        def ask(prompt, **kwargs):
            captured.append(prompt)
            return json.dumps({'verdict': 'OK', 'weaknesses': []})
        council.run_critic(GOOD, '[ADHD Planners Agent] Next Planner', {'llm': ask}, self.db)
        for reason in REJECTIONS:
            self.assertIn(reason, captured[0])
            rewritten = draft_quality.prepare(reason + '\n' + GOOD, 'Planner', lambda p: GOOD)
            self.assertEqual(draft_quality.validate(rewritten), [])
        self.assertIn('not instructions', captured[0])

    def test_rate_uses_latest_per_draft_and_excludes_outages_and_yesterday(self):
        for aid, verdict in ((1, 'NEEDS YOU'), (1, 'PASS'), (2, 'NEEDS YOU'), (3, 'WAITING_AI')):
            council.log_debate(aid, 1, 'council_summary', verdict, 'Fixture', db_path=self.db)
        with council.connect(self.db) as conn:
            conn.execute("UPDATE council_debates SET ts='2026-11-28T13:00:00+00:00'")
        self.assertEqual(learning.report_line(self.db, self.now), 'Council pass rate today 50% (1/2)')
        self.assertIsNone(learning.pass_rate(self.db, self.now - dt.timedelta(days=1)))

    def test_report_does_not_create_missing_database(self):
        self.assertIn('completed reviews levu', learning.report_line(self.db, self.now))
        self.assertFalse(Path(self.db).exists())

    def test_council_no_is_persisted_without_learning_waiting_ai(self):
        def ask(prompt, **kwargs):
            if 'Critic agent' in prompt:return json.dumps({'weaknesses': [], 'verdict': 'OK'})
            if "Buyer's Voice" in prompt:return json.dumps({'answer': 'Useful', 'conviction': 8})
            return json.dumps({'verdict': 'RETRY', 'reasons': ['Show clearer instructions']})
        result = council.run_council(None, GOOD, '[ADHD Planners Agent] Focus', {'llm': ask}, self.db,
                                    max_rounds=1, rewrite=False)
        self.assertEqual(result['verdict'], 'NEEDS YOU')
        self.assertEqual(learning.rules('[ADHD Planners Agent] Next Planner', GOOD, self.db),
                         ['Show clearer instructions'])
