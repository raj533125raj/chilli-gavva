"""November 28 owner card uses measured runs, one setup step and weekly CF rest."""
import datetime as dt
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
import daily_report
import guardrails
import gumroad_autolist as auto
import llm_provider_state as providers
import promise_check
import run_facts
import telegram_inbox as inbox

NOW=dt.datetime(2026,11,28,14,tzinfo=dt.timezone.utc)


class Messages(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.root=Path(temp.name);self.db=str(self.root/'robot.db')
        guardrails.connect(self.db).close()

    def failing_week(self):
        import llm_router
        for n in range(8):
            stamp=(NOW-dt.timedelta(days=n)).date().isoformat()
            with guardrails.connect(self.db) as conn:
                conn.execute('CREATE TABLE IF NOT EXISTS provider_log(day TEXT,provider TEXT,ok INTEGER,fail INTEGER)')
                conn.execute("INSERT INTO provider_log VALUES(?,'Cloudflare',0,1)",(stamp,))

    def test_run_ledger_is_read_when_alarm_cache_is_empty(self):
        promise_check.record_build_cycle(self.db,NOW-dt.timedelta(minutes=9))
        line=daily_report.last_run_line({},self.db,NOW,self.root/'missing.json')
        self.assertIn('9 min ago (build run ledger)',line)
        self.assertNotIn('unknown',line)
        self.assertIsNotNone(run_facts.latest(self.db,NOW))

    def test_one_owner_setup_step_and_listing_count_when_on(self):
        auto.put('probe',{'ok':True},self.db)
        auto.put('enabled',True,self.db)
        with auto.connect(self.db) as conn:
            conn.execute('INSERT OR IGNORE INTO gumroad_success VALUES(?,?)',(auto.local_day(NOW),51))
        with patch.object(auto,'configured_token',return_value=''):
            text=daily_report.daily_text(self.db,NOW,status_fn=lambda:{},products_dir=self.root/'products')
        self.assertIn('Robot list chesindi: 1',text)
        self.assertIn('/gumroad guide',text)
        self.assertIn('Secrets and variables → Actions → New repository secret',text)
        self.assertNotIn('/listnext — ready Pack ni',text)

    def test_gumroad_guide_reaches_real_loader(self):
        chat=str(int('1234' '5678'));ctx={'db_path':self.db,'chat_id':chat}
        with patch.dict(os.environ,TELEGRAM_CHAT_ID=chat),patch.object(inbox,'build_plugin_ctx',return_value=ctx):
            handled,reply=inbox.call_plugins('/gumroad guide','unused',chat,db_path=self.db)
        self.assertTrue(handled)
        for phrase in ('Advanced','Create application','Generate access token','GUMROAD_ACCESS_TOKEN'):
            self.assertIn(phrase,reply['text'])

    def test_cloudflare_gets_one_probe_per_week_and_one_weekly_report_line(self):
        self.failing_week();epoch=NOW.timestamp()
        self.assertTrue(providers.cloudflare_long_failure(self.db,epoch))
        self.assertTrue(providers.weekly_probe_allowed('Cloudflare',self.db,claim=True,now=epoch))
        self.assertFalse(providers.weekly_probe_allowed('Cloudflare',self.db,claim=True,now=epoch+86400))
        self.assertTrue(providers.weekly_probe_allowed('Cloudflare',self.db,claim=True,now=epoch+7*86400))
        with patch.object(providers.time,'time',return_value=epoch):
            daily=daily_report.daily_text(self.db,NOW,status_fn=lambda:{},products_dir=self.root/'products')
            weekly=daily_report.weekly_text(self.db,NOW)
        self.assertNotIn('Cloudflare FAIL',daily)
        self.assertNotIn('Cloudflare:',daily)
        self.assertEqual(weekly.count('Cloudflare weekly check:'),1)

    def test_measured_success_resumes_cloudflare_and_missing_db_is_not_created(self):
        self.failing_week()
        with patch.object(providers.time,'time',return_value=NOW.timestamp()):
            providers.observe('Cloudflare','model',True,path=self.db)
            self.assertFalse(providers.cloudflare_long_failure(self.db))
        missing=self.root/'missing.db'
        self.assertIsNone(run_facts.latest(missing,NOW));self.assertFalse(missing.exists())

    def test_transport_really_suppresses_daily_cloudflare_requests(self):
        import llm_router
        import urllib.request
        self.failing_week()
        request=urllib.request.Request('https://api.cloudflare.com/client/v4/accounts/example/ai/run/model')
        scope=llm_router._ROUTER_DB.set(self.db)
        self.addCleanup(llm_router._ROUTER_DB.reset,scope)
        epoch=NOW.timestamp()
        with patch.object(providers.time,'time',return_value=epoch) as clock, \
             patch.object(llm_router.urllib.request,'urlopen',side_effect=OSError('offline fixture')) as http:
            for offset in (0,86400,2*86400):
                clock.return_value=epoch+offset
                llm_router._request_json(request,'Cloudflare','@cf/meta/llama-3.1-8b-instruct-fp8',10,lambda d:'answer')
            self.assertEqual(http.call_count,1)
            clock.return_value=epoch+7*86400
            llm_router._request_json(request,'Cloudflare','@cf/meta/llama-3.1-8b-instruct-fp8',10,lambda d:'answer')
            self.assertEqual(http.call_count,2)
