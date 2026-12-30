"""T5-A: the channel connects by asking Telegram; no network, one fake Telegram."""
import datetime as dt
import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import channel_check as check
import guardrails
import gumroad_autolist as auto
import public_channel
import telegram_inbox as inbox

ROOT = Path(__file__).resolve().parents[1]
OWNER = str(int('1234' '5678'))
NAME = '@buyer_packs'
NOW = dt.datetime(2026, 12, 23, 9, tzinfo=dt.timezone.utc)
FORWARD = {'chat': {'id': int(OWNER)}, 'text': 'Hello', 'forward_origin': {
    'type': 'channel', 'chat': {'type': 'channel', 'username': 'Buyer_Packs', 'id': -5}, 'message_id': 1}}


class Telegram:
    def __init__(self, member=None, chat=None, errors=None):
        self.member = member if member is not None else {
            'status': 'administrator', 'can_post_messages': True, 'can_edit_messages': True}
        self.chat = chat or {'type': 'channel', 'id': -5, 'username': 'buyer_packs'}
        self.errors, self.calls = errors or {}, []

    def __call__(self, method, params):
        self.calls.append(method)
        if method in self.errors:
            return False, None, self.errors[method], ''
        return True, {'getChat': self.chat, 'getChatMember': self.member, 'getMe': {'id': 7},
                      'getChatMemberCount': 2}[method], 200, ''


