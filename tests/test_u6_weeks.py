"""U6-G: 23 December to 16 January, every day, with a fake shop and a fake clock."""
import datetime as dt
import re
import unittest

import gumroad_autolist as auto
import january_kit_shop as january_kit
import newyear_offer
import receipts
import second_pack
import start_kits
import tg_growth
import tg_second
from tests.u6_store import DAY, Shop

UTC = dt.timezone.utc
START = dt.datetime(2026, 12, 23, 7, tzinfo=UTC)
BAD = re.compile(r'last chance|hurry|only today|ends (?:soon|tonight)|\d\s*%|\bwas\b|\d+ off', re.I)


class Weeks(Shop):
    def setUp(self):
        super().setUp()
        for aid, title in ((1, 'Monthly Budget Sheet'), (2, 'Debt Payoff Tracker'), (3, 'Savings Challenge'), (4, 'Resume Kit')):
            self.add(aid, title)
        for item in self.store.items.values():
            item.update({receipts.TEXT: '', receipts.BUTTON: ''})

    def test_every_day_of_the_new_year_weeks(self):
        self.words(tg_growth, '/newyear yes 15', now=START)
        self.words(tg_second, '/second yes 10', now=START)
        auto.put(receipts.SWITCH, True, self.db)
        public, told, posts = {}, [], 0
        for n in range(25):
            now, day = START + n * DAY, (START + n * DAY).date()
            for part in (receipts, newyear_offer, second_pack):
                part.run(self.db, now, self.store)
            words = newyear_offer.mention(self.db, now)
            self.assertNotRegex(words, BAD)
            public[day] = bool(words)
            for part in (newyear_offer, second_pack):
                line = part.evening_line(self.db, now)
                if line:
                    told.append((day.isoformat(), line))
                    part.mark_reported(self.db, now) if part is newyear_offer else part.mark_reported(self.db)
            notes = [str(i[receipts.TEXT]) for i in self.store.items.values()]
            self.assertFalse(any('NEWYEAR' in note for note in notes))           # the shop code never enters a receipt
            self.assertFalse(any(re.search(r'\d\s*%|last chance', note) for note in notes if 'until' in note.lower() and 'print PDFs at 100%' not in note))
        on = [d for d, shown in public.items() if shown]
        self.assertEqual((on[0], on[-1], len(on)), (dt.date(2026, 12, 26), dt.date(2027, 1, 10), 16))
        self.assertEqual(sum(w[1].endswith('/offer_codes') for w in self.store.writes), 2)   # each code was made once in 25 days
        self.assertEqual([d for d, line in told if 'New Year' in line], ['2026-12-26', '2027-01-12'])
        self.assertNotIn('NEWYEAR', second_pack.receipt_line(self.db, START))

    def test_last_day_is_true_everywhere(self):
        name, start, end = newyear_offer.window(START)
        california, samoa = dt.timezone(dt.timedelta(hours=-8)), dt.timezone(dt.timedelta(hours=-11))
        for zone in (california, samoa):
            self.assertLess(dt.datetime(2027, 1, 10, 23, 59, tzinfo=zone), end)
        self.assertEqual(newyear_offer.window(end)[0], 'NEWYEAR2028')
        self.words(tg_second, '/second yes 10', now=START)
        row = second_pack.state(self.db)
        self.assertEqual(second_pack.last_day(row), '20 February 2027')
        self.assertLess(dt.datetime(2027, 2, 20, 23, 59, tzinfo=samoa), dt.datetime.fromisoformat(row['end']))

    def test_no_yes_means_no_code_and_no_words(self):
        for n in range(25):
            self.assertEqual(newyear_offer.run(self.db, START + n * DAY, self.store), '')
            self.assertEqual(newyear_offer.mention(self.db, START + n * DAY), '')
        self.assertEqual(self.store.writes, [])

    def test_stop_in_the_middle(self):
        self.words(tg_growth, '/newyear yes 15', now=START)
        newyear_offer.run(self.db, START, self.store)
        middle = START + 8 * DAY
        self.assertTrue(newyear_offer.mention(self.db, middle))
        self.words(tg_growth, '/newyear stop', now=middle)
        self.assertEqual(newyear_offer.mention(self.db, middle), '')             # words stop before the code is deleted
        self.assertEqual(newyear_offer.run(self.db, middle, self.store), 'off')
        self.assertEqual(self.store.codes, [])

    def test_kits_are_in_time_and_leave_in_time(self):
        days = [START + n * DAY for n in range(70)]
        self.assertTrue(all(start_kits.year(d) == 2027 for d in days[:50]))
        self.assertIsNone(start_kits.year(days[60]))
        self.assertTrue(all(january_kit.year(d) == 2027 for d in days[:40]))
        self.assertIsNone(january_kit.year(days[45]))


if __name__ == '__main__':
    unittest.main()
