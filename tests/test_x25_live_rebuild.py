import test_cache  # a pack another test already built is only copied
import contextlib
import datetime as dt
from pathlib import Path
import tempfile
import re
import unittest
from unittest import mock

import draft_writer
import guardrails
import live_rebuild as live
import product_builder as pb
import product_pipeline as pipeline
import tg_files


def setUpModule():
    unittest.enterModuleContext(test_cache.small_site())     # the website is built here, its free pages are not the question
    unittest.enterModuleContext(test_cache.shop_pictures())  # many packs of a few recipes


class LiveRebuildTests(unittest.TestCase):
    def test_twelve_real_like_packs_daily_cap_listing_facts_and_files_flow(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            products = root / 'products'
            db = str(root / 'robot.db')
            products.mkdir()
            rows, listings = [], {}
            topics = ('[Budget Sheets Agent] shared bills budget for couples',
                      '[Freelancer Trackers Agent] invoice follow up tracker for freelancers')
            for index in range(12):
                title = topics[index % 2]
                # Each isolated draft has the normal rules-writer structure.
                draft, why = draft_writer.write_rules_draft(title, str(root / f'draft-{index}.db'), root / f'unused-{index}')
                self.assertTrue(draft, why)
                draft = re.sub("adhd", "focus", draft.replace("Spreadsheet", "Workbook").replace("neurodivergent adults", "busy adults"), flags=re.I)
                aid = guardrails.request_approval('public_draft', title, draft, db_path=db)
                with guardrails.connect(db) as conn:
                    conn.execute("UPDATE approvals SET status='approved' WHERE id=?", (aid,))
                spec, why = pb.fallback_spec(pb.niche_for_draft(title, draft), draft)
                self.assertIsNone(why)
                folder = test_cache.build_product(spec, aid, str(products))
                pb._record(db, aid, 'built', folder)
                pack = pipeline.prepare_upload(folder, str(products))
                listings[aid] = (pack / 'listing.txt').read_bytes()
                rows.append((aid, 'fixture', ''))
            clock = dt.datetime(2026, 12, 15, tzinfo=dt.timezone.utc)
            with mock.patch('design_review.live_packs', return_value=rows), mock.patch.object(pipeline, '_allowed', return_value=True):
                for day in range(4):     # three a day (lead push139), so twelve packs need four days
                    # Day one builds for real. The later days have the same two recipes again: those packs are copied.
                    with test_cache.through() if day else contextlib.nullcontext():
                        result = live.run_daily(db, products, clock + dt.timedelta(days=day))
                    self.assertEqual(len(result), 3, result)
                    self.assertEqual([r['state'] for r in result], ['ready'] * 3, result)
                    self.assertEqual(live.run_daily(db, products, clock + dt.timedelta(days=day)), [])
            for aid, _, _ in rows:
                pack = tg_files.find_ready_pack_dir(aid, {'products_dir': str(products)})
                self.assertIsNotNone(pack)
                self.assertEqual((pack / 'listing.txt').read_bytes(), listings[aid])
            self.assertIn('/files', live.evening_line(db))

    def test_changed_contract_keeps_original_zip_and_records_handoff(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, db = Path(tmp), str(Path(tmp) / 'robot.db')
            title = '[Budget Sheets Agent] shared bills budget for couples'
            draft, why = draft_writer.write_rules_draft(title, db, root)
            draft = draft.replace('Spreadsheet', 'Workbook')
            aid = guardrails.request_approval('public_draft', title, draft, db_path=db)
            with guardrails.connect(db) as conn:
                conn.execute("UPDATE approvals SET status='approved' WHERE id=?", (aid,))
            spec, why = pb.fallback_spec(pb.niche_for_draft(title, draft), draft)
            folder = test_cache.build_product(spec, aid, str(root))
            pb._record(db, aid, 'built', folder)
            pack = pipeline.prepare_upload(folder, str(root))
            before = (pack / 'product.zip').read_bytes()
            (root / folder / 'extra.xlsx').write_bytes((next((root / folder).glob('*.xlsx'))).read_bytes())
            with mock.patch('design_review.live_packs', return_value=[(aid, 'fixture', '')]), mock.patch.object(pipeline, '_allowed', return_value=True):
                result = live.run_daily(db, root)
            self.assertEqual(result[0]['state'], 'listing_handoff', result)
            self.assertEqual((pack / 'product.zip').read_bytes(), before)
            self.assertTrue((root / 'rebuild-handoffs' / f'{aid}.json').is_file())

    def test_pause_and_empty_restore_do_not_reserve(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = str(Path(tmp) / 'robot.db')
            with mock.patch.object(pipeline, '_allowed', return_value=False):
                self.assertEqual(live.run_daily(db, tmp), [])
            with mock.patch.object(pipeline, '_allowed', return_value=True), mock.patch('design_review.live_packs', return_value=[(1, 'fixture', '')]):
                self.assertEqual(live.run_daily(db, tmp), [])
            with live.connect(db) as conn:
                self.assertEqual(conn.execute('SELECT COUNT(*) FROM live_rebuilds').fetchone()[0], 0)
