"""Fake provider clocks prove deadlines, persistent pacing/cache, and real offline kits."""
import datetime as dt
import importlib
import io
import json
import os
from pathlib import Path
import socket
import tempfile
import unittest
import urllib.error
from unittest.mock import patch
import llm_router as router
import llm_provider_state as state
from tests.router_test_support import RouterTestCase


def answer(text='Useful answer'):
    return io.BytesIO(json.dumps({'choices':[{'message':{'content':text}}]}).encode())


class Bounds(RouterTestCase):
    def setUp(self):
        super().setUp()
        self.enterContext(patch.dict(os.environ,{'GROQ_API_KEY':'sample-groq','GEMINI_API_KEY':'sample-gemini',
            'CF_API_TOKEN':'sample-cloudflare','CF_ACCOUNT_ID':'sample-account','OPENROUTER_API_KEY':'sample-router',
            'OPENROUTER_MODEL':'sample-model','GITHUB_ACTIONS':'true'},clear=True))
        self.enterContext(patch.object(router.guardrails,'can_call_llm',return_value=True))
        self.record=self.enterContext(patch.object(router.guardrails,'record_call'))
        self.enterContext(patch('socket.socket.connect',side_effect=AssertionError('offline')))
    def test_429_then_timeouts_obey_whole_chain_deadline_and_rest_next_prompt(self):
        clock=[0.0];timeouts=[]
        def transport(req,timeout):
            timeouts.append(timeout)
            if 'groq.com' in req.full_url:
                raise urllib.error.HTTPError(req.full_url,429,'rate limit',{'Retry-After':'1800'},io.BytesIO())
            clock[0]+=timeout
            raise socket.timeout('sample failure')
        with patch.object(router.time,'monotonic',side_effect=lambda:clock[0]),patch('urllib.request.urlopen',side_effect=transport) as network:
            self.assertIsNone(router.chat('Bounded draft request',size='large',db_path=self.db))
            self.assertLessEqual(clock[0],45)
            self.assertLessEqual(max(timeouts),20)
            count=network.call_count
            self.assertIsNone(router.chat('Another draft while helpers rest',size='large',db_path=self.db))
            self.assertLessEqual(network.call_count-count,1)  # only an untried provider may be probed
        self.assertTrue(router.in_cooldown('Groq',self.db))
        self.assertTrue(router.in_cooldown('Gemini',self.db))
    def test_slow_budget_state_access_cannot_start_a_request_after_deadline(self):
        clock=[0.0]
        def reserve(*args):
            clock[0]+=46
            return True
        with patch.object(router.time,'monotonic',side_effect=lambda:clock[0]), \
             patch.object(state,'reserve',side_effect=reserve),patch('urllib.request.urlopen') as network:
            self.assertIsNone(router.chat('Delayed state reservation',size='large',db_path=self.db))
        network.assert_not_called()
    def test_cache_is_hashed_scoped_scrubbed_and_expires(self):
        clock=[1000.0]
        with patch.object(state.time,'time',side_effect=lambda:clock[0]), \
             patch('urllib.request.urlopen',side_effect=lambda *a,**k:answer()) as network:
            self.assertEqual(router.chat('Private exact prompt',db_path=self.db),'Useful answer')
            self.assertEqual(router.chat('Private exact prompt',db_path=self.db),'Useful answer')
            self.assertEqual(network.call_count,1);self.assertEqual(self.record.call_count,1)
            with state._connection(self.db) as conn:
                key,reply=conn.execute('SELECT key,reply FROM llm_reply_cache').fetchone()
                self.assertEqual(len(key),64);self.assertNotIn('Private exact prompt',key)
                self.assertEqual(reply,'Useful answer')
            clock[0]+=901
            self.assertEqual(router.chat('Private exact prompt',db_path=self.db),'Useful answer')
            self.assertEqual(network.call_count,2)
    def test_cache_survives_new_connection_but_owner_budget_gate_still_wins(self):
        with patch('urllib.request.urlopen',side_effect=lambda *a,**k:answer()) as network:
            router.chat('Cached product spec',db_path=self.db)
            with patch.object(router.guardrails,'can_call_llm',return_value=False):
                self.assertIsNone(router.chat('Cached product spec',db_path=self.db))
            self.assertEqual(router.chat('Cached product spec',db_path=self.db),'Useful answer')
            self.assertEqual(network.call_count,1)
    def test_provider_requests_are_spread_with_a_small_atomic_gap(self):
        with patch.object(state.time,'time',return_value=1000):
            self.assertEqual(state.request_gap('Gemini',self.db),0)
            self.assertEqual(state.request_gap('Gemini',self.db),0.5)
            self.assertEqual(state.request_gap('Gemini',self.db),1)
            self.assertIsNone(state.request_gap('Gemini',self.db))
            self.assertEqual(state.request_gap('Groq',self.db),0)
    def test_hosted_all_provider_rest_does_not_try_local_ollama(self):
        import workforce
        for name in ('Groq','Gemini','Cloudflare','OpenRouter'):router.set_cooldown(name,db_path=self.db)
        with patch('urllib.request.urlopen') as network,patch('engine.AutonomousResearchEngine.generate_with_ollama',side_effect=AssertionError('no local wait')):
            self.assertIsNone(workforce.default_llm(self.db)('AI helpers resting'))
        network.assert_not_called()


class OfflineWork(unittest.TestCase):
    def test_real_kit_backfill_still_finishes_with_all_ai_helpers_resting(self):
        from tests import test_cxfc_kits as fixtures
        if fixtures.Image is None:self.skipTest('Pillow required')
        fixture=fixtures.Kits('test_source_symlink_is_refused');fixture.setUp();self.addCleanup(fixture.doCleanups)
        import product_pipeline
        import workforce
        with patch.dict(os.environ,{'GITHUB_ACTIONS':'true'}), \
             patch.object(router,'chat',return_value=None), \
             patch('engine.AutonomousResearchEngine.generate_with_ollama',side_effect=AssertionError('must not block')):
            self.assertIsNone(workforce.default_llm(fixture.db)('sample draft request'))
            result=product_pipeline.complete_missing_kits(fixture.db,str(fixture.out))
        self.assertEqual(result['completed'],1)
        self.assertTrue((fixture.out/'upload'/fixture.folder/'product.zip').is_file())
