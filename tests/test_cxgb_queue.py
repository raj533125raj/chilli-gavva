"""November 28: 58 old approvals, two council rejections and ten actual deliveries."""
import test_cache  # a pack another test already built is only copied
import datetime as dt
import json
from pathlib import Path
import tempfile
import time
import types
import unittest
import zipfile
from unittest.mock import patch
import checker
import guardrails
import mockups
import product_builder as builder
import product_pipeline as pipeline
from scripts import db_crypt
from tests import test_product_pipeline as fixtures
DRAFT = fixtures.DRAFT
from tests.test_cxgb_honesty import REJECTIONS


@unittest.skipUnless(mockups.available(), 'Pillow and Poppler required for ten real buyer packs')
class QueueEvidence(unittest.TestCase):
    def test_ten_real_builds_rejected_drafts_do_not_block_58_row_backlog(self):
        fixture = fixtures.DeliveryTests('test_gates_stop_automatic_work')
        fixture.setUp();self.addCleanup(fixture.doCleanups)
        db, out = fixture.db, Path(fixture.out)
        aids = [fixture.approved(checker.format_review(90, [])) for _ in range(58)]
        with guardrails.connect(db) as conn:
            conn.execute("UPDATE approvals SET ts='2026-11-15T13:00:00+00:00'")
            for aid in aids[:2]:
                conn.execute('UPDATE approvals SET payload=? WHERE id=?', (REJECTIONS[1] + '\n' + DRAFT, aid))
        def prepared_count():
            with pipeline.connect(db) as conn:
                return conn.execute("SELECT COUNT(*) FROM product_deliveries WHERE status='prepared'").fetchone()[0]
        def monotonic():
            return 601 if prepared_count() >= 10 else 0
        def ai(prompt, size=None):
            if 'Fixer agent' in prompt:
                return REJECTIONS[1] + '\n' + DRAFT
            return fixture.llm(prompt, size)
        # Only the scheduler clock and owner gate are controlled. All councils,
        # files, quality gates, upload kits, encryption and ledger writes are real.
        with patch.object(pipeline, '_allowed', return_value=True), \
             patch.object(pipeline, 'time', types.SimpleNamespace(monotonic=monotonic, time=time.time)), test_cache.through():
            results = pipeline.run_pending(db, str(out), ai, max_builds=2,
                                           notify_fn=lambda text: True, day='2026-11-28')
        self.assertEqual(sum(r['status'] == 'prepared' for r in results), 10, results)
        self.assertEqual(sum(r['status'] == 'council_rejected' for r in results), 2, results)
        built = [row for row in builder.builds(db) if row['status'] == 'built']
        self.assertEqual(len(built), 10)
        self.assertEqual(len(pipeline.pending(db)), 46)
        for aid in aids[:2]:
            self.assertEqual(guardrails.get_approval(aid, db)['status'], 'rejected')
        for row in built:
            pack = out / 'upload' / row['folder']
            with zipfile.ZipFile(pack / 'product.zip') as archive:
                self.assertIsNone(archive.testzip());self.assertTrue(archive.namelist())
            self.assertTrue((pack / 'listing.txt').read_text().strip())
            manifest = json.loads((out / row['folder'] / 'LAUNCH_PACK.json').read_text())
            self.assertEqual(manifest['truth_check_verdict'], 'ready')
        with builder.connect(db) as conn:
            conn.execute("UPDATE product_builds SET ts='2026-11-28T14:00:00+00:00' WHERE status='built'")
        self.assertEqual(pipeline.build_progress(db, dt.datetime(2026,11,28,15,tzinfo=dt.timezone.utc))['built_today'],10)
        with tempfile.TemporaryDirectory() as restored:
            db_crypt.unpack_products(str(fixture.root / 'products.tar.gz.enc'), restored)
            self.assertTrue(db_crypt.compare_product_trees(str(out), restored))
