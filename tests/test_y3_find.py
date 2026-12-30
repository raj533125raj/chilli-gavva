"""/find over commands, products and open steps; families of commands and their buttons."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import gumroad_autolist as auto
import phone_family
import telegram_inbox as inbox
import tg_find
import tg_menu
import today_menu

CHAT = str(int('4242' '4242'))


class Phone(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db, self.sent = str(Path(folder.name) / 'a.db'), []
        for patched in (mock.patch.dict(os.environ, TELEGRAM_CHAT_ID=CHAT, CHILLI_PRODUCTS_DIR=folder.name),
                        mock.patch.object(inbox, 'send_text', lambda token, chat, text, buttons=None, keyboard=None: self.sent.append((str(text), buttons)) or True),
                        mock.patch.object(inbox, '_call', lambda *a, **k: {'ok': True})):
            patched.start()
            self.addCleanup(patched.stop)
        with auto.connect(self.db) as conn:
            for aid, name in ((5, 'Couples Shared Budget'), (57, 'Garden Planner')):
                conn.execute("INSERT INTO gumroad_attempts VALUES(?,1,'2026-12-20','listed',?,?,'sheets',?)", (aid, f'p{aid}', f'https://gumroad.com/l/p{aid}', name))

    def update(self, **what):
        self.sent.clear()
        inbox.process_updates('1:x', CHAT, self.db, _worker_update=dict(update_id=9, **what))
        return self.sent

    def say(self, text):
        return self.update(message={'message_id': 1, 'chat': {'id': int(CHAT)}, 'text': text})

    def press(self, data, chat=CHAT):
        return self.update(callback_query={'id': 'q', 'data': data, 'from': {'id': int(chat)}, 'message': {'message_id': 1, 'chat': {'id': int(chat)}}})


class Find(Phone):
    def test_commands_products_and_his_steps(self):
        self.assertIn('/pinterest', self.say('/find pinterest')[0][0])
        for words in ('/find couples budget', '/find couples budget pack', 'budget couples ekkada undi?', '/find 5'):
            self.assertIn('#5 Couples Shared Budget shop lo undi', self.say(words)[0][0], words)
        with mock.patch('today_card.open_tasks', return_value=[{'words': 'Amazon account teravadam', 'key': 'account:kdp'}]):
            self.assertIn('Mee panulu: Amazon account teravadam', self.say('/find amazon')[0][0])
        nothing = self.say('/find xyzzy')[0][0]
        self.assertIn('dorakaledu', nothing)
        self.assertIn('Next: /help', nothing)
        self.assertIn('Ila rayandi', self.say('find')[0][0])

    def test_one_broken_part_hides_no_other(self):
        with mock.patch.object(tg_find, 'products', side_effect=OSError('x')), mock.patch.object(tg_find, 'steps', side_effect=ValueError('x')):
            self.assertIn('/pinterest', self.say('/find pinterest')[0][0])


class Families(Phone):
    def test_every_name_in_the_table_is_a_real_command_and_no_button_changes_anything(self):
        real = {str(e['cmd']) for e in tg_menu.collect_all_commands()}
        named = set(phone_family.HEADS) | phone_family.ALLOWED | {c for row in phone_family.ALSO.values() for c in row}
        self.assertEqual(named - real, set())
        self.assertEqual(phone_family.ALLOWED & {'/pause', '/resume', '/unlist', '/relist', '/undo', '/forget', '/approve', '/reject', '/restore', '/selltest'}, set())
        self.assertEqual((Path(phone_family.__file__).parent / 'docs' / 'Y3-FAMILIES.md').read_text(), phone_family.table())

    def test_a_head_shows_its_relatives_and_a_press_answers(self):
        _text, buttons = self.say('/status')[0]
        data = [d for row in buttons for _label, d in row if d.startswith('go:')]
        self.assertEqual(data, ['go:/week', 'go:/health', 'go:/system'])
        for one in data:
            self.assertTrue(self.press(one)[0][0].split('\n')[-1].startswith('Next:'), one)

    def test_other_data_and_other_people_do_nothing(self):
        self.assertEqual([phone_family.pressed(d) for d in ('go:/pause', 'go:/week; /pause', 'go:', 'x', None)], [''] * 5)
        self.assertEqual(self.press('go:/week', chat='999'), [])

    def test_help_is_a_dozen(self):
        self.assertEqual(len(today_menu.FIRST), 12)
        self.assertEqual(self.say('/help')[0][0].count(' — '), 12)


if __name__ == '__main__':
    unittest.main()
