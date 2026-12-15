import datetime as dt
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import builder_digital_planner as digital
import guardrails
import product_builder as pb
import product_year as years
import truth_check
from tools.sell_proof import spec_for


class ProductYearTests(unittest.TestCase):
    def test_two_clocks_real_dated_factory_files_have_no_old_year(self):
        for now in (dt.datetime(2026, 12, 1), dt.datetime(2027, 1, 15)):
            with self.subTest(clock=now), tempfile.TemporaryDirectory() as tmp:
                spec = spec_for('dated_planner')
                spec.update(year=2026, name='2026 New Year Planner', short_name='planner-2026')
                spec['listing']['title'] = '2026 New Year Planner for adults'
                spec['dated_pages'] = {'weekly': True, 'start': '2026-01-01', 'end': '2026-01-10'}
                original = years.edition_year
                with patch.object(years, 'edition_year', return_value=original(now)):
                    folder = Path(tmp) / pb.build_product(spec, 1, tmp)
                for pdf in folder.glob('*.pdf'):
                    text = ' '.join(t[-1] for page in truth_check._pdf_pages(str(pdf)) for t in page['items'])
                    self.assertNotIn('2026', text, pdf.name)
                    self.assertIn('2027', text)
                self.assertNotIn('2026', (folder / 'listing.md').read_text())
                self.assertEqual(spec['year'], 2026)  # callers and approved text are retained

    def test_boundary_week_dates_stay_true_without_previous_year_text(self):
        norm = digital.normalize_spec({'title': '2027 Planner', 'year': 2027, 'edition_year_only': True})
        planner = digital.Planner(norm, True, 'light')
        planner.page_week_dated(0)
        text = str(planner.pages[0].__dict__)
        self.assertNotIn('2026', text)
        self.assertIn('1 January 2027', text)
        self.assertIn('Friday', text)

    def test_stale_live_pack_is_queued_once_for_existing_bounded_rebuild(self):
        import live_rebuild
        with tempfile.TemporaryDirectory() as tmp:
            db, root = str(Path(tmp) / 'robot.db'), Path(tmp)
            aid = guardrails.request_approval('public_draft', 'Dated Planner', 'Owner approved', db_path=db)
            guardrails.decide(aid, True, db)
            spec = spec_for('dated_planner')
            spec.update(year=2026, name='2026 Planner', short_name='old-planner')
            with patch.object(years, 'refresh', side_effect=lambda value: value):
                folder = pb.build_product(spec, aid, tmp)
            pb._record(db, aid, 'built', folder)
            with patch('design_review.live_packs', return_value=[(aid, 'fixture', '')]):
                self.assertEqual(years.queue_stale(db, tmp, dt.datetime(2026, 12, 1)), [aid])
                self.assertEqual(years.queue_stale(db, tmp, dt.datetime(2027, 1, 15)), [])
            with live_rebuild.connect(db) as conn:
                self.assertEqual(conn.execute('SELECT year,state FROM dated_rebuild_queue').fetchone(), (2027, 'queued'))

    def test_undated_records_and_explicit_future_year_remain_usable(self):
        undated = {'kind': 'sheets', 'name': 'Record log', 'rows': [['2026-01-01']]}
        self.assertEqual(years.refresh(undated, dt.datetime(2026, 12, 1)), undated)
        self.assertEqual(years.refresh({'kind': 'dated_planner', 'year': 2028}, dt.datetime(2026, 12, 1))['year'], 2028)

    def test_school_year_ranges_and_dates_roll_together(self):
        spec = {'kind': 'dated_planner', 'year': 2026, 'calendar': 'uk-academic',
                'name': '2026-27 School Planner', 'short_name': 'school-2026-27',
                'dated_pages': {'weekly': True, 'start': '2026-09-01', 'end': '2027-08-31'}}
        fresh = years.refresh(spec, dt.datetime(2026, 12, 1))
        self.assertEqual(fresh['name'], '2027-28 School Planner')
        self.assertEqual(fresh['short_name'], 'school-2027-28')
        self.assertEqual(fresh['dated_pages']['start'], '2027-09-01')
        self.assertEqual(fresh['dated_pages']['end'], '2028-08-31')
        import pdf_design
        self.assertEqual(pdf_design.dated_page_options(fresh)['end'], '2028-08-31')

    def test_missing_year_and_leap_dates_remain_valid_without_changing_long_ids(self):
        raw = {'kind': 'dated_planner', 'name': '2026/27 School Planner', 'calendar': 'uk-academic',
               'dated_pages': {'start': '2026-09-01', 'end': '2027-08-31'}, 'record_id': '120261234'}
        fresh = years.refresh(raw, dt.datetime(2026, 12, 1))
        self.assertEqual(fresh['dated_pages']['end'], '2028-08-31')
        self.assertEqual(fresh['record_id'], raw['record_id'])
        self.assertEqual(fresh['name'], '2027/28 School Planner')
        leap = years.refresh({'kind': 'dated_planner', 'year': 2024, 'example': '2024-02-29'}, dt.datetime(2026, 12, 1))
        self.assertEqual(leap['example'], '2027-02-28')
