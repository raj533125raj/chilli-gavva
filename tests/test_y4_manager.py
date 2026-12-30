import datetime as dt
import os
import tempfile
import unittest
from unittest import mock

import brain_gate
import brain_manager as manager
import brain_trace
import checker
import draft_writer
import guardrails
import niche_topics
import supply
import workforce

NOW = dt.datetime(2026, 12, 28, 9, tzinfo=dt.timezone.utc)


class ManagerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = os.path.join(self.tmp.name, 'a.db')
        self.enterContext(mock.patch.object(guardrails, 'daily_cap', return_value=20))
        self.enterContext(mock.patch.object(guardrails, 'calls_today', return_value=0))
        self.enterContext(mock.patch.object(supply, 'shelf', return_value=0))

    def kinds(self):
        with workforce.connect(self.db) as conn:
            return [r[0] for r in conn.execute("SELECT kind FROM tasks WHERE status='queued'")]

    def test_work_near_its_end_comes_first(self):
        for kind in ('research', 'draft', 'review', 'research'):
            workforce.enqueue(kind, {'topic': 'x'}, priority={'review': 2, 'draft': 3}.get(kind, 5), db_path=self.db)
        got = manager.plan(self.db, NOW)
        self.assertEqual((got['first'], got['calls'], got['later']), ('review', 20, 1))      # 20 calls: one review (4) and two ideas (8 each)
        self.assertEqual(manager.queue(self.db)[0][1], 'review')
        self.assertEqual(len(self.kinds()), 4, 'the plan holds nothing back and adds nothing')

    def test_cost_is_learned_from_the_diary(self):
        self.assertEqual(manager.cost(self.db, NOW), manager.COST)
        for item in range(6):
            for _ in range(5):
                brain_trace.note('writer', True, item, company='Gemini', db_path=self.db, now=NOW)
        self.assertEqual(manager.cost(self.db, NOW), 5)

    def test_nobody_has_an_idea(self):
        self.assertEqual(manager.plan(self.db, NOW)['first'], 'nothing')
        self.assertEqual(self.kinds(), [], 'OFF: nothing starts')
        brain_gate.switch(True, self.db)
        got = manager.plan(self.db, NOW)
        self.assertTrue(niche_topics.split_topic(got['spare']))
        self.assertEqual(self.kinds(), ['research'])
        manager.plan(self.db, NOW)
        self.assertEqual(self.kinds(), ['research'], 'one at a time')

    def test_a_spare_recipe_is_never_one_that_goes_round_in_circles(self):
        topic, text, _ = draft_writer.spare_draft(self.db, None, NOW)
        self.assertFalse(workforce.off_limits(topic))
        food = mock.patch.object(workforce, 'off_limits', lambda t: 'food' if t == topic else '')      # a topic the robot would skip on every run
        weak = mock.patch.object(checker, 'rule_based_fallback', lambda t, *a, **k: {'passed': t != text})     # a text nobody can rewrite now
        for wall in (food, weak):
            with wall:
                other, _, _ = draft_writer.spare_draft(self.db, None, NOW)
            self.assertTrue(other)
            self.assertNotEqual(other, topic)

    def test_a_pack_that_is_held_back_is_no_stock(self):
        import gumroad_autolist
        full = supply.daily_limit(self.db) + 4
        with mock.patch.object(supply, 'shelf', return_value=full):
            self.assertFalse(manager.shelf_short(self.db))
            for number in range(3):
                aid = guardrails.request_approval('public_draft', f'Draft: pack {number}', 'text', db_path=self.db)
                with guardrails.connect(self.db) as conn:
                    conn.execute("UPDATE approvals SET status='approved' WHERE id=?", (aid,))
                gumroad_autolist.put(f'truth_hold_{aid}', {'hash': 'x', 'reasons': ['claim: no proof']} if number else None, self.db)
            self.assertTrue(manager.shelf_short(self.db))
        with mock.patch.object(supply, 'shelf', return_value=full + 2):
            self.assertFalse(manager.shelf_short(self.db), 'two are held, the freed one counts')

    def test_an_idea_that_needs_an_ai_does_not_block_the_day(self):
        topic = '[ADHD Planners Agent] Valentine celebration planner for adults with gift ideas, sold on Gumroad to global buyers'
        task, ctx = {'id': 1, 'payload': {'topic': topic}}, {'db_path': self.db}
        with mock.patch.object(workforce, '_ask', return_value=None), mock.patch.object(draft_writer, 'candidates', return_value=[]):
            with self.assertRaises(workforce.AIUnavailable):
                workforce.step_research(task, ctx)                      # OFF: it waits for the AI as before
            brain_gate.switch(True, self.db)
            result = workforce.step_research(task, ctx)
        self.assertEqual([n['kind'] for n in result['next']], ['draft'])
        self.assertTrue(result['next'][0]['payload']['ai_down'])

    def test_spare_recipes_are_different_and_complete(self):
        seen = set()
        for number in range(6):
            topic, text, why = draft_writer.spare_draft(self.db, self.tmp.name, NOW)
            self.assertTrue(text, why)
            self.assertEqual(brain_gate.decide(text, topic, None, self.db)['verdict'], 'PASS')
            seen.add(guardrails.request_approval('public_draft', f'Draft: {topic[:60]} (v1, rules)', text, db_path=self.db) and text.splitlines()[0])
        self.assertEqual(len(seen), 6)


if __name__ == '__main__':
    unittest.main()
