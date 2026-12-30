"""A bad day is never called a good one; the same evening card is not sent twice."""
import datetime as dt
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import guardrails
import gumroad_autolist as auto
import message_diet
import owner_watch
import phone_trouble
import telegram_inbox as inbox
import today_card
import today_quiet

NIGHT = dt.datetime(2026, 12, 28, 14, 30, tzinfo=dt.timezone.utc)          # Monday 20:00 in India


class Base(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db = str(Path(folder.name) / 'a.db')
        env = mock.patch.dict(os.environ, CHILLI_PRODUCTS_DIR=folder.name)
        env.start()
        self.addCleanup(env.stop)


class Trouble(Base):
    def test_all_fine_only_when_it_is(self):
        self.assertIn('Next:', inbox.handle_command('doctor', [], self.db))
        self.assertEqual(phone_trouble.now_open(self.db), [])
        message_diet.dispatch('Save aagindi: x', lambda t: True, self.db, NIGHT, 'urgent')
        auto.put('enabled', True, self.db)
        auto.put('probe', {'ok': False, 'reason': 'API timeout leda network ledu'}, self.db)
        said = inbox.handle_command('doctor', [], self.db)
        self.assertIn('Avunu, ippudu 2 unnayi', said)
        self.assertNotIn('healthy', said)
        message_diet.dispatch('save malli ok', lambda t: True, self.db, NIGHT + dt.timedelta(minutes=30), 'urgent')
        self.assertEqual(len(phone_trouble.now_open(self.db)), 1)
        guardrails.set_paused(True, self.db)
        self.assertIn('Next: /resume', inbox.handle_command('doctor', [], self.db))

    def test_one_broken_check_hides_no_other(self):
        guardrails.set_paused(True, self.db)
        with mock.patch.object(message_diet, 'incident_state', side_effect=OSError('x')):
            self.assertEqual(len(phone_trouble.now_open(self.db)), 1)


class Evening(Base):
    def test_the_same_card_waits_two_evenings_and_sunday_always_comes(self):
        today_card.set_on(True, self.db)
        sent = []
        with mock.patch.object(message_diet, 'card', side_effect=lambda *a, **k: 'Ee roju em ayyindi\nSales 0\nNext: /today'), mock.patch.object(today_card, 'run', return_value=''):
            for day in range(7):
                message_diet.scheduled(lambda text, day=day: sent.append(day) or True, self.db, NIGHT + dt.timedelta(days=day))
        self.assertEqual(sent, [0, 3, 6])                                  # Monday, Thursday (two silent evenings are enough), Sunday
        self.assertEqual(message_diet.missed_evening(self.db, NIGHT + dt.timedelta(days=2)), '')          # a silent evening is not "late"
        with message_diet.connect(self.db) as conn:
            conn.execute("INSERT INTO message_sends(day,hash,kind) VALUES('2026-12-20','a','urgent')")
        self.assertEqual(owner_watch.messages(self.db, NIGHT + dt.timedelta(days=5))[0], 'roju ekkuva ante 1')

    def test_news_is_told_at_once(self):
        today_quiet.told('Ee roju\nSales 0\nNext: /a', self.db, NIGHT)
        later = NIGHT + dt.timedelta(days=1)
        self.assertTrue(today_quiet.nothing_new('Ee roju\nSales 0\nNext: /b', self.db, later))
        self.assertFalse(today_quiet.nothing_new('Ee roju\nSales 1\nNext: /a', self.db, later))


if __name__ == '__main__':
    unittest.main()
