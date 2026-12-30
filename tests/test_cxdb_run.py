import datetime as dt
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
import guardrails
import gumroad_autolist as auto
from gumroad_api import APIError
from listing_builder import Listing, PROFILE
import selltest
import test_cache
import tg_listed
from tests.test_cxcd_listing import ReadyPacksFixture

NOW=dt.datetime(2026,11,27,19,tzinfo=dt.timezone.utc)


class Run(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.products=Path(temp.name);self.db=str(self.products/'robot.db');self.messages=[]
        self.client=Mock();self.client.list_products.return_value=[];self.client.create_product.side_effect=lambda **kw:{'id':kw['permalink'],'short_url':'https://gumroad.com/l/'+kw['permalink']}
        self.packs=[]
        for aid,kind in ((1,'sheets'),(2,'sheets'),(3,'resume')):
            pack=self.products/f'{aid}-pack';pack.mkdir();(pack/'product.zip').write_bytes(b'content')
            self.packs.append(Listing(aid,pack,{1:'Families Budget Spreadsheet',2:'Families Bill Payment Workbook',3:'Applicants Resume Application Template'}[aid],'<p>Checked files</p>',int('1'+'00'),'usd',('budget',),pack/'product.zip',pack/'cover.png',kind,'Real files'))
            with guardrails.connect(self.db) as conn:
                conn.execute("INSERT INTO approvals(id,kind,title,payload,status) VALUES(?,'public_draft',?,'{}','approved')",(aid,'Pack'))
        self.enterContext(test_cache.small_site())            # the website is built here, its free pages are not the question
        self.enterContext(patch.object(auto,'choices',side_effect=lambda *a:self.packs))
        self.enterContext(patch.object(auto.listing_builder,'build',side_effect=lambda path,*a:next(p for p in self.packs if p.pack==path)))
        self.final=self.enterContext(patch.object(auto,'final_buyer_check'))
        self.enterContext(patch.object(auto,'truth_hold',return_value=[]))   # CTH-1 gate: own tests in test_cth; fake zips here
        self.start=self.enterContext(patch.object(selltest,'start_listed'))
        self.enterContext(patch('shop_pictures.before_publish'))   # T3-A-1: fake packs here have no pictures; that gate has its own tests
        auto.put('probe',{'ok':True},self.db);auto.put('enabled',True,self.db)
    def run_auto(self,now=NOW,**kwargs):
        return auto.run(self.db,self.products,now,self.client,self.messages.append,**kwargs)
    def test_default_off_and_probe_required(self):
        auto.put('enabled',False,self.db);self.assertEqual(self.run_auto(),[])
        auto.put('enabled',True,self.db);auto.put('probe',{'ok':False},self.db);self.assertEqual(self.run_auto(),[])
        self.client.upload_file.assert_not_called()
    def test_two_per_ist_day_niche_rotation_and_same_receipt(self):
        self.assertEqual(self.run_auto(),[1,3]);self.assertEqual(self.run_auto(),[])
        self.assertEqual(set(tg_listed.listed_ids(self.db)),{1,3})
        self.assertEqual(auto.listed_today(self.db,NOW),2)
        self.assertEqual(auto.local_day(NOW),'2026-11-28')
        self.assertEqual(self.run_auto(NOW+dt.timedelta(days=1)),[2])
        self.assertEqual(self.final.call_count,3);self.assertEqual(self.start.call_count,3)
        self.assertEqual(self.client.enable.call_count,3)
        for call in self.client.create_product.call_args_list:self.assertFalse(call.kwargs['published'])
        self.assertTrue(any('Undo: /unlist 1' in m for m in self.messages))
    def test_failure_disabled_retry_tomorrow_and_max_two_tries(self):
        self.client.enable.side_effect=APIError('API down',500)
        self.assertEqual(self.run_auto(only_id=1),[])
        self.client.disable.assert_called_once_with('pack-1')
        self.assertFalse(tg_listed.listed_ids(self.db))
        self.assertEqual(self.run_auto(only_id=1),[])
        self.client.get_product.return_value={'id':'pack-1','url':'https://gumroad.com/l/pack-1'}
        self.assertEqual(self.run_auto(NOW+dt.timedelta(days=1),only_id=1),[])
        self.assertEqual(self.run_auto(NOW+dt.timedelta(days=2),only_id=1),[])
        self.assertEqual(auto.records(self.db)[1]['tries'],2)
        self.assertEqual(self.client.create_product.call_count,1)
    def test_auth_failure_turns_off_and_requires_probe(self):
        self.client.upload_file.side_effect=APIError('scope ledu (403)',403)
        self.assertEqual(self.run_auto(),[]);self.assertFalse(auto.enabled(self.db))
        self.assertIn('scope ledu',self.messages[-1]);self.assertEqual(self.client.upload_file.call_count,1)
    def test_unknown_created_product_is_not_retried(self):
        self.client.create_product.side_effect=APIError('Product id ledu')
        self.assertEqual(self.run_auto(),[]);self.assertFalse(auto.enabled(self.db))
        self.assertEqual(auto.records(self.db)[1]['state'],'uncertain')
    def test_rejected_create_retries_next_day_without_ambiguous_duplicate(self):
        create=self.client.create_product.side_effect
        self.client.create_product.side_effect=APIError('API limit vachindi (429)',429)
        self.assertEqual(self.run_auto(only_id=1),[])
        self.assertTrue(auto.enabled(self.db));self.assertEqual(auto.records(self.db)[1]['state'],'failed')
        self.client.create_product.side_effect=create
        self.assertEqual(self.run_auto(NOW+dt.timedelta(days=1),only_id=1),[1])
        self.assertEqual(auto.records(self.db)[1]['tries'],2)
    def test_failed_buyer_check_never_enables(self):
        self.final.side_effect=APIError('Buyer check full pass kaaledu')
        self.assertEqual(self.run_auto(only_id=1),[]);self.client.enable.assert_not_called()
        self.assertFalse(tg_listed.listed_ids(self.db))
    def test_crashed_reservation_blocks_duplicate_worker(self):
        with auto.connect(self.db) as conn:
            conn.execute('INSERT INTO gumroad_attempts VALUES(1,1,?,\'working\',NULL,NULL,\'sheets\',\'Pack\')',(auto.local_day(NOW),))
        self.assertEqual(self.run_auto(),[]);self.client.upload_file.assert_not_called()
    def test_missing_link_disables_draft(self):
        self.client.create_product.side_effect=None;self.client.create_product.return_value={'id':'p'}
        self.assertEqual(self.run_auto(only_id=1),[]);self.client.disable.assert_called_once_with('p')
    def test_paused_robot_never_lists(self):
        with patch.object(guardrails,'automation_allowed',return_value=False):self.assertEqual(self.run_auto(),[])
        self.client.upload_file.assert_not_called()
    def test_listing_notice_retries_even_after_owner_turns_switch_off(self):
        self.assertEqual(auto.run(self.db,self.products,NOW,self.client,lambda text:False,only_id=1),[1])
        auto.put('enabled',False,self.db)
        self.run_auto()
        self.assertTrue(any('Gumroad lo pettanu' in message for message in self.messages))
        sent=len(self.messages);self.run_auto();self.assertEqual(len(self.messages),sent)
        self.assertEqual(self.client.create_product.call_count,1)


class RealRun(ReadyPacksFixture):
    def test_two_actual_buyer_packs_publish_only_after_full_buyer_check(self):
        for pack in (self.products/'upload').iterdir():
            (pack/PROFILE).write_text(json.dumps({'price_cents':int('3'+'00')}))
        auto.put('probe',{'ok':True},self.db);auto.put('enabled',True,self.db)
        client=Mock();client.list_products.return_value=[];client.create_product.side_effect=lambda **kw:{'id':kw['permalink'],'url':'https://gumroad.com/l/'+kw['permalink']}
        from tests.t3_store import keep_pictures;keep_pictures(client)
        def enable(pid):
            self.assertGreaterEqual(len(client.get_product(pid)['covers']),4)   # T3-A-1
            aid=int(pid.split('-')[-1]);pack=next((self.products/'upload').glob(f'{aid}-*'))
            result=json.loads((pack/'buyer-review/check.json').read_text())
            self.assertEqual(result['after']['score'],100)
            self.assertTrue(all(result['after']['checks'].values()))
            self.assertFalse(tg_listed.is_listed(aid,self.db))
        client.enable.side_effect=enable
        result=auto.run(self.db,self.products,self.ctx['now'],client,self.texts.append)
        self.assertEqual(set(result),{51,52},self.texts)
        self.assertEqual(set(tg_listed.listed_ids(self.db)),{51,52})
        self.assertEqual({p['start_day'] for p in selltest.active(self.db)['packs']},{'2026-11-26'})
