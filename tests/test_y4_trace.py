import datetime as dt
import os
import tempfile
import time
import unittest

import brain_trace as trace
import brain_watch

NOW = dt.datetime(2026, 12, 28, 6, tzinfo=dt.timezone.utc)


class TraceTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = os.path.join(self.tmp.name, 'a.db')

    def test_reason_is_a_code_never_the_text(self):
        trace.note('critic', False, 57, 'Buyer Asha Rao wrote asha@example.com: audience unclear', db_path=self.db, now=NOW)
        rows = trace.journey(57, self.db)
        self.assertEqual(rows[0][3], 'buyer_unclear')
        with open(self.db, 'rb') as f:
            self.assertNotIn(b'asha', f.read().lower())
        self.assertEqual(trace.why(57, self.db), 'critic: buyer_unclear, 2026-12-28')

    def test_role_context_and_questions(self):
        with trace.role('title writer', 9):
            for n in range(6):
                trace.note(ok=n != 0, reason='quota', company='Groq', model='openai/gpt-oss-20b', seconds=2, db_path=self.db, now=NOW)
        for n in range(6):
            trace.note('spec writer', n > 3, 9, 'too short', company='Gemini', model='m', seconds=5, db_path=self.db, now=NOW)
        self.assertEqual(trace.failing(self.db, NOW)[0], ('spec writer', 4, 6, 'thin'))
        self.assertEqual(trace.slowest(self.db, NOW)[0][0], 'spec writer')
        self.assertEqual(trace.best_ai('title writer', self.db, NOW), [('Groq', 'openai/gpt-oss-20b', 5, 6)])
        self.assertEqual(len(trace.journey(9, self.db)), 12)

    def test_step_writes_the_error_and_raises_it(self):
        with self.assertRaises(ValueError):
            with trace.step('sheet builder', 3, self.db):
                raise ValueError('secret words')
        self.assertEqual(trace.journey(3, self.db)[0][2:4], (0, 'unknown_error'))

    def test_old_rows_become_one_line_a_day(self):
        for n in range(20):
            trace.note('critic', n % 2, 1, 'thin', db_path=self.db, now=NOW - dt.timedelta(days=40))
        trace.note('critic', True, 1, db_path=self.db, now=NOW)
        self.assertEqual(trace.tidy(self.db, NOW), 20)
        self.assertEqual(trace._ask('SELECT day,steps,ok FROM brain_trace_days', (), self.db), [('2026-11-18', 20, 10)])
        self.assertEqual(len(trace.journey(1, self.db)), 1)

    def test_a_broken_diary_never_stops_the_work(self):
        self.assertFalse(trace.note('critic', db_path=os.path.join(self.tmp.name, 'no', 'folder', 'a.db')))

    def test_router_stage_gate_and_council_write_their_rows(self):
        from unittest import mock
        import llm_router
        import product_council
        import stage_gate
        with mock.patch.object(llm_router, '_state_path', return_value=self.db), mock.patch.object(llm_router, '_diary', wraps=llm_router._diary) as diary:
            with trace.role('title', 7):
                llm_router._diary('Groq', 'openai/gpt-oss-20b', time.monotonic(), False, 'quota')
        self.assertTrue(diary.called)
        stage_gate.record(7, 'truth', False, 'listing promises a chart', self.db)
        product_council.log_debate(7, 1, 'critic', 'FLAGGED', 'thin', db_path=self.db)
        self.assertEqual([(r[1], r[2]) for r in trace.journey(7, self.db)], [('title', 0), ('truth', 0), ('critic', 0)])
        text = trace.story(7, self.db)
        self.assertLessEqual(len(text.split('\n')), 5)
        self.assertEqual(text.count('Next:'), 1)

    def test_a_skipped_task_is_no_result(self):
        with trace.step('writer', 1, self.db) as row:
            row['skip'] = True
        self.assertEqual(trace.journey(1, self.db), [])

    def test_one_hundred_steps_cost_under_one_percent_of_a_run(self):
        start = time.perf_counter()
        for n in range(100):
            trace.note('critic', True, n, db_path=self.db)
        self.assertLess(time.perf_counter() - start, 2.4)      # a run takes about 240 seconds

    def test_saved_results_get_too_old(self):
        trace.save('exam', {'caught': 95}, self.db, NOW - dt.timedelta(days=10))
        self.assertIsNone(trace.load('exam', self.db, NOW, 7))
        self.assertEqual(trace.load('exam', self.db, NOW, 14), {'caught': 95})

    def test_watch_runs_a_job_once_a_day_and_gates_start_unmeasured(self):
        self.assertIn('brain_trace.tidy', brain_watch.run(self.db, NOW))
        self.assertNotIn('brain_trace.tidy', brain_watch.run(self.db, NOW))
        self.assertIn('brain_trace.tidy', brain_watch.run(self.db, NOW + dt.timedelta(days=1)))
        self.assertTrue(all(row['id'] in ('B1', 'B2', 'B3', 'B4') for row in brain_watch.gates(self.db, NOW)))
