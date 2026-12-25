"""Repair real old source packs, preserve buyer files, and reach /upload through inbox."""
import test_cache  # a pack another test already built is only copied
import hashlib
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch
try:
    from PIL import Image
except ImportError:
    Image=None
import checker
import guardrails
import product_builder as pb
import product_pipeline as pipeline
import selltest_doctor
from tools import sell_proof


@unittest.skipUnless(Image,'Pillow required')
class Kits(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.root=Path(temp.name);self.db=str(self.root/'queue.db');self.out=self.root/'products'
        self.aid=guardrails.request_approval('public_draft','Draft: [ADHD Planners Agent] Focus Planner',
                                           'Format: planner',checker.format_review(90,[]),self.db)
        with guardrails.connect(self.db) as conn:conn.execute("UPDATE approvals SET status='approved'")
        self.folder=test_cache.build_product(sell_proof.spec_for('planner'),self.aid,str(self.out))
        pb._record(self.db,self.aid,'built',self.folder)
    def test_backfill_real_complete_kit_without_ai_or_source_change_then_skip(self):
        source=self.out/self.folder
        before={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in source.iterdir() if p.is_file()}
        with patch('llm_router.chat',side_effect=AssertionError('no AI')):
            result=pipeline.complete_missing_kits(self.db,str(self.out))
            self.assertEqual(result,{'completed':1,'blocked':0,'unchecked':0})
            self.assertEqual(pipeline.complete_missing_kits(self.db,str(self.out))['completed'],0)
            self.assertEqual(pipeline.pending(self.db,str(self.out)),[])
        pack=self.out/'upload'/self.folder
        self.assertTrue(selltest_doctor.kit_ok(pack))
        import promise_check
        self.assertNotIn('kit', {key for key, _ in promise_check.check(self.db, self.out)})
        self.assertEqual(before,{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in source.iterdir() if p.is_file()})
        import telegram_inbox, tg_upload
        sent=[];chat=int('1234' '5678')
        ctx={'db_path':self.db,'products_dir':str(self.out),'chat_id':chat,
             'send_document':lambda path,caption='':sent.append(Path(path).name) or True,
             'send_text':lambda text,keyboard=None:True}
        with patch.dict(os.environ,{'TELEGRAM_CHAT_ID':str(chat)}),patch.object(telegram_inbox,'build_plugin_ctx',return_value=ctx):
            self.assertTrue(telegram_inbox.call_plugins('/upload '+str(self.aid),'sample',chat,plugins=[tg_upload])[0])
        self.assertEqual(len(sent),7)
        self.assertTrue(selltest_doctor.kit_ok(pack))
    def test_old_partial_upload_is_replaced_and_one_bad_source_is_isolated(self):
        pack=self.out/'upload'/self.folder;pack.mkdir(parents=True);(pack/'product.zip').write_bytes(b'broken')
        pb._record(self.db,self.aid+1,'built','../escape')
        result=pipeline.complete_missing_kits(self.db,str(self.out))
        self.assertEqual(result['completed'],1);self.assertEqual(result['blocked'],1)
        self.assertTrue(selltest_doctor.kit_ok(pack))
    def test_budget_reports_unchecked_and_held_pack_is_untouched(self):
        result=pipeline.complete_missing_kits(self.db,str(self.out),max_time_seconds=0)
        self.assertEqual(result['unchecked'],1)
        with patch.object(pb,'is_held',return_value=True):
            self.assertEqual(pipeline.complete_missing_kits(self.db,str(self.out))['completed'],0)
            self.assertEqual(pipeline.pending(self.db,str(self.out)),[])
        self.assertFalse((self.out/'upload'/self.folder).exists())
    def test_source_symlink_is_refused(self):
        outside=self.root/'outside';(self.out/self.folder).rename(outside)
        (self.out/self.folder).symlink_to(outside,target_is_directory=True)
        self.assertEqual(pipeline.complete_missing_kits(self.db,str(self.out))['blocked'],1)
        self.assertFalse((self.out/'upload'/self.folder).exists())
