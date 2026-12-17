"""The live #129/#130 duplicate shape is rewritten once or dropped before saving."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import draft_quality
import draft_uniqueness as unique
import guardrails
import workforce
from tests.test_cxgb_honesty import GOOD

FAMILY = GOOD.replace('Adults Weekly Focus Planner – PDF', 'Families Budget Spreadsheet Organizing Daily Records').replace(
    'Weekly priorities, daily task spaces, reflection prompts and instructions',
    'Monthly income, family spending categories, bill due dates and savings totals')
DIFFERENT = GOOD.replace('Adults Weekly Focus Planner – PDF', 'Freelance Invoice & Late-Payment Tracker – Google Sheets').replace(
    'Weekly priorities, daily task spaces, reflection prompts and instructions',
    'Client names, invoice dates, invoice references, due dates and payment followups').replace(
    'Adults who need one place to organize weekly tasks', 'Freelancers chasing overdue client invoices')

class UniqueDrafts(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name);self.db = str(self.root/'test.db')
        self.ctx = {'db_path': self.db, 'products_dir': self.root/'products', 'rng': __import__('random').Random(1)}

    def test_all_statuses_and_old_history_checked(self):
        aid=guardrails.request_approval('public_draft','old',FAMILY,db_path=self.db)
        for status in ('pending','approved','rejected','built'):
            with guardrails.connect(self.db) as conn:
                conn.execute('UPDATE approvals SET status=?,ts=? WHERE id=?',(status,'2020-01-01',aid));conn.commit()
            self.assertTrue(unique.validate(FAMILY,self.db,self.ctx['products_dir']))
        self.assertFalse(unique.validate(DIFFERENT,self.db,self.ctx['products_dir']))

    def test_exact_normalized_near_title_and_renamed_same_idea(self):
        guardrails.request_approval('public_draft','old',FAMILY,db_path=self.db)
        for candidate in (FAMILY.lower(), FAMILY.replace('Daily Records','daily-records!'),
                          FAMILY.replace('Families Budget Spreadsheet Organizing Daily Records','Totally Different Name')):
            self.assertTrue(unique.validate(candidate,self.db,self.ctx['products_dir']))

    def test_built_and_manual_listing_files_checked_without_approval(self):
        path=self.ctx['products_dir']/'upload/129-family/listing.txt';path.parent.mkdir(parents=True)
        path.write_text(FAMILY)
        self.assertTrue(unique.validate(FAMILY,self.db,self.ctx['products_dir']))

    def test_real_writer_rewrites_once_then_saves_different_angle(self):
        guardrails.request_approval('public_draft','Draft 129',FAMILY,db_path=self.db)
        with patch.object(workforce,'_ask',side_effect=[FAMILY,DIFFERENT]) as ask:
            result=workforce.step_draft({'payload':{'topic':'Family budget'}},self.ctx)
        self.assertEqual(ask.call_count,2)
        self.assertIn('duplicate',ask.call_args.args[1])
        # Q1-0B: the lead applied the P1 guide-line handoff, so the saved Draft also carries the true Start here sentence.
        import draft_labels
        self.assertEqual(guardrails.get_approval(result['approval_id'],self.db)['payload'].strip(),draft_labels.add_guide_line(workforce.with_format_line('Family budget',DIFFERENT)).strip())

    def test_second_duplicate_is_dropped_no_new_approval(self):
        guardrails.request_approval('public_draft','Draft 129',FAMILY,db_path=self.db)
        with patch.object(workforce,'_ask',return_value=FAMILY) as ask:
            with self.assertRaisesRegex(draft_quality.DraftRejected,'duplicate'):
                workforce.step_draft({'payload':{'topic':'Family budget'}},self.ctx)
        self.assertEqual(ask.call_count,2);self.assertEqual(len(guardrails.pending(self.db)),1)

    def test_rewrite_excludes_itself_but_not_other_products(self):
        aid=guardrails.request_approval('public_draft','old',FAMILY,db_path=self.db)
        self.assertFalse(unique.validate(FAMILY,self.db,self.ctx['products_dir'],aid))
        guardrails.request_approval('public_draft','other',FAMILY,db_path=self.db)
        self.assertTrue(unique.validate(FAMILY,self.db,self.ctx['products_dir'],aid))
