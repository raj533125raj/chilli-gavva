from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import draft_titles as titles
import draft_quality
import workforce
from tests.test_cxha_unique import DIFFERENT, FAMILY
from tests.test_cxgb_honesty import GOOD

class SpecificTitles(unittest.TestCase):
    def test_live_generic_titles_and_unrelated_suffix_fail(self):
        for name in ('Freelancers Work Spreadsheet Organizing Daily Records',
                     'Families Budget Spreadsheet Organizing Daily Records',
                     'Families Budget Spreadsheet for Remote Creators', 'Budget PDF', 'Families PDF', 'Families Budget', 'Weekly Task Planner PDF'):
            value=GOOD.replace('Adults Weekly Focus Planner – PDF',name)
            self.assertTrue(titles.validate(value),name)
        self.assertFalse(titles.validate(DIFFERENT));self.assertFalse(titles.validate(GOOD))

    def test_non_medical_planning_allowed_positive_claims_blocked(self):
        for phrase in ('Stress planning: write tasks and breaks.', 'Anxiety journal: personal reflections only.',
                       'ADHD daily planner. Not medical treatment.'):
            self.assertEqual(titles.health_reasons(phrase),[])
        for phrase in ('Treat anxiety with this planner.', 'Proven ADHD treatment.',
                       'Reduce stress with therapeutic worksheets.', 'Therapy for anxiety. Not medical treatment.'):
            self.assertTrue(draft_quality.validate(GOOD+'\n'+phrase),phrase)

    def test_real_writer_rewrites_title_once_then_validates(self):
        with tempfile.TemporaryDirectory() as temp:
            ctx={'db_path':str(Path(temp)/'test.db'),'products_dir':Path(temp)/'products','rng':__import__('random').Random(1)}
            with patch.object(workforce,'_ask',side_effect=[FAMILY,DIFFERENT]) as ask:
                result=workforce.step_draft({'payload':{'topic':'Families Budget'}},ctx)
            self.assertIn('approval_id',result);self.assertEqual(ask.call_count,2)
            self.assertIn('template filler',ask.call_args.args[1])
            with patch.object(workforce,'_ask',return_value=FAMILY) as ask:
                with self.assertRaisesRegex(draft_quality.DraftRejected,'template filler'):
                    workforce.step_draft({'payload':{'topic':'Families Budget'}},ctx)
            self.assertEqual(ask.call_count,2)
