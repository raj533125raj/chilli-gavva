"""V5-I-1: Sunday shows what his minutes brought: counted numbers only, and the best three for the coming week."""
import datetime as dt
import unittest
from unittest import mock

import owner_lines_check
import today_card as card
import today_week
from tests.test_v5_today import Chat


class Week(Chat):
    def entry(self, day, words, minutes, how='done'):
        rows = card.state(self.db).get('log') or []
        card.save(self.db, log=rows + [{'day': day, 'key': words, 'words': words, 'minutes': minutes, 'how': how}])

    def ago(self, days):
        return (card._date(self.now) - dt.timedelta(days=days)).isoformat()

    def test_counts_only_the_last_seven_days(self):
        self.shop()
        self.entry(self.ago(8), 'Paatha pani', 9)
        self.entry(self.ago(6), 'Pinterest, bhagam 1/4', 4)
        self.entry(self.ago(1), 'Pinterest, bhagam 2/4', 3)
        self.entry(self.ago(0), 'Books', 5)
        self.assertEqual(today_week.work(self.db, self.now), (12, 3, {'Pinterest': 2, 'Books': 1}))
        text = today_week.text(self.db, self.now, self.home)
        self.assertIn('Mee 12 nimishalu', text)
        self.assertNotIn('Paatha pani', text)
        self.assertLessEqual(len(text.splitlines()), 5)
        self.assertEqual(text.count('Next:'), 1)
        self.assertEqual(owner_lines_check.problems(text), [])

    def test_not_counted_is_said_and_counted_is_shown(self):
        self.shop()
        self.assertIn('visits teliyadu', today_week.text(self.db, self.now, self.home))
        self.assertIn('sales teliyadu', today_week.text(self.db, self.now, self.home))
        with mock.patch('money_card.visitors', return_value=(83, None)), mock.patch('money_card.sales', return_value={'count': 0, 'best': None}):
            text = today_week.text(self.db, self.now, self.home)
        self.assertIn('83 visits, 0 sales', text)

    def test_the_three_best_for_next_week_are_real_open_tasks(self):
        self.shop()
        best = today_week.best(self.db, self.now, self.home)
        self.assertEqual(len(best), 3)
        self.assertLessEqual(set(best), {r['words'] for r in card.open_tasks(self.db, self.now, self.home, resting=True)})

    def test_an_empty_week_blames_nobody(self):
        text = today_week.text(self.db, self.now, self.home)
        self.assertIn('Parledu', text)
        self.assertEqual(today_week.line(self.db, self.now), '')

    def test_through_the_chat(self):
        self.shop()
        self.entry(self.ago(0), 'Books', 5)
        self.assertIn('Mee 5 nimishalu', self.say('/today week'))


if __name__ == '__main__':
    unittest.main()
