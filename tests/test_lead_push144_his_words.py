"""Lead: his own answers of 1 January 2027 under the card of the day, and a file that is the same on every day."""
import datetime as dt
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import today_card as card
import today_said
import today_tasks

NOW = dt.datetime(2027, 1, 1, 3, 30, tzinfo=dt.timezone.utc)


def rows():
    step = today_tasks.step
    return [today_tasks.task('newyear', 'New Year code ki avunu cheppadam', 4.4, [step('x', choices=(('10 percent', '/newyear yes 10'),))]),
            today_tasks.task('setup:hidden', 'Products store lo kanipinchela cheyadam', 4.3, [step('x', link='https://gumroad.com')]),
            today_tasks.task('free', 'Modati honest ratings kosam free copies', 4, [step('x')])]


class HisWords(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.db = str(Path(self.temp.name) / 'a.db')
        for name in ('collect',):
            patch = mock.patch.object(today_tasks, name, lambda *_a, **_k: rows())
            patch.start()
            self.addCleanup(patch.stop)
        card.save(self.db, listed={'day': '2027-01-01', 'keys': [r['key'] for r in rows()]})

    def say(self, text):
        return today_said.answer(text, self.db, NOW)

    def test_the_message_of_1_january(self):
        said = self.say('1 and 3 vadhu total ga vadeliye\n2 nvvi chesiye')
        self.assertEqual(card.never(self.db), {'newyear', 'free'})
        self.assertIn('1. New Year code', said)
        self.assertIn('mee login kavali', said)
        import newyear_offer
        self.assertEqual(newyear_offer.state(self.db).get('state'), 'no')

    def test_a_task_by_its_name(self):
        card.save(self.db, current={'key': 'newyear', 'step': 0, 'day': '2027-01-01'})
        self.assertIn('inka adaganu', self.say('Present codes eme vadhu'))
        self.assertEqual(card.never(self.db), {'newyear'})
        self.assertEqual(card.state(self.db).get('current'), {})

    def test_the_open_step_without_a_name(self):
        card.save(self.db, current={'key': 'free', 'step': 0, 'day': '2027-01-01'})
        self.assertIn('inka adaganu', self.say('idi vaddu'))
        self.assertEqual(card.never(self.db), {'free'})

    def test_other_ways_of_writing(self):
        for text, want in (('1 vaddu', [(1, 'never')]), ('1,2 vaddhu 3 tarvata', [(1, 'never'), (2, 'never'), (3, 'later')]), ('2 ayyindi', [(2, 'done')]),
                           ('1 & 3 vodhu', [(1, 'never'), (3, 'never')]), ('2 nuvve chey', [(2, 'robot')]), ('2 robot chesukovali', [(2, 'robot')])):
            self.assertEqual(today_said.numbered(text, 3), want, text)

    def test_what_is_not_about_the_card_goes_on(self):
        for text in ('draft 1 vaddu', '12 vaddu', '/reject 1', 'pack 2 vaddu', '3', 'sales enni?', '10 percent vaddu', 'refund vaddu', 'pinterest gurinchi cheppu', 'hi', '1 enti', '2 rojulu aagu'):
            self.assertIsNone(self.say(text), text)
        self.assertEqual(card.never(self.db), set())

    def test_yesterdays_card_is_not_meant(self):
        card.save(self.db, listed={'day': '2026-12-31', 'keys': ['newyear']}, plan={})
        self.assertIsNone(self.say('1 vaddu'))

    def test_the_inbox_hears_it_before_every_other_reader(self):
        import phone_ask
        with mock.patch.object(card, '_date', lambda _now: dt.date(2027, 1, 1)):
            self.assertEqual(phone_ask.owed('1 vaddu', self.db)[0], 'no')
            self.assertIsNone(phone_ask.owed('sales enni?', self.db))
        text = (Path(today_said.__file__).parent / 'telegram_inbox.py').read_text(encoding='utf-8')
        self.assertLess(text.index('phone_ask.owed(message_text'), text.index('_sense(message_text, db_path)'))

    def test_a_no_without_a_thing_asks_back(self):
        import owner_talk
        self.assertIn('Deniki vaddu?', owner_talk.action_hint('asalu vaddu')['text'])


class SameFileEveryDay(unittest.TestCase):
    def test_stored_results_do_not_follow_the_day_of_the_builder(self):
        import india_free
        import india_kit
        import sheet_check
        kept = []
        for day in (dt.date(2026, 12, 20), dt.date(2027, 1, 1), dt.date(2027, 7, 1)):
            real = sheet_check.dt.date

            class Clock(real):
                @classmethod
                def today(cls, day=day):
                    return real(day.year, day.month, day.day)
            with tempfile.TemporaryDirectory() as temp, mock.patch.object(sheet_check.dt, 'date', Clock):
                india_kit.build(india_free.book('kirana'), temp, 'a', guide=False, csv_copies=False)
                kept.append((Path(temp) / 'a.xlsx').read_bytes())
        self.assertEqual(kept[0], kept[1])
        self.assertEqual(kept[0], kept[2])


if __name__ == '__main__':
    unittest.main()
