import datetime as dt
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import guardrails
import product_builder as pb
import product_council
import product_pipeline as pipeline
import seasonal_queue as queue


class JanuaryQueueTests(unittest.TestCase):
    def test_four_actual_builder_requests_reviewed_once_and_await_owner(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(pipeline, '_allowed', return_value=True):
            db = str(Path(tmp) / 'robot.db')
            now = dt.datetime(2026, 12, 15, tzinfo=dt.timezone.utc)
            ids = queue.run(db, now)
            self.assertEqual(len(ids), 2)       # S1-A-2: one decision day approves two; four at once lost two of them
            self.assertEqual(queue.run(db, now + dt.timedelta(hours=3)), [])
            ids += queue.run(db, now + dt.timedelta(days=1))
            self.assertEqual(len(ids), 4)
            self.assertEqual(queue.run(db, now + dt.timedelta(days=2)), [])
            self.assertEqual(queue.run(db, dt.datetime(2027, 1, 15)), [])
            for aid, row in zip(ids, queue.PRODUCTS):
                saved = guardrails.get_approval(aid, db)
                self.assertEqual(saved['status'], 'pending')
                kind = pb.draft_format(saved['title'], saved['payload'])
                self.assertEqual(kind, row[0])
                spec, why = pb.fallback_spec(pb.niche_for_draft(saved['title'], saved['payload']), saved['payload'])
                self.assertIsNone(why)
                self.assertEqual(spec['kind'], row[0])
                self.assertTrue(spec['listing']['buyer'].startswith(row[2][:40]))
                self.assertEqual(product_council.critic_fallback(saved['payload'])['verdict'], 'OK')
            with guardrails.connect(db) as conn:
                self.assertEqual(conn.execute("SELECT COUNT(*) FROM tasks WHERE kind='review'").fetchone()[0], 4)
                self.assertEqual(conn.execute("SELECT COUNT(*) FROM approvals WHERE status='approved'").fetchone()[0], 0)

    def test_pause_and_nonseason_never_seed(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = str(Path(tmp) / 'robot.db')
            with patch.object(pipeline, '_allowed', return_value=False):
                self.assertEqual(queue.run(db, dt.datetime(2026, 12, 1)), [])
            with patch.object(pipeline, '_allowed', return_value=True):
                self.assertEqual(queue.run(db, dt.datetime(2027, 2, 1)), [])
