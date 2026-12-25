import test_cache  # a pack another test already built is only copied
import datetime as dt
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import guardrails
import newyear_planner as planner
import product_builder as pb
import product_pipeline as pipeline
import truth_check
from tools import visual_qa


class NewYearTests(unittest.TestCase):
    def test_normal_draft_and_owner_approval_select_real_preset(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(pipeline, '_allowed', return_value=True):
            db = str(Path(tmp) / 'robot.db')
            aid = planner.queue(db, dt.datetime(2026, 12, 15))
            self.assertIsNotNone(aid)
            self.assertIsNone(planner.queue(db, dt.datetime(2027, 1, 15)))
            saved = guardrails.get_approval(aid, db)
            self.assertEqual(saved['status'], 'pending')
            spec, why = pb.fallback_spec(pb.niche_for_draft(saved['title'], saved['payload']), saved['payload'])
            self.assertIsNone(why)
            self.assertEqual(spec['kind'], 'dated_planner')
            self.assertTrue(spec['dated_pages']['weekly'])
            self.assertEqual([p['title'] for p in spec['pages']], ['Yearly Goals', 'Habit Tracker', 'Budget Notes'])
            self.assertFalse(spec['calendar_variants'])

    @unittest.skipUnless(visual_qa.available(), 'Pillow and Poppler required')
    def test_actual_a4_letter_linked_pdf_pack_has_zero_visual_flags(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch('product_year.edition_year', return_value=2027):      # 72 pages: a year of 365 days
                folder = Path(tmp) / test_cache.build_product(planner.spec(2027), 1, tmp)
            pdfs = list(folder.glob('*.pdf'))
            self.assertEqual(len(pdfs), 2)
            for i, pdf in enumerate(pdfs):
                facts = truth_check.facts(str(folder))
                self.assertEqual(facts['pages'], 72)
                self.assertIn('Yearly Goals', facts['titles'])
                self.assertIn('Budget Notes', facts['titles'])
                self.assertTrue(any('Habit Tracker' in title for title in facts['titles']))
                links = truth_check.pdf_link_facts(pdf.read_bytes())
                self.assertGreater(links['links'], 5)
                report = visual_qa.check_pdf(pdf, Path(tmp) / f'renders-{i}')
                self.assertEqual(report['flags'], [], report['flags'])

            import sell_ready
            pack = pipeline.prepare_upload(folder.name, tmp)
            report = sell_ready.evaluate_pack(pack)
            self.assertEqual(report['status'], sell_ready.STATUS_SELLABLE, report)
