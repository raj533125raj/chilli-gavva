"""November-shaped stale drafts, real saved success, measured buttons and weekly setup."""
import datetime as dt
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import auto_approve
import button_timing
import daily_report
import guardrails
import product_council

NOW=dt.datetime(2026,11,27,7,tzinfo=dt.timezone.utc)

class Truth(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.root=Path(temp.name);self.db=str(self.root/'robot.db')
        guardrails.connect(self.db).close()
    def draft(self,title,score,hours=294,verdict='PASS'):
        aid=guardrails.request_approval('public_draft',title,'Format: planner',
                                       f'Checker: {score}/100 | CHECKER: {verdict}',self.db)
        with guardrails.connect(self.db) as conn:
            conn.execute('UPDATE approvals SET ts=? WHERE id=?',((NOW-dt.timedelta(hours=hours)).isoformat(),aid))
        return aid
    def test_november_three_stale_drafts_are_decided_within_one_pass(self):
        ids=[self.draft('Focus Planner',88),self.draft('Client Workbook',90,verdict='REVISE'),
             self.draft('Teacher Calendar',42)]
        young=self.draft('Fresh worksheet',86,23)
        decisions=auto_approve.auto_decide_drafts(self.db,NOW)
        self.assertEqual({d['id'] for d in decisions},set(ids))
        self.assertEqual(guardrails.get_approval(young,self.db)['status'],'pending')
        self.assertFalse({i['id'] for i in guardrails.pending(self.db)} & set(ids))
    def test_quota_and_duplicate_and_broken_scores_reject_at_24h_without_approving_extra(self):
        auto_approve.save_settings({'enabled':True,'threshold':75,'daily_limit':0},self.db)
        aid=self.draft('Quota worksheet',90,24)
        self.assertEqual(auto_approve.auto_decide_drafts(self.db,NOW)[0]['action'],'rejected')
        with guardrails.connect(self.db) as conn:
            self.assertIn('Daily approval limit',conn.execute('SELECT reason FROM approvals WHERE id=?',(aid,)).fetchone()[0])
        self.assertEqual(auto_approve.count_auto_approvals_today(self.db,NOW),0)
        ids=[self.draft('Identical score '+str(i),89,25) for i in range(5)]
        self.assertEqual({d['id'] for d in auto_approve.auto_decide_drafts(self.db,NOW)},set(ids))
    def test_last_success_comes_from_alarm_or_saved_run_cache_never_dispatch(self):
        state=self.root/'state.json';state.write_text(json.dumps({'last_successful_run':'2026-11-27T06:00:00Z'}))
        self.assertEqual(daily_report.last_run_line({},now=NOW,state_path=state),
                         'Last good run: 60 min ago (saved run state)')
        self.assertEqual(daily_report.last_run_line({'minutes_since_last_success':7},now=NOW,state_path=state),
                         'Last good run: 7 min ago')
        for value in ('bad','2026-11-28T00:00:00Z'):
            state.write_text(json.dumps({'last_successful_run':value}))
            self.assertIn('successful run timestamp ledu',daily_report.last_run_line({'minutes_since_last_dispatch':1},now=NOW,state_path=state))
    def test_real_button_values_or_exact_missing_measurement(self):
        self.assertIn('last 24h measured press results levu',button_timing.line(self.db,NOW))
        for aid,minutes in enumerate((1,3,9),1):button_timing.record('sample',aid,self.db,NOW,{'minutes':minutes})
        self.assertIn('median: 3.0 min (3 tests',button_timing.line(self.db,NOW))
    def test_optional_missing_keys_weekly_only_and_rejections_use_buyer_words(self):
        reasons=['Groq: rate limit (429)', 'OpenRouter: key ledu', 'FreeLLMAPI: key ledu',
                 'GitHubModels: OFF — owner setup']
        with patch('llm_router.provider_reason_lines',return_value=reasons):
            text=daily_report.daily_text(self.db,NOW,status_fn=lambda:{},products_dir=self.root/'products')
            self.assertNotIn('OpenRouter',text);self.assertNotIn('FreeLLMAPI',text);self.assertNotIn('GitHubModels',text)
            self.assertIn('Groq: rate limit',text)
            weekly=daily_report.weekly_text(self.db,NOW)
            self.assertIn('Optional AI setup (weekly):',weekly);self.assertIn('OpenRouter',weekly)
        aid=self.draft('Buyer pack',80)
        product_council.log_debate(aid,1,'council_summary','REJECT','council judge says features missing',db_path=self.db)
        copy='\n'.join(product_council.get_council_card_lines(aid,self.db))
        self.assertNotIn('council',copy.lower());self.assertIn('useful details',copy)
