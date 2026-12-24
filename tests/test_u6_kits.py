"""U6-C: Start kits - different jobs, honest words, never the same set twice, only in the season."""
import datetime as dt
import unittest

import gumroad_bundles as bundles
import listing_builder
import sell_ready
import start_kits
import title_safety
from tests.u6_store import NOW

NAMES = {1: 'Monthly Budget and Bills Spreadsheet', 2: 'Debt Payoff Tracker', 3: 'Sinking Funds Savings Tracker', 4: 'Resume Template Kit',
         5: 'Job Application Tracker', 6: 'Study Planner', 7: 'Student Expense Tracker', 8: 'Resume Template Pack', 9: '2026 Budget Sheet'}


def item(aid, name=None, price=500):
    return listing_builder.Listing(aid, None, name or NAMES[aid], '', price, 'usd', (), None, None, 'sheets', '')


class Kits(unittest.TestCase):
    def kits(self, ids=tuple(NAMES), now=NOW, taken=(), deep=lambda p: True):
        return start_kits.groups([item(n) for n in ids], now, taken, deep)

    def test_one_pack_per_job(self):
        found = self.kits()
        self.assertEqual({s: [m.aid for m in ms] for s, (_l, ms) in found.items()},
                         {'start-money-2027': [1, 2, 3], 'start-job-2027': [4, 5], 'start-study-2027': [6, 7]})
        self.assertEqual(found['start-job-2027'][0], 'Start 2027 Job Kit')

    def test_no_kit_when_thin_double_out_of_season_or_another_year(self):
        self.assertEqual(self.kits(deep=lambda p: False), {})
        self.assertEqual(self.kits((4, 8)), {})                               # two resumes are not a job kit
        self.assertNotIn('start-job-2027', self.kits(taken=[[5, 4]]))         # this set is a bundle already
        self.assertEqual(self.kits(now=dt.datetime(2027, 5, 1, 7, tzinfo=dt.timezone.utc)), {})
        self.assertEqual(self.kits((9, 2, 3)), {})
        self.assertIn('start-money-2027', self.kits(now=dt.datetime(2027, 1, 20, 7, tzinfo=dt.timezone.utc)))

    def test_words_are_true_for_the_members(self):
        for slug, (label, members) in self.kits().items():
            title = bundles.title_for(label, members)
            text = bundles.description_text(label, members, {m.aid: f'https://x/{m.aid}' for m in members}, why=start_kits.why(slug, members))
            self.assertTrue(title.startswith(label + ': '), title)
            self.assertLessEqual(len(title), 70)
            self.assertEqual(title_safety.title_issues(title), [])
            self.assertFalse(sell_ready.check_money_text(title + text))
            self.assertEqual(text.count('Why together: first '), 1)
            for m in members:
                self.assertIn(f'https://x/{m.aid}', text)
            self.assertNotIn('debts', start_kits.why('start-money-2027', [item(1), item(3)]))
        self.assertEqual(start_kits.why('budget', [item(1)]), '')

    def test_every_saved_bundle_can_be_made_again(self):
        self.assertEqual(bundles.label_of('budget'), 'Budget')
        self.assertEqual(bundles.label_of('pair-student'), 'Student Money and Planning')
        self.assertEqual(bundles.label_of('start-money-2027'), 'Start 2027 Money Kit')
        with self.assertRaises(ValueError):
            bundles.label_of('nothing')


if __name__ == '__main__':
    unittest.main()
