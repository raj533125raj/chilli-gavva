import datetime as dt
import io
import json
import os
import urllib.error
from unittest.mock import patch
import llm_router as router
import llm_provider_state as state
from tests.router_test_support import RouterTestCase
from tests.test_llm_router_resilience import answer


class ProviderRecovery(RouterTestCase):
    def test_gemini_per_day_quota_waits_for_pacific_reset(self):
        now=dt.datetime(2026,12,6,7)
        body={'error':{'status':'RESOURCE_EXHAUSTED','details':[{'violations':[{'quotaId':'GenerateRequestsPerDayPerProjectPerModel-FreeTier'}]}]}}
        failure=urllib.error.HTTPError('https://example.invalid',429,'',{},io.BytesIO(json.dumps(body).encode()))
        scope=router._ROUTER_DB.set(self.db);self.addCleanup(router._ROUTER_DB.reset,scope)
        with patch.dict(os.environ,{'GEMINI_API_KEY':'fixture'},clear=True), patch.object(router,'_now',return_value=now), patch.object(router.guardrails,'record_call'), patch('urllib.request.urlopen',side_effect=failure) as http:
            self.assertIsNone(router._gemini('private question'))
            self.assertEqual(http.call_count,1)
            self.assertEqual(router.cooldown_until('Gemini',self.db),dt.datetime(2026,12,6,8))
            line=next(line for line in router.provider_reason_lines(self.db) if line.startswith('Gemini:'))
            self.assertIn('quota',line);self.assertIn('13:30 IST',line)
            self.assertNotIn('private',line)
        self.assertEqual(router.quota_reset('Gemini',now).hour,8)
        self.assertEqual(router.quota_reset('Gemini',dt.datetime(2026,7,6,5)).hour,7)

    def test_groq_duration_reset_headers_spread_requests(self):
        self.assertEqual(router._reset_seconds({'x-ratelimit-remaining-requests':'0','x-ratelimit-reset-requests':'1m2.5s'}),62.5)
        self.assertEqual(router._reset_seconds({'Retry-After':'90'}),90)
        self.assertEqual(router._reset_seconds({'Retry-After':'2','x-ratelimit-remaining-requests':'0','x-ratelimit-reset-requests':'1h'}),3600)

    def test_long_failed_cloudflare_gets_daily_recovery_when_other_ai_down(self):
        epoch=dt.datetime(2026,12,6,tzinfo=dt.timezone.utc).timestamp()
        with patch.object(state.time,'time',return_value=epoch-8*86400):
            state.observe('Cloudflare',router._CF_MODEL,False,'network',path=self.db)
        self.assertTrue(state.cloudflare_long_failure(self.db,epoch))
        state.weekly_probe_allowed('Cloudflare',self.db,claim=True,now=epoch)
        self.assertFalse(state.weekly_probe_allowed('Cloudflare',self.db,now=epoch+1))
        self.assertTrue(state.weekly_probe_allowed('Cloudflare',self.db,claim=True,now=epoch+1,recovery=True))
        self.assertFalse(state.weekly_probe_allowed('Cloudflare',self.db,claim=True,now=epoch+2,recovery=True))
        self.assertTrue(state.weekly_probe_allowed('Cloudflare',self.db,claim=True,now=epoch+86400,recovery=True))

    def test_chat_really_calls_native_cloudflare_after_two_failures_with_reserved_time(self):
        env={'GROQ_API_KEY':'fixture','GEMINI_API_KEY':'fixture','CF_API_TOKEN':'fixture','CF_ACCOUNT_ID':'account','GEMINI_MODEL':'gemini-3.8-flash'}
        seen=[]
        def http(req,timeout):
            seen.append((req.full_url,timeout))
            if 'cloudflare.com' in req.full_url:
                return io.BytesIO(json.dumps({'success':True,'result':{'response':'Mana fallback pani chestondi.'}}).encode())
            raise TimeoutError('fixture')
        with patch.dict(os.environ,env,clear=True), patch.object(router.guardrails,'can_call_llm',return_value=True), patch.object(router.guardrails,'record_call'), patch('urllib.request.urlopen',side_effect=http):
            self.assertEqual(router.chat('robot fallback test',db_path=self.db,use_cache=False),'Mana fallback pani chestondi.')
        self.assertTrue(any('/ai/run/' in url for url,_ in seen))
        self.assertTrue(all(0<timeout<=10 for _,timeout in seen))
        self.assertEqual(len(seen),3)

    def test_authentication_and_empty_answer_have_different_health_lines(self):
        with patch.dict(os.environ,{'GROQ_API_KEY':'fixture','GEMINI_API_KEY':'fixture'},clear=True):
            state.observe('Groq','model',False,'authentication',path=self.db)
            state.observe('Gemini','model',False,'empty_response',path=self.db)
            lines=router.provider_reason_lines(self.db)
        groq=next(line for line in lines if line.startswith('Groq:'))
        gemini=next(line for line in lines if line.startswith('Gemini:'))
        self.assertIn('Settings → Secrets and variables → Actions → GROQ_API_KEY',groq)
        self.assertIn('empty',gemini)
        self.assertNotIn('fixture','\n'.join(lines))

    def test_health_routes_each_provider_reason_through_real_plugin(self):
        import telegram_inbox as inbox
        import runtime_health
        chat=str(int('1234' '5678'));texts=[]
        ctx=dict(db_path=self.db,chat_id=chat,send_text=lambda text,keyboard=None:texts.append(text) or True)
        # B12-H: /health names only the helper that is down today (Gemini); a working one (Groq) is not news
        state.observe('Gemini','model',False,'timeout',path=self.db)
        state.observe('Groq','model',True,path=self.db)
        with patch.dict(os.environ,{'TELEGRAM_CHAT_ID':chat,'GROQ_API_KEY':'fixture','GEMINI_API_KEY':'fixture','CF_API_TOKEN':'fixture','CF_ACCOUNT_ID':'account'},clear=True), patch.object(inbox,'build_plugin_ctx',return_value=ctx), patch('daily_report._clock_status',return_value={}):
            handled,reply=inbox.call_plugins('/health','unused',chat,db_path=self.db)
        self.assertTrue(handled)
        text='\n'.join(texts)
        self.assertIn('AI down ee roju: Gemini:',text)
        for provider in ('Groq:','Cloudflare:'):
            self.assertNotIn(provider,text)
        self.assertEqual(text.count('Door bell:'),1)
        self.assertTrue(all(len(text.splitlines())<=5 for text in texts))

    def test_local_daily_caps_are_explained_without_claiming_provider_is_broken(self):
        with patch.dict(os.environ,{'GROQ_API_KEY':'fixture'},clear=True), patch.object(router,'_model_cap',return_value=1):
            for model in router._provider_models('Groq'):
                self.assertTrue(state.reserve('Groq',model,1,self.db))
            line=next(line for line in router.provider_reason_lines(self.db) if line.startswith('Groq:'))
        self.assertIn('Robot daily AI limit',line)
        self.assertIn('05:30 IST',line)