class Base(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db = str(Path(temp.name) / 'robot.db')
        guardrails.connect(self.db).close()
        env = patch.dict(os.environ, {'TELEGRAM_CHAT_ID': OWNER, 'TELEGRAM_BOT_TOKEN': ''})
        env.start()
        self.addCleanup(env.stop)

    def card(self, text):
        self.assertLessEqual(len(text.splitlines()), 5, text)
        self.assertEqual(text.count('Next:'), 1, text)
        self.assertTrue(text.splitlines()[-1].startswith('Next:'), text)
        return text


class Connect(Base):
    def test_names_and_links(self):
        for text in ('@Buyer_Packs', 't.me/buyer_packs', 'https://t.me/buyer_packs', 'https://t.me/s/buyer_packs/12',
                     ' https://telegram.me/buyer_packs/ '):
            self.assertEqual(check.parse_name(text), NAME, text)
        for text in ('', 'hello @buyer_packs', 'https://t.me/+AbCdEf123', '@abc', '@chilligavvabot',
                     'https://example.com/buyer_packs', 'https://t.me.evil.example/buyer_packs', '@a b'):
            self.assertEqual(check.parse_name(text), '', text)

    def test_ready_connects_and_posts_stay_off_until_on(self):
        text = self.card(check.connect(NAME, 'T', self.db, Telegram(), now=NOW))
        self.assertIn('connected ✅', text)
        self.assertIn('2 members', text)
        self.assertTrue(text.endswith('/channel on'))
        self.assertEqual(check.connected(self.db), NAME)
        self.assertEqual(public_channel.username(self.db), '')

    def test_every_missing_right_is_named_with_its_taps(self):
        cases = [(Telegram({'status': 'administrator', 'can_post_messages': False}), "'Post Messages' ON"),
                 (Telegram({'status': 'left'}), 'Add Admin'),
                 (Telegram(errors={'getChatMember': 400}), 'Add Admin'),
                 (Telegram(errors={'getChat': 400}), 'dorakaledu'),
                 (Telegram(chat={'type': 'supergroup', 'id': -5}), 'channel kaadu')]
        for telegram, words in cases:
            text = self.card(check.connect(NAME, 'T', self.db, telegram, True, NOW))
            self.assertIn(words, text)
            self.assertNotIn('connected ✅', text)
            self.assertEqual((check.connected(self.db), public_channel.username(self.db)), ('', ''))

    def test_lost_right_stops_posts_but_network_trouble_changes_nothing(self):
        check.connect(NAME, 'T', self.db, Telegram(), True, NOW)
        self.assertEqual(public_channel.username(self.db), NAME)
        for errors in ({'getChat': 0}, {'getChatMember': 502}, {'getChat': 429}):
            self.card(check.connect(NAME, 'T', self.db, Telegram(errors=errors), True, NOW))
            self.assertEqual(public_channel.username(self.db), NAME)
        check.connect(NAME, 'T', self.db, Telegram({'status': 'left'}), True, NOW)
        self.assertEqual(public_channel.username(self.db), '')

    def test_forward_connects_and_foreign_channel_is_left_alone_later(self):
        self.assertIn('connected ✅', check.forwarded(FORWARD, 'T', self.db, Telegram(), NOW))
        other = {'forward_origin': {'type': 'channel', 'chat': {'type': 'channel', 'username': 'someone_else'}}}
        telegram = Telegram()
        self.assertEqual(check.forwarded(other, 'T', self.db, telegram, NOW), '')
        self.assertEqual(telegram.calls, [])
        self.assertEqual(check.forwarded({'text': 'hi', 'forward_origin': {'type': 'user'}}, 'T', self.db, telegram), '')

    def test_private_channel_forward_says_make_it_public(self):
        message = {'forward_from_chat': {'type': 'channel', 'id': -5}}
        self.assertIn('Public Channel', self.card(check.forwarded(message, 'T', self.db, Telegram(), NOW)))

    def test_owner_words_through_the_real_plugins(self):
        found = check.look(NAME, '7:x', Telegram())
        with patch('channel_check.look', return_value=found):
            for text, on in (('@Buyer_Packs', ''), ('/channel check', ''), ('/channel https://t.me/buyer_packs', NAME)):
                ok, reply = inbox.call_plugins(text, 'fixture', OWNER, db_path=self.db)
                self.assertTrue(ok)
                self.assertIn('connected ✅', self.card(reply['text']))
                self.assertEqual(public_channel.username(self.db), on, text)
            photo = {k: v for k, v in FORWARD.items() if k != 'text'} | {'photo': [{}]}
            ok, reply = inbox.call_plugins('', 'fixture', OWNER, db_path=self.db, message=photo)
            self.assertIn('connected ✅', reply['text'])
            ok, _reply = inbox.call_plugins('@buyer_packs', 'fixture', '99', db_path=self.db,
                                            plugins=[__import__('tg_channel')])
            self.assertFalse(ok)


class Daily(Base):
    def test_silent_until_something_changes(self):
        told = []

        def day(n, telegram):
            return check.daily(self.db, NOW + dt.timedelta(days=n), 'T', telegram, told.append)
        self.assertIn('Add Admin', day(0, Telegram({'status': 'left'})))
        self.assertEqual(day(0, Telegram()), '')                                # once a day
        self.assertEqual(day(1, Telegram({'status': 'left'})), '')              # same as yesterday: silent
        self.assertEqual(day(2, Telegram(errors={'getChat': 0})), '')           # network: decides nothing
        self.assertIn('connected ✅', day(2, Telegram()))
        self.assertEqual(day(3, Telegram()), '')
        self.assertEqual(public_channel.username(self.db), '')
        auto.put('public_channel', check.KNOWN, self.db)
        self.assertIn('aapanu', day(4, Telegram({'status': 'left'})))
        self.assertEqual(public_channel.username(self.db), '')
        self.assertEqual(len(told), 3)
        for text in told:
            self.card(text)

    def test_offline_run_never_asks(self):
        with patch.dict(os.environ, {'TELEGRAM_BOT_TOKEN': '7:x'}), patch.object(guardrails, '_TEST_DATABASE', self.db), \
                patch('channel_check.ask') as ask:
            self.assertEqual(check.daily(self.db, NOW), '')
        ask.assert_not_called()


class Lists(unittest.TestCase):
    def test_worker_and_robot_ask_for_the_same_kinds(self):
        source = (ROOT / 'deploy/cloudflare_alarm_worker.js').read_text()
        row = re.search(r'export const ALLOWED_UPDATES = \[([^\]]+)\]', source)[1]
        self.assertEqual(re.findall(r'"([a-z_]+)"', row), inbox.ALLOWED_UPDATES)
        self.assertIn('my_chat_member', inbox.ALLOWED_UPDATES)


class Handoff(Base):
    @unittest.skipUnless('channel_check.forwarded(' in (ROOT / 'telegram_inbox.py').read_text(),
                         'docs/old/T5-HANDOFF-telegram-inbox.patch is not applied yet')
    def test_forwarded_text_and_bare_link_through_the_real_inbox(self):
        found = check.look(NAME, '7:x', Telegram())
        for number, message in enumerate((FORWARD, {'chat': {'id': int(OWNER)}, 'text': 'https://t.me/buyer_packs'}), 1):
            with patch('telegram_inbox.fetch_updates', return_value=[{'update_id': number, 'message': message}]), \
                    patch('telegram_inbox.acknowledge_update'), patch('channel_check.look', return_value=found), \
                    patch('telegram_inbox.send_text', return_value=True) as send:
                inbox.process_updates('TEST', OWNER, self.db)
            self.assertEqual(send.call_count, 1)
            self.assertIn('connected ✅', send.call_args.args[2])

    def test_a_broken_helper_never_stops_the_other_messages(self):
        """Lead push139: this look ran for every message without a guard; one missing file would have stopped the whole inbox."""
        updates = [{'update_id': 1, 'message': FORWARD}, {'update_id': 2, 'message': {'chat': {'id': int(OWNER)}, 'text': '2+2'}}]
        with patch('telegram_inbox.fetch_updates', return_value=updates), patch('telegram_inbox.acknowledge_update'), \
                patch('channel_check.forwarded', side_effect=RuntimeError('broken')), \
                patch('telegram_inbox.send_text', return_value=True) as send, patch('builtins.print') as said:
            inbox.process_updates('TEST', OWNER, self.db)
        self.assertIn('answered 2 messages', str(send.call_args_list))      # both got through, in one friendly answer
        self.assertTrue(any('RuntimeError' in str(call.args) for call in said.call_args_list))


if __name__ == '__main__':
    unittest.main()
