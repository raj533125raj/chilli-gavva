import datetime as dt
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import owner_talk
import telegram_inbox as inbox


class OwnerTalk(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.chat = str(int('1234' '5678'))
        self.ctx = dict(chat_id=self.chat, db_path=str(Path(self.tmp.name)/'db'),
                        products_dir=str(Path(self.tmp.name)/'products'),
                        now=dt.datetime(2026,12,5,7,tzinfo=dt.timezone.utc))
        env = patch.dict(os.environ, TELEGRAM_CHAT_ID=self.chat)
        env.start(); self.addCleanup(env.stop)

    def test_prompt_has_glossary_real_facts_without_owner_identifier(self):
        facts = dict(listed=10, drafts=3, ready_packs=2, needs_fix=1)
        with patch('daily_report.owner_numbers',return_value=facts), patch('llm_router.chat',return_value='Mana Packs 2 ready ga unnayi.') as chat:
            result = owner_talk.answer('naa latest run gurinchi cheppu '+self.chat,self.ctx)
        prompt = chat.call_args.args[0]
        self.assertIn('Promise build:',prompt)
        self.assertIn('"listed": 10',prompt)
        self.assertNotIn(self.chat,prompt)
        self.assertLessEqual(len(result['text'].splitlines()),5)

    def test_english_model_drift_is_clarified(self):
        for value in ("Sure, let's make the output clean. Keep units consistent (kg/lb).",
                      'In software, a promise means a value that will be available later'):
            with patch('llm_router.chat',return_value=value):
                text = owner_talk.answer('naa custom question enti',self.ctx)['text']
            self.assertIn('Ardham kaaledu',text)
            self.assertNotIn('kg/lb',text)
            self.assertEqual(text.count('/'),2)

    def test_real_inbox_fallback_uses_short_spoken_answer(self):
        with patch.object(inbox,'build_plugin_ctx',return_value=self.ctx), patch('llm_router.chat',return_value='Mana robot pani chestondi.\n'*10):
            handled,reply = inbox.call_plugins('naa last input gurinchi cheppu','unused',self.chat,db_path=self.ctx['db_path'])
        self.assertTrue(handled)
        self.assertLessEqual(len(reply['text'].splitlines()),5)

    def test_two_next_lines_are_not_kept(self):
        text=owner_talk.short_answer('Mana robot ready ga undi.\nNext: /status\nNext: /doctor')
        self.assertEqual(text.count('Next:'),1)

    def test_twenty_offline_questions_use_real_counts_and_glossary(self):
        questions = ['Promises enti','Doctor enti','autolist enti','sell test enti',
                     'drafts enni','Pack enti','Council enti','Sample enti','door bell enti',
                     'listed enni','sales enni','robot ela undi','outputs simple ga ela cheyali',
                     'Nv na last input chudu edit chesa nv ayena ne reply marchaledhu',
                     'Pin enti','Store enti','approval enti','needs fix enti','AI enduku down','em cheyali ippudu']
        self.assertEqual(len(questions),20)
        with patch('daily_report.owner_numbers',return_value=dict(ready_packs=2,listed=10,drafts=3,needs_fix=1)), patch('llm_router.chat',side_effect=AssertionError('offline')):
            for question in questions:
                with self.subTest(question=question):
                    text = owner_talk.answer(question,self.ctx)['text']
                    self.assertLessEqual(len(text.splitlines()),5)
                    self.assertNotIn('kg/lb',text)
                    self.assertNotIn('Sure',text)
                    self.assertNotIn('In software',text)
            self.assertIn('Pack files',owner_talk.answer('Promises enti',self.ctx)['text'])
            self.assertIn('10',owner_talk.answer('listed enni',self.ctx)['text'])
            self.assertIn('record kaaledu',owner_talk.answer('sales enni',self.ctx)['text'])

    def test_promise_question_reachable_through_real_registry_without_ai(self):
        with patch.object(inbox,'build_plugin_ctx',return_value=self.ctx), patch('llm_router.chat',side_effect=AssertionError('offline')):
            handled, reply = inbox.call_plugins('Promises enti','unused',self.chat,db_path=self.ctx['db_path'])
        self.assertTrue(handled)
        self.assertIn('Pack files',reply['text'])

    def test_english_nouns_do_not_count_as_spoken_tenglish(self):
        for model_reply in ('Here is the answer. You can organize the robot using a table.',
                            'Counts are ready. They can be shown in a table.'):
            with self.subTest(model_reply=model_reply), patch('llm_router.chat',return_value=model_reply):
                text=owner_talk.answer('naa custom question enti',self.ctx)['text']
            self.assertIn('Ardham kaaledu',text)
            self.assertIn('/status',text)
            self.assertIn('/doctor',text)
            self.assertNotIn('Here is',text)
            self.assertNotIn('Counts are ready',text)
