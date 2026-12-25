import datetime as dt
import os
import unittest
from unittest.mock import patch,Mock
import tests.test_cxda_probe as cxda_probe_tests
import gumroad_autolist as auto
import tg_autolist


class Start(unittest.TestCase):
    def setUp(self):
        cxda_probe_tests.Probe.setUp(self)
        self.enterContext(patch.object(auto,'configured_token',return_value='fixture'))
        self.now=dt.datetime(2026,11,27,tzinfo=dt.timezone.utc)
    def start(self,now=None):return auto.maybe_start(self.db,self.root,now or self.now,self.client,self.messages.append)
    def test_first_normal_run_probes_then_arms_once_without_manual_workflow(self):
        self.assertTrue(self.start());self.assertTrue(auto.enabled(self.db))
        self.client.create_product.assert_called_once_with(published=False)
        self.client.delete.assert_called_once_with('draft')
        self.assertEqual(self.messages,['Gumroad probe OK — robot ippudu list chestundi (stop: /autolist off)'])
        self.assertTrue(self.start());self.assertEqual(len(self.messages),1)
        self.client.create_product.assert_called_once()
    def test_recent_failure_waits_full_day_then_retries(self):
        auto.put('probe',{'ok':False,'at':self.now.isoformat()},self.db)
        self.assertFalse(self.start(self.now+dt.timedelta(hours=23)))
        self.client.create_product.assert_not_called()
        self.assertTrue(self.start(self.now+dt.timedelta(hours=24)))
    def test_owner_off_before_or_during_probe_always_wins(self):
        owner=str(int('1234' '5678'))
        with patch.dict(os.environ,{'TELEGRAM_CHAT_ID':owner}):
            tg_autolist.handle('/autolist off',{'db_path':self.db,'chat_id':owner,'now':self.now})
        self.assertFalse(self.start());self.client.check_token.assert_not_called()
        auto.put('owner_off',False,self.db)
        self.client.check_token.side_effect=lambda:auto.put('owner_off',True,self.db)
        self.assertFalse(self.start());self.assertFalse(auto.enabled(self.db))
    def test_absent_token_or_pause_never_probes(self):
        with patch.object(auto,'configured_token',return_value=''):
            self.assertFalse(self.start())
        import guardrails
        guardrails.set_paused(True,self.db)
        self.assertFalse(self.start());self.client.check_token.assert_not_called()
    def test_old_successful_disabled_account_stays_disabled(self):
        auto.put('probe',{'ok':True},self.db);auto.put('enabled',False,self.db)
        self.assertFalse(self.start());self.assertFalse(auto.enabled(self.db))

    def test_unresolved_remote_result_blocks_automatic_rearming_and_new_probe(self):
        with auto.connect(self.db) as conn:
            conn.execute("INSERT INTO gumroad_attempts VALUES(51,1,'2026-11-26','uncertain',NULL,NULL,'sheets','Checked Pack')")
        self.assertFalse(self.start())
        self.client.check_token.assert_not_called()
        self.assertFalse(auto.enabled(self.db))
