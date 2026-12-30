import datetime as dt
import os
from unittest.mock import patch
import unittest
import telegram_inbox as inbox
import tg_autolist
import tg_talk
import gumroad_autolist as auto
import test_cache
import tg_listed
import tests.test_cxdb_run as cxdb_run_tests
from tests.test_cxdb_run import NOW

CHAT=str(int('1234' '5678'))


def setUpModule():
    unittest.enterModuleContext(test_cache.small_site())     # the website is built here, its free pages are not the question


class Commands(unittest.TestCase):
    def setUp(self):
        cxdb_run_tests.Run.setUp(self)
        self.ctx={'db_path':self.db,'products_dir':str(self.products),'now':NOW,'chat_id':CHAT,
                  'send_text':self.messages.append,'state_get':lambda k,d=None:d,'state_set':lambda k,v:None}
        self.enterContext(patch.dict(os.environ,TELEGRAM_CHAT_ID=CHAT))
        self.enterContext(patch.object(auto,'Client',return_value=self.client))
        self.enterContext(patch.object(auto,'configured_token',return_value='fake'))
        self.enterContext(patch.object(inbox,'build_plugin_ctx',return_value=self.ctx))
        self.enterContext(patch.object(inbox,'record_plugin_crash',side_effect=AssertionError('plugin crash')))
    def call(self,text):
        handled,result=inbox.call_plugins(text,'unused',CHAT,db_path=self.db,now=self.ctx['now'])
        self.assertTrue(handled,text)
        if result.get('text'):self.messages.append(result['text'])
        self.assertLessEqual(len(self.messages[-1].splitlines()),15)
        self.assertTrue(self.messages[-1].splitlines()[-1].startswith('Next:'))
        return self.messages[-1]
    def test_on_requires_probe_and_explicit_owner(self):
        auto.put('probe',{'ok':False},self.db);auto.put('enabled',False,self.db)
        self.assertIn('Probe OK inka ledu',self.call('/autolist on'))
        self.assertFalse(auto.enabled(self.db))
        self.assertIsNone(tg_autolist.handle('/autolist on',dict(self.ctx,chat_id='stranger')))
        auto.put('probe',{'ok':True,'reason':'Gumroad probe OK'},self.db)
        self.assertIn('ON',self.call('/autolist on'));self.assertTrue(auto.enabled(self.db))
        self.assertIn('OFF',self.call('/autolist off'));self.assertFalse(auto.enabled(self.db))
    def test_status_and_guarded_phrase(self):
        self.call('/autolist off');self.call('pack 1 list chey');self.client.enable.assert_not_called()
        self.call('/autolist on');self.call('pack 1 list chey')
        self.client.enable.assert_called_once_with('pack-1')
        text=self.call('/autolist status');self.assertIn('Ee roju pettindi: 1',text)
        self.assertIn('Line lo',text)          # Y3-A: which pack comes next is decided by the full check of the run, not while he waits
    def test_unlist_and_guarded_relist_same_product_no_new_create(self):
        self.call('pack 1 list chey');self.call('/unlist 1')
        self.assertEqual(auto.listed_today(self.db,NOW),1)
        self.assertFalse(tg_listed.is_listed(1,self.db));self.assertEqual(auto.records(self.db)[1]['state'],'disabled')
        self.call('/autolist off');self.call('/relist 1');self.assertEqual(self.client.enable.call_count,1)
        self.call('/autolist on');self.assertIn('malli pettanu',self.call('/relist 1'))
        self.assertTrue(tg_listed.is_listed(1,self.db));self.assertEqual(self.client.create_product.call_count,1)
    def test_card_when_on_has_robot_count(self):
        data={'to_list':[],'listed':[],'drafts':0}
        text=tg_talk.sell_card_text(data,self.ctx)
        self.assertIn('Robot list chesindi: 0',text);self.assertIn('Next: /autolist status',text)
    def test_unlist_can_clean_known_uncertain_id(self):
        self.call('pack 1 list chey')
        with auto.connect(self.db) as conn:conn.execute("UPDATE gumroad_attempts SET state='uncertain' WHERE aid=1")
        self.assertIn('confirm kaaledu',self.call('/autolist on'))
        self.call('/unlist 1');self.assertIn('ON',self.call('/autolist on'))
    def test_other_action_phrases_still_require_commands(self):
        import owner_talk
        self.assertIsNotNone(owner_talk.action_hint('approve 1'))
        self.assertIsNotNone(owner_talk.action_hint('publish pack 1'))
        self.call('autolist off');self.assertTrue(auto.enabled(self.db))
        self.assertIn('Robot listing: ON',self.call('autolist'))
    def test_inbox_without_token_queues_for_the_secret_scoped_step(self):
        self.call('pack 1 list chey')
        with patch.object(auto,'configured_token',return_value=''):
            self.assertIn('request save chesanu',self.call('/unlist 1'))
            self.call('/unlist 1')
        self.client.disable.assert_not_called()
        self.assertEqual(len(auto.process_requests(self.db,self.products,NOW,self.client,self.messages.append)),1)
        self.client.disable.assert_called_once_with('pack-1')
        self.assertFalse(tg_listed.is_listed(1,self.db))
