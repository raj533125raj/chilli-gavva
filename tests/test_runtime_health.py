import datetime as dt
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import export_status
import message_diet
import run_failure
import runtime_health as health
import telegram_inbox as inbox

NOW=dt.datetime(2026,11,29,14,tzinfo=dt.timezone.utc)


class OperationalHealth(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.root=Path(temp.name);self.db=str(self.root/'robot.db');self.state=self.root/'robot-failure-state.json'
        self.enterContext(patch.dict(os.environ,RUNNER_TEMP=str(self.root)))

    def fixture(self):
        health.record_step(self.state,'save',0,None,4,NOW-dt.timedelta(minutes=5))
        health.record_step(self.state,'tests',1,'RuntimeError: the step could not finish.',90,NOW)
        for i,fallback in enumerate(('current','fallback','fallback')):
            run_failure.record_run(self.state,'success',{'GITHUB_RUN_ID':str(i+1),'ROBOT_FALLBACK':fallback},NOW.timestamp()-i)
        self.assertTrue(message_diet.dispatch('Sale vachindi fixture',lambda text:True,self.db,NOW))
        self.assertFalse(message_diet.dispatch('Sale vachindi failed delivery',lambda text:False,self.db,NOW))
        run_failure.save_count(self.state,2)

    def test_all_five_facts_survive_failure_counter_save_and_are_public_safe(self):
        self.fixture()
        facts=health.snapshot(self.db,NOW,self.state)
        self.assertEqual(facts['last_good_save'],'2026-11-29T13:55:00Z')
        self.assertEqual(facts['last_failed_step'],'tests')
        self.assertEqual((facts['fallback_count_today'],facts['test_minutes'],facts['messages_sent_today']),(2,1.5,1))
        line=health.public_line(self.db,NOW,self.state)
        self.assertNotIn('\n',line)
        self.assertIn('messages today 1',line)
        self.assertNotIn('fixture',line)
        with patch.object(health,'snapshot',return_value=facts):
            output=self.root/'status.json'
            export_status.write_status(str(output),self.db)
            status=json.loads(output.read_text())
        self.assertEqual(status['robot_health'],line)
        self.assertNotIn('Sale vachindi',json.dumps(status))

    def test_script_wrapper_records_real_step_failure_tests_elapsed_and_good_save(self):
        summary=self.root/'failure.txt'
        self.assertEqual(run_failure.run_step('tests',[sys.executable,'-c',"raise RuntimeError('private fixture detail')"],summary),1)
        self.assertEqual(run_failure.run_step('save',[sys.executable,'-c','print("verified save fixture")'],summary),0)
        facts=health.snapshot(self.db,dt.datetime.now(dt.timezone.utc)+dt.timedelta(seconds=1),self.state)
        self.assertEqual(facts['last_failed_step'],'tests')
        self.assertIsNotNone(facts['last_good_save'])
        self.assertIsNotNone(facts['test_minutes'])
        self.assertGreaterEqual(facts['test_minutes'],0)
        self.assertNotIn('private fixture detail',health.public_line(self.db,path=self.state))

    def test_real_plugin_is_short_owner_only_and_cache_counts_survive_db_rollback(self):
        self.fixture();before=self.state.read_bytes()
        ctx={'db_path':self.db,'chat_id':int('1234' '5678'),'now':NOW}
        with patch.dict(os.environ,TELEGRAM_CHAT_ID=str(ctx['chat_id'])),patch.object(inbox,'build_plugin_ctx',return_value=ctx):
            handled,result=inbox.call_plugins('/health','fixture',ctx['chat_id'],db_path=self.db,now=NOW)
            self.assertTrue(handled)
        self.assertLessEqual(len(result['text'].splitlines()),5)
        self.assertIn('messages 1',result['text'])
        self.assertTrue(result['text'].splitlines()[-1].startswith('Next:'))
        Path(self.db).unlink()
        self.assertEqual(health.snapshot(self.db,NOW,self.state)['messages_sent_today'],1)
        self.assertEqual(self.state.read_bytes(),before)

    def test_missing_or_malformed_facts_stay_unknown_without_creating_files(self):
        facts=health.snapshot(self.db,NOW,self.state)
        self.assertTrue(all(value is None for value in facts.values()))
        self.assertFalse(self.state.exists());self.assertFalse(Path(self.db).exists())
        self.state.write_text(json.dumps({'operational_health':{'last_good_save':'private-credential',
            'last_failed_step':'/private/owner.db','last_failed_reason':'private-credential','test_minutes':float('nan')}}))
        line=health.public_line(self.db,NOW,self.state)
        self.assertNotIn('private',line)
        self.assertNotIn('nan',line)


if __name__=='__main__':unittest.main()
