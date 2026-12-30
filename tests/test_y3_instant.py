"""Finished answers for the alarm clock: only reading, no money, pages and relatives; a thousand messages; the measured waiting time."""
import datetime as dt
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import guardrails
import phone_card
import phone_times
import telegram_inbox as inbox
import webhook_inbox

ROOT = Path(__file__).resolve().parents[1]
CHAT = str(int('4242' '4242'))


def tables(db):
    import sqlite3
    with sqlite3.connect(db) as conn:
        names = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")]
        return {n: conn.execute(f'SELECT * FROM "{n}"').fetchall() for n in names if n not in ('telegram_state', 'phone_ready') and conn.execute(f'SELECT 1 FROM "{n}"').fetchone()}


class Base(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.db = str(self.folder / 'a.db')
        env = mock.patch.dict(os.environ, TELEGRAM_CHAT_ID=CHAT, CHILLI_PRODUCTS_DIR=folder.name)
        env.start()
        self.addCleanup(env.stop)
        for n in range(6):
            guardrails.request_approval('public_draft', f'Reading Log {n}', '{}', db_path=self.db)


class Card(Base):
    def test_making_the_card_changes_nothing_and_it_fits(self):
        before = tables(self.db)
        card = phone_card.build(self.db, budget=120)   # a busy machine must not make the card shorter here
        self.assertEqual(tables(self.db), before)
        self.assertGreater(len(card['answers']), 35)
        self.assertLess(len(json.dumps(card)), phone_card.LIMIT)
        for command, answer in card['answers'].items():
            for page in answer['p']:
                self.assertTrue(page.split('\n')[-1].startswith('Next:'), command)
                self.assertNotRegex(page, r'[$₹€]\s?\d')
        self.assertEqual(card['words']['drafts'], '/list')
        self.assertFalse({'/pause', '/approve', '/undo', '/unlist'} & set(card['words'].values()))

    def test_private_money_never_enters_the_card(self):
        from owner_private import OwnerPrivateText
        with mock.patch.object(inbox, 'call_plugins', return_value=(True, {'text': OwnerPrivateText('Total 500\nNext: /sales')})):
            self.assertNotIn('/money', phone_card.build(self.db)['answers'])
            self.assertNotIn('/site', phone_card.build(self.db)['answers'])

    def test_publish(self):
        self.assertEqual(phone_card.publish(self.db, call=lambda path, card: {'ok': path == '/phone-card'}), 'ok')
        self.assertEqual(phone_card.publish(self.db, call=lambda path, card: None), 'old')
        with mock.patch('always_on.settings', return_value=('', '')):
            self.assertEqual(phone_card.publish(self.db), '')

    def test_what_the_clock_has_answered_is_not_answered_again_but_an_action_always_runs(self):
        row = lambda text, sent=True: {'update': {'update_id': 5, 'message': {'text': text}}, 'instant_answered': sent}  # noqa: E731
        for text in ('/status', 'drafts', 'Ee roju?', '/list'):
            self.assertEqual(webhook_inbox.was_answered(row(text)), text != 'Ee roju?', text)
        for text in ('/approve 5', 'pause', '209 ok', '/unlist 4'):
            self.assertFalse(webhook_inbox.was_answered(row(text)), text)
        self.assertFalse(webhook_inbox.was_answered(row('/status', False)))
        press = lambda data: {'update': {'update_id': 6, 'callback_query': {'data': data}}, 'instant_answered': True}  # noqa: E731
        self.assertTrue(webhook_inbox.was_answered(press('pc:/list:1')))
        self.assertTrue(webhook_inbox.was_answered(press('go:/week')))
        self.assertFalse(webhook_inbox.was_answered(press('a:5')))
        self.assertIsNone(phone_card.pressed('pc:/pause:1'))


@unittest.skipUnless(shutil.which('node'), 'needs Node')
class Clock(Base):
    def test_a_thousand_messages_with_doubles_disorder_a_run_in_the_middle_and_the_switch(self):
        """On the alarm clock with docs/Y3-HANDOFF-instant-worker.patch applied (in a copy, unless the lead has applied it)."""
        (self.folder / 'deploy').mkdir()
        worker = self.folder / 'deploy' / 'cloudflare_alarm_worker.js'
        shutil.copy(ROOT / 'deploy' / 'cloudflare_alarm_worker.js', worker)
        (self.folder / 'deploy' / 'package.json').write_text('{"type":"module"}')
        if '/phone-card' not in worker.read_text():
            subprocess.run(['git', 'apply', str(ROOT / 'docs' / 'Y3-HANDOFF-instant-worker.patch')], cwd=self.folder, check=True, capture_output=True)
        card = self.folder / 'card.json'
        card.write_text(json.dumps(phone_card.build(self.db)))
        done = subprocess.run(['node', str(ROOT / 'tools' / 'phone_instant_rehearsal.mjs'), str(worker), str(card), '1000'], capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr[-800:])
        found = json.loads(done.stdout)
        self.assertEqual((found['card'], found['answered'], found['twice'], found['lost'], found['got_it_twice']), (200, 1000, [], [], 0))
        self.assertGreater(found['at_once'], 500)


class Times(Base):
    def test_the_middle_of_a_week_and_no_result_from_a_few_messages(self):
        now = dt.datetime(2026, 12, 28, 6, tzinfo=dt.timezone.utc)
        end = int(now.timestamp())
        for n, seconds in enumerate((2, 3, 4, 200), 1):
            self.assertTrue(phone_times.record(n, end - 1000 * n, self.db, end - 1000 * n + seconds))
        self.assertIsNone(phone_times.week(self.db, now))
        self.assertFalse(phone_times.record(4, end - 4000, self.db, end))                  # the first answer counts
        phone_times.record(5, end - 9 * 86400, self.db, end - 9 * 86400 + 1)               # last week does not
        phone_times.record(6, end - 60, self.db, end - 55, True)
        self.assertEqual(phone_times.week(self.db, now), {'count': 5, 'middle': 4, 'slowest': 200, 'instant': 1})
        import owner_watch
        self.assertEqual(owner_watch.waiting_time(self.db, now), ('4 seconds, ekkuva 3 nimishalu', True))
        for bad in ((0, end), (7, None), (7, end + 50), ('x', end)):
            self.assertFalse(phone_times.record(bad[0], bad[1], self.db, end))

    def test_the_inbox_writes_the_time_down(self):
        import time
        with mock.patch.object(inbox, 'send_text', return_value=True), mock.patch.object(inbox, '_call', return_value={'ok': True}):
            for uid in range(1, 6):
                inbox.process_updates('1:x', CHAT, self.db, _worker_update={'update_id': uid, 'message': {'message_id': uid, 'date': int(time.time()) - 90, 'chat': {'id': int(CHAT)}, 'text': '/status'}})
        found = phone_times.week(self.db)
        self.assertEqual(found['count'], 5)
        self.assertAlmostEqual(found['middle'], 91, delta=4)
        rows = [{'update': {'update_id': 9, 'message': {'date': int(time.time()) - 60, 'chat': {'id': int(CHAT)}, 'text': '/status'}}, 'instant_answered': True, 'instant_at': (time.time() - 58) * 1000}]
        inbox.process_updates('1:x', CHAT, self.db, worker_updates=rows)
        self.assertEqual(phone_times.week(self.db)['instant'], 1)


if __name__ == '__main__':
    unittest.main()
