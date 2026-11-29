from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import draft_uniqueness
import guardrails
import product_council as council
from tests.test_cxha_unique import DIFFERENT,FAMILY
from tests.test_cxgb_honesty import GOOD

class SaveBoundaries(unittest.TestCase):
    def test_structured_approved_specs_cannot_hide_titles_or_core_ideas(self):
        import json
        with tempfile.TemporaryDirectory() as temp:
            db=str(Path(temp)/'db');products=Path(temp)/'products'
            data={'name':'Adults Weekly Focus Planner PDF','buyer':'adults planning tasks',
                  'core_idea':'weekly priorities daily tasks reflection prompts and instructions'}
            aid=guardrails.request_approval('public_draft','Internal wrapped title',json.dumps(data),db_path=db)
            with guardrails.connect(db) as conn:
                conn.execute("UPDATE approvals SET status='approved' WHERE id=?",(aid,));conn.commit()
            self.assertTrue(draft_uniqueness.validate('PRODUCT NAME: Adults Weekly Focus Planner PDF',db,products))
            changed=dict(data,name='Adults Completely Different Checklist PDF')
            self.assertTrue(draft_uniqueness.validate(json.dumps(changed),db,products))

    def test_plain_listing_description_cannot_be_reused_under_another_title(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);db=str(root/'db');pack=root/'products'/'129-old';pack.mkdir(parents=True)
            (pack/'listing.txt').write_text('Title: Families Budget Ledger\nDescription: Unique school meal allowance balances per child and due date')
            value='PRODUCT NAME: Parents School Meals PDF\nLISTING DESCRIPTION: Unique school meal allowance balances per child and due date'
            self.assertTrue(draft_uniqueness.validate(value,db,root/'products'))

    def test_council_fixer_cannot_save_a_duplicate_or_restore_template_filler(self):
        with tempfile.TemporaryDirectory() as temp:
            db=str(Path(temp)/'db')
            existing=guardrails.request_approval('public_draft','old',DIFFERENT,db_path=db)
            aid=guardrails.request_approval('public_draft','new',GOOD,db_path=db)
            for bad in (DIFFERENT,FAMILY):
                with patch.object(council,'run_critic',return_value=({'weaknesses':['Clarity'],'verdict':'FLAGGED'},0)), \
                     patch.object(council,'run_buyer',return_value=({'conviction':8,'answer':'Useful'},0)), \
                     patch.object(council,'run_fixer',return_value=(bad,0)), \
                     patch.object(council,'run_judge',return_value=({'verdict':'PASS','reasons':[]},0)), \
                     patch.object(council.guardrails,'is_killed',return_value=False), \
                     patch.object(council.cubes,'is_kind_enabled',return_value=True), \
                     patch.object(council.rest_window,'in_rest_window',return_value=False):
                    result=council.run_council(aid,GOOD,'Planner',{'products_dir':Path(temp)/'products'},db,max_rounds=1)
                self.assertEqual(guardrails.get_approval(aid,db)['payload'],GOOD)
                self.assertEqual(result['draft_text'],GOOD)
