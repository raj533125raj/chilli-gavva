"""He is away: silence except for what cannot wait, ideas are put away, one card on his return, thirty days without him."""
import datetime as dt
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import away_mode
import guardrails
import message_diet
import notify
import owner_watch
import phone_later
import phone_month
import telegram_inbox as inbox
import tg_away

CHAT = str(int('4242' '4242'))
DAY = dt.datetime(2027, 1, 4, 5, 0, tzinfo=dt.timezone.utc)          # 10:30 in India


def after(days, hour=5):
    return (DAY + dt.timedelta(days=days)).replace(hour=hour)


class Away(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db, self.sent = str(Path(folder.name) / 'a.db'), []
        for patched in (mock.patch.dict(os.environ, TELEGRAM_CHAT_ID=CHAT, CHILLI_PRODUCTS_DIR=folder.name),
                        mock.patch.object(notify, '_telegram_configured', return_value=(True, 'x', CHAT)),
                        mock.patch.object(notify, '_post', lambda _t, _c, text, *a, **k: self.sent.append(str(text)) or True),
                        mock.patch.object(inbox, 'send_text', lambda _t, _c, text, *a, **k: self.sent.append(str(text)) or True),
                        mock.patch.object(inbox, '_call', lambda *a, **k: {'ok': True})):
            patched.start()
            self.addCleanup(patched.stop)

    def command(self, text, now=DAY):
        found = tg_away.handle(text, {'db_path': self.db, 'now': now, 'chat_id': CHAT})
        return found and found['text']

    def test_only_what_cannot_wait_is_told_and_nothing_is_lost(self):
        self.assertIn('2027-01-17 varaku', self.command('/away 14'))
        for text in ('Sale vachindi 🎉 Budget Pack\nNext: /sales', message_diet.INCIDENT_TEXT, 'Buyer reply kosam wait chestunnaru\nNext: /orders'):
            self.assertFalse(away_mode.holds(text, None, self.db, after(3)), text)
        for text in ('Autolist: pack 5 listed\nNext: /listed', 'Product Council fail ayyindi\nNext: /health', 'Kotha video ready\nNext: /shorts'):
            self.assertTrue(away_mode.holds(text, None, self.db, after(3)), text)
        notify.send('Kotha video ready\nNext: /shorts', self.db, after(3))
        notify.send('Sale vachindi 🎉 Budget Pack\nNext: /sales', self.db, after(3))
        self.assertEqual([t.split('\n')[0] for t in self.sent], ['Sale vachindi 🎉 Budget Pack'])
        with message_diet.connect(self.db) as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM message_events WHERE text LIKE 'Kotha video%'").fetchone()[0], 1)

    def test_no_cards_while_away_and_one_card_on_the_first_morning_after(self):
        away_mode.start(3, self.db, DAY)
        send = lambda text: notify.send(text, self.db, now)  # noqa: E731
        for day in (0, 1, 2):
            for hour in (5, 15):
                now = after(day, hour)
                self.assertFalse(message_diet.scheduled(send, self.db, now))
        self.assertEqual(self.sent, [])
        now = after(3)
        self.assertTrue(message_diet.scheduled(send, self.db, now))
        self.assertIn('Welcome 🙏 3 rojulu', self.sent[0])
        self.assertLessEqual(len(self.sent[0].split('\n')), 5)
        self.assertEqual((len(self.sent), away_mode.state(self.db)), (1, {}))

    def test_five_silent_days_begin_it_and_his_first_word_ends_it(self):
        away_mode.watch(self.db, DAY)                                                     # the first run only starts the clock
        self.assertEqual(away_mode.watch(self.db, after(4)), '')
        with mock.patch.object(owner_watch, 'MEASURES', {}):
            owner_watch.run(self.db, after(5, 20))                                        # 01:30 at night: not now
            self.assertEqual(self.sent, [])
            owner_watch.run(self.db, after(6))
            owner_watch.run(self.db, after(6, 9))
        self.assertEqual([t.split('\n')[0] for t in self.sent], ['5 rojulu ga meeru kanipinchaledu; parledu, anni nene chusukuntanu.'])
        self.assertTrue(away_mode.is_away(self.db, after(20)))
        self.sent.clear()
        with mock.patch.object(away_mode, '_day', return_value=after(20).date()):
            inbox.process_updates('1:x', CHAT, self.db, _worker_update={'update_id': 1, 'message': {'message_id': 1, 'chat': {'id': int(CHAT)}, 'text': 'drafts'}})
        self.assertEqual(len(self.sent), 2)                                               # his answer first, then the card
        self.assertIn('drafts', self.sent[0].lower())
        self.assertIn('Welcome 🙏', self.sent[1])
        self.assertFalse(away_mode.is_away(self.db, after(20)))

    def test_a_question_from_the_road_does_not_end_an_announced_away(self):
        away_mode.start(14, self.db, DAY)
        self.assertEqual(away_mode.seen(self.db, after(3)), '')
        self.assertTrue(away_mode.is_away(self.db, after(3)))
        self.assertIn('/away off', self.command('/away', after(3)))
        self.assertIn('Welcome', self.command('vachesanu', after(4)))
        self.assertFalse(away_mode.state(self.db))
        self.assertIsNone(self.command('vachesanu', after(4)))                            # nothing to end: not for this part

    def test_the_words(self):
        for text in ('10 rojulu undanu', 'nenu 5 rojulu lenu', '/away 7'):
            self.assertIn('nene chusukuntanu', self.command(text), text)
            away_mode.stop(self.db)
        self.assertIn('Enni rojulo', self.command('/away'))
        self.assertIn('90 rojula varaku', self.command('/away 400'))
        self.assertIsNone(self.command('14 rojulu refund'))

    def test_ideas_are_put_away_but_what_only_he_may_answer_stays(self):
        ids = {kind: guardrails.request_approval(kind, kind, 'x', db_path=self.db) for kind in (*away_mode.IDEAS, *away_mode.ONLY_HE, 'public_draft')}
        with guardrails.connect(self.db) as conn:
            conn.execute('UPDATE approvals SET ts=?', (DAY.replace(tzinfo=None).isoformat(),))
        self.assertEqual(away_mode.settle(self.db, after(10)), [])                        # he is here: his ideas wait for him
        away_mode.start(30, self.db, DAY)
        self.assertEqual(away_mode.settle(self.db, after(2)), [])
        self.assertEqual(sorted(away_mode.settle(self.db, after(3))), sorted(ids[k] for k in away_mode.IDEAS))
        for kind in (*away_mode.ONLY_HE, 'public_draft'):
            self.assertEqual(guardrails.get_approval(ids[kind], self.db)['status'], 'pending', kind)


class Month(unittest.TestCase):
    def test_twelve_days_without_him(self):
        with tempfile.TemporaryDirectory() as folder:
            found = phone_month.play(12, folder)
        self.assertEqual(found['problems'], [])
        self.assertLessEqual(found['most_in_a_day'], 6)
        self.assertLessEqual(found['longest_wait_hours'], phone_month.WAIT_HOURS)
        self.assertIn('Welcome', found['return_card'])

    def test_a_rehearsal_never_starts_a_rehearsal(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(phone_month, 'measure', side_effect=AssertionError('rehearsal inside a rehearsal')):
            db = str(Path(folder) / 'a.db')
            owner_watch.month(db, DAY)
            self.assertNotIn('month', phone_later.waiting(db))
            phone_later.ask(['month'], db)
            self.assertEqual(phone_later.run(db, DAY, folder), 'month')
            with mock.patch.dict(os.environ, CHILLI_TEST='0'):
                owner_watch.month(db, DAY)
                self.assertIn('month', phone_later.waiting(db))
                owner_watch.record('O4', 'pass', True, db, DAY)
                phone_later._save([], db)
                owner_watch.month(db, after(5))
                self.assertEqual(phone_later.waiting(db), [])

    def test_the_result_fills_the_gate(self):
        with tempfile.TemporaryDirectory() as folder:
            db = str(Path(folder) / 'a.db')
            for problems, ok in (([], True), (['something waited 300 hours for him'], False)):
                done = mock.Mock(stdout='noise\n' + json.dumps({'problems': problems}))
                phone_month.measure(db, DAY, runner=lambda *a, done=done, **k: done)
                self.assertEqual(owner_watch.gates(db, DAY)[0]['ok'], ok)


if __name__ == '__main__':
    unittest.main()
