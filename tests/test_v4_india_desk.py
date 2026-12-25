"""V4-H: /india. A set clock, no network, a new database each time."""
import datetime as dt
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import gumroad_autolist as auto
import india_answers
import india_desk as desk
import india_forward
import tg_india

DAY = dt.datetime(2026, 12, 28, 12, tzinfo=dt.timezone.utc)
OWNER = '4242'


class Desk(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db, self.sent = str(Path(temp.name) / 't.db'), []
        for item in (patch.dict(os.environ, {'TELEGRAM_CHAT_ID': OWNER}), patch.object(desk, 'base', lambda db_path=None: 'https://example.test')):
            item.start()
            self.addCleanup(item.stop)

    def online(self, people=('calendar', *india_forward.PEOPLE), now=DAY):
        auto.put(desk.ONLINE, {}, self.db)
        return desk.refresh_online(self.db, now, lambda url: any(f'/{india_forward.row_of(p)[1]}/' in url for p in people))

    def say(self, text, now=DAY, chat=OWNER):
        ctx = dict(db_path=self.db, now=now, chat_id=chat, send_text=lambda t, **k: self.sent.append(t), send_photo=lambda p, **k: self.sent.append(Path(p)))
        return tg_india.handle(text, ctx)

    def test_nothing_is_offered_before_the_pages_are_online(self):
        self.assertIsNone(desk.today(self.db, DAY))
        self.assertIn('online ki raaledu', self.say('/india')['text'])
        self.assertEqual(desk.evening_line(self.db, DAY), '')

    def test_one_thing_a_day_with_picture_text_and_link(self):
        self.online()
        self.assertEqual(self.say('/india'), {'handled': True})
        self.assertTrue(self.sent[0].is_file())
        self.assertIn('https://example.test/india/calendar-2027/', self.sent[1])
        self.assertLessEqual(len(self.sent[2].splitlines()), 5)
        self.assertIn('Motham 1', self.say('/india done')['text'])
        self.assertIn('Rojuki okate', self.say('/india')['text'])
        self.assertIn('emi ledu', self.say('/india done')['text'])
        tomorrow = DAY + dt.timedelta(days=1)
        self.online(now=tomorrow)
        self.assertEqual(desk.today(self.db, tomorrow)['person'], 'shop')

    def test_later_comes_back_and_everything_ends(self):
        self.online()
        self.say('/india later')
        self.assertEqual(desk.today(self.db, DAY)['person'], 'shop')
        seen, now = [], DAY
        for _ in range(len(desk.queue(DAY.date()))):          # one thing a day
            now += dt.timedelta(days=1)
            self.online(now=now)
            item = desk.today(self.db, now)
            if item:
                seen.append((item['person'], item['language']))
                desk.done(self.db, now)
        self.assertEqual(sorted(seen), sorted(desk.queue(now.date())))
        self.assertEqual(desk.why_none(self.db, now + dt.timedelta(days=1)), 'all' if self.online(now=now + dt.timedelta(days=1)) else '')

    def test_the_evening_line_comes_once_a_week(self):
        self.online()
        line = desk.evening_line(self.db, DAY)
        self.assertIn('/india', line)
        self.assertNotIn('\n', line)
        desk.mark_reported(self.db, DAY)
        for days, wanted in ((1, False), (6, False), (7, True)):
            now = DAY + dt.timedelta(days=days)
            self.online(now=now)
            self.assertEqual(bool(desk.evening_line(self.db, now)), wanted, days)

    def test_languages_rules_strangers(self):
        self.online()
        self.say('/india hindi')
        self.assertRegex(self.sent[1], '[\u0900-\u097f]')
        self.assertEqual(len(self.say('/india rules')['text'].splitlines()), 5)
        self.assertEqual(len(self.say('/india price')['text'].splitlines()), 5)
        self.assertIsNone(self.say('/india', chat='1'))
        self.assertIsNone(self.say('india calendar enduku'))

    def test_run_offers_one_idea_for_each_sheet_agent(self):
        import niche_topics
        desk.run(self.db, DAY)
        desk.run(self.db, DAY)
        conn = niche_topics.connect(self.db)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM niche_topics WHERE source='india'").fetchone()[0], 2)
        conn.close()

    def test_ten_answers_in_telugu(self):
        self.assertEqual(len(india_answers.ANSWERS), 10)
        for number, (_name, question, _words, answer) in enumerate(india_answers.ANSWERS, 1):
            self.assertEqual(india_answers.find(question), (question, answer))
            self.assertEqual(india_answers.find(str(number)), (question, answer))
            self.assertRegex(answer, '[\u0c00-\u0c7f]')
            self.assertLess(len(answer), 260)
        self.assertIsNone(india_answers.find('cricket score'))
        self.say('/india answers UPI aa?')
        self.assertIn('UPI', self.sent[0])


if __name__ == '__main__':
    unittest.main()
