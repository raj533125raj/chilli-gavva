"""Membership updates enter the real polling handler; no Telegram network calls."""
import copy
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import guardrails
import gumroad_autolist as auto
import telegram_inbox as inbox

OWNER = int('1234' '5678')


class Channel(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = str(Path(tmp.name)/'robot.db')
        guardrails.connect(self.db).close()
        self.event = {'update_id': 1, 'my_chat_member': {
            'chat': {'type': 'channel', 'id': -99, 'username': 'buyer_packs'}, 'from': {'id': OWNER},
            'new_chat_member': {'status': 'administrator', 'can_post_messages': True,
                                'user': {'is_bot': True, 'username': 'chilligavvabot'}}}}

    def run_event(self, event):
        with patch('telegram_inbox.fetch_updates', return_value=[event]), patch('telegram_inbox.acknowledge_update'), patch('telegram_inbox.send_text', return_value=True) as send:
            inbox.process_updates('TEST', OWNER, self.db)
        return send

    def test_connect_once_stays_off_until_owner_on_and_removal_stops(self):
        send = self.run_event(self.event)
        self.assertEqual(send.call_count, 1)
        self.assertIn('/channel on', send.call_args.args[2])
        self.assertEqual(auto.get('connected_public_channel', '', self.db), '@buyer_packs')
        self.assertEqual(auto.get('public_channel', '', self.db), '')
        repeat = copy.deepcopy(self.event)
        repeat['update_id'] = 2
        self.assertEqual(self.run_event(repeat).call_count, 0)
        with patch.dict(os.environ, {'TELEGRAM_CHAT_ID': str(OWNER)}):
            ok, reply = inbox.call_plugins('/channel on', 'TEST', OWNER, self.db)
        self.assertTrue(ok)
        self.assertEqual(auto.get('public_channel', '', self.db), '@buyer_packs')
        repeat['update_id'] = 3
        repeat['my_chat_member']['from']['id'] = 0  # removal by any admin must stop posts
        repeat['my_chat_member']['new_chat_member']['status'] = 'left'
        self.assertEqual(self.run_event(repeat).call_count, 1)
        self.assertEqual(auto.get('public_channel', '', self.db), '')
        repeat['update_id'] = 4
        self.assertEqual(self.run_event(repeat).call_count, 0)

    def test_private_other_owner_other_bot_or_missing_permission_rejected(self):
        for path, value in [('from', {'id': 0}), ('chat', {'type': 'channel', 'id': -99}),
                            ('new_chat_member', {'status': 'member'})]:
            event = copy.deepcopy(self.event)
            event['my_chat_member'][path] = value
            self.assertEqual(self.run_event(event).call_count, 0)
            self.assertEqual(auto.get('connected_public_channel', '', self.db), '')
        self.assertIn('my_chat_member', inbox.ALLOWED_UPDATES)

    def test_setup_exact_channel_taps_and_posts_remain_off(self):
        import owner_setup
        auto.put('site_health', {'state': 'live'}, self.db)
        with patch.dict(os.environ, {'TELEGRAM_CHAT_ID': str(OWNER)}):
            ok, reply = inbox.call_plugins('/setup', 'TEST', OWNER, self.db)
        self.assertTrue(ok)
        self.assertLessEqual(len(reply['text'].splitlines()), 5)
        for word in ('New Channel', 'Public Channel', 'Administrators', 'Add Admin', 'Post Messages ON', '@chilligavvabot'):
            self.assertIn(word, reply['text'])
        self.assertEqual(auto.get('public_channel', '', self.db), '')
