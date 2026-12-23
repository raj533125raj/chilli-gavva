"""Setup uses the normal inbox, observed state and isolated storage."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import gumroad_autolist as auto
import guardrails
import owner_setup


class Setup(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = str(Path(tmp.name) / 'robot.db')
        guardrails.connect(self.db).close()
        self.env = patch.dict(os.environ, {'TELEGRAM_CHAT_ID': str(int('1234' '5678')), 'CHILLI_TEST': '1'})
        self.env.start()
        self.addCleanup(self.env.stop)

    def call(self, text):
        import telegram_inbox
        with patch('telegram_inbox.send_text', return_value=True):
            ok, reply = telegram_inbox.call_plugins(text, 'TEST', int('1234' '5678'), db_path=self.db)
        self.assertTrue(ok)
        return reply

    def test_only_next_step_and_five_lines(self):
        reply = self.call('/setup')
        self.assertIn('settings/pages', reply['text'])
        self.assertNotIn('Bing', reply['text'])
        self.assertLessEqual(len(reply['text'].splitlines()), 5)
        auto.put('site_health', {'state': 'live'}, self.db)
        self.assertIn('@chilligavvabot', self.call('/setup')['text'])
        auto.put('connected_public_channel', '@example', self.db)
        self.assertIn(owner_setup.BIO, self.call('/setup')['text'])
        self.assertIn('Done', str(self.call('/setup')['keyboard']))

    def test_cannot_manually_mark_observable_step(self):
        self.assertFalse(owner_setup.steps(self.db)[0]['done'])
        import tg_setup
        self.assertIsNone(tg_setup.handle('Setup done site', {'db_path': self.db}))

    def test_manual_bio_confirmation_and_empty_feed_wait(self):
        auto.put('site_health', {'state': 'live'}, self.db)
        auto.put('connected_public_channel', '@example', self.db)
        self.call('Setup done bio')
        self.assertTrue(owner_setup.steps(self.db)[2]['done'])
        self.assertFalse(owner_setup.steps(self.db)[3]['ready'])
        self.call('Setup done pins')
        self.assertFalse(owner_setup.steps(self.db)[3]['done'])

    def test_all_observations_remove_card_line(self):
        auto.put('site_health', {'state': 'live'}, self.db)
        auto.put('connected_public_channel', '@example', self.db)
        auto.put('setup_bio_done', True, self.db)
        import owner_todo
        owner_todo.mark_done('pinsrss', 'connect', self.db)
        import google_verification as v
        v.set_code('public-code-example', self.db)
        v.set_bing('AB'*16, self.db)
        auto.put('site_launch_check', {'verify': {'google': 'live', 'bing': 'live'}}, self.db)
        self.assertEqual(owner_setup.card_line(self.db), '')
        self.assertIn('Optional: ', self.call('/setup')['text'])          # S1-H-1: asked once, after every real step
        self.call('Setup skip name')
        self.assertEqual(self.call('/setup')['text'], 'Setup 7/7 ✅ anni ayyayi.\nNext: /todo')

    def test_other_chat_cannot_change_setup(self):
        import tg_setup
        self.assertIsNone(tg_setup.handle('Setup done bio', {'chat_id': '0', 'db_path': self.db}))
        self.assertFalse(auto.get('setup_bio_done', False, self.db))

    def test_todo_and_setup_have_disjoint_ownership(self):
        import owner_todo
        auto.put('site_health', {'state': 'live'}, self.db)
        auto.put('site_publish_result', {'state': 'live'}, self.db)
        auto.put('pin_rss_feeds', {'feeds': [{'url': 'https://example.com/pins/a.xml', 'items': 1}]}, self.db)
        auto.put('public_store_check', {'hidden': [{'name': 'Planner', 'reason': 'profile layout'}]}, self.db)
        sample = owner_todo._item('profile', 'sections', 75, 'Profile', '', '', '', '', '')
        pins = owner_todo._item('pinsrss', 'connect', 55, 'RSS', '', '', '', '', '')
        sample['bucket'] = pins['bucket'] = 'owner'
        with patch('owner_todo._all', return_value=[sample, pins]):
            self.assertEqual(owner_todo.items(self.db), [])
            self.assertEqual(owner_todo.counts(self.db), {})
        self.assertIn('pins', [r['key'] for r in owner_setup.pending(self.db)])
        self.assertNotIn('Pinterest RSS', self.call('/todo')['text'])

    def test_done_button_uses_real_callback_route(self):
        import telegram_inbox
        auto.put('site_health', {'state': 'live'}, self.db)
        auto.put('connected_public_channel', '@example', self.db)
        button = self.call('/setup')['keyboard']['inline_keyboard'][0][0]
        with patch('telegram_inbox.send_text', return_value=True) as send:
            reply = telegram_inbox.handle_callback('TEST', int('1234' '5678'), button['callback_data'], self.db)
        self.assertTrue(auto.get('setup_bio_done', False, self.db))
        self.assertIn('feed', reply)
        self.assertEqual(send.call_count, 1)
