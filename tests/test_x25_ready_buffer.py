import datetime as dt
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import guardrails
import niche_topics
import product_pipeline as pipeline
import ready_buffer as buffer
import workforce


class BufferTests(unittest.TestCase):
    def test_seven_days_refill_dedup_rejection_and_owner_controls(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = str(Path(tmp) / 'robot.db')
            with niche_topics.connect(db) as conn:
                for i in range(12):
                    conn.execute('INSERT INTO niche_topics VALUES(?,?,?,?,?,NULL)',
                                 ('niche_budget_sheets', f'Household record topic {i}', 'new', 'owner-niche', '2000'))
                conn.execute('INSERT INTO niche_topics VALUES(?,?,?,?,?,NULL)',
                             ('niche_budget_sheets', 'Unapproved topic', 'new', 'ai', '1999'))
            now = dt.datetime(2026, 12, 15, tzinfo=dt.timezone.utc)
            with patch.object(pipeline, '_allowed', return_value=True), patch.object(buffer, 'ready_count', return_value=0):
                for day in range(7):
                    first = buffer.refill(db, tmp, now + dt.timedelta(days=day))
                    self.assertEqual(first['inflight'], 4)
                    self.assertEqual(buffer.refill(db, tmp, now + dt.timedelta(days=day))['queued'], 0)
                    # Complete one normal draft task; it creates a pending owner
                    # decision, which still covers the reserve without approval.
                    with workforce.connect(db) as conn:
                        row = conn.execute("SELECT id,payload FROM tasks WHERE status='queued' LIMIT 1").fetchone()
                        conn.execute("UPDATE tasks SET status='done' WHERE id=?", (row[0],))
                    aid = guardrails.request_approval('public_draft', 'Draft: Budget', json.loads(row[1])['topic'], db_path=db)
                    self.assertEqual(guardrails.get_approval(aid, db)['status'], 'pending')
                    self.assertEqual(buffer.refill(db, tmp, now)['queued'], 0)
                    guardrails.decide(aid, False, db)  # a refusal opens one slot
                    self.assertEqual(buffer.refill(db, tmp, now)['queued'], 1)
            with niche_topics.connect(db) as conn:
                self.assertEqual(conn.execute("SELECT status FROM niche_topics WHERE idea='Unapproved topic'").fetchone()[0], 'new')
            with patch.object(pipeline, '_allowed', return_value=False):
                self.assertEqual(buffer.refill(db, tmp, now)['queued'], 0)

    def test_four_real_ready_packs_stop_refill_and_listed_or_held_do_not_count(self):
        import product_builder as pb
        from tools.sell_proof import spec_for
        with tempfile.TemporaryDirectory() as tmp:
            db = str(Path(tmp) / 'robot.db')
            ids = []
            for i in range(4):
                aid = guardrails.request_approval('public_draft', 'Budget Sheet', 'Owner fixture', db_path=db)
                guardrails.decide(aid, True, db)
                folder = pb.build_product(spec_for('sheets'), aid, tmp)
                pipeline.prepare_upload(folder, tmp)
                ids.append(aid)
            with patch('design_review.live_packs', return_value=[]):
                self.assertEqual(buffer.ready_count(db, tmp), 4)
            with patch('design_review.live_packs', return_value=[(ids[0], 'fixture', '')]), \
                    patch.object(pb, 'is_held', side_effect=lambda aid, *_: aid == ids[1]):
                self.assertEqual(buffer.ready_count(db, tmp), 2)
