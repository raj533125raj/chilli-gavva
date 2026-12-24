"""U6-D: the next-pack line and the second-pack code."""
import re
import unittest
from unittest.mock import patch

import gumroad_autolist as auto
import next_step
import receipts
import sale_sources
import second_pack
import tg_second
from tests.u6_store import DAY, NOW, Shop


class NextStep(Shop):
    def setUp(self):
        super().setUp()
        for aid, title in ((1, 'Monthly Budget Spreadsheet'), (2, 'Debt Payoff Tracker'), (3, 'Sinking Funds Tracker'), (4, 'ATS Resume Kit'),
                           (5, 'Family Budget Planner'), (6, 'Dog Record Book')):
            self.add(aid, title)

    def test_off_then_a_different_job_then_kept(self):
        self.assertEqual(next_step.words(1, 'Monthly Budget Spreadsheet', self.db, NOW), ('', ''))
        self.words(tg_second, '/second on')
        sentence, url = next_step.words(1, 'Monthly Budget Spreadsheet', self.db, NOW)
        self.assertEqual(sentence, 'When this works for you, the next one is: Sinking Funds Tracker.')
        self.assertEqual(url, 'https://shop.gumroad.com/l/pack-3?utm_source=pack')
        self.assertEqual(sale_sources.source_of({'referrer': url}), 'pack')
        self.add(0, 'Savings Challenge')                                       # a new, lower number does not change old files
        self.assertIn('Sinking', next_step.words(1, 'Monthly Budget Spreadsheet', self.db, NOW)[0])
        with auto.connect(self.db) as conn:
            conn.execute("UPDATE gumroad_attempts SET state='disabled' WHERE aid IN (0,3)")
        self.assertIn('Debt', next_step.words(1, 'Monthly Budget Spreadsheet', self.db, NOW)[0])

    def test_nothing_fits_hidden_or_broken_says_nothing(self):
        self.words(tg_second, '/second on')
        self.assertEqual(next_step.words(9, 'Something Else', self.db, NOW), ('', ''))
        import public_store
        auto.put(public_store.STATE_KEY, {'hidden': [{'id': 'p1'}, {'id': 'p5'}]}, self.db)
        self.assertNotIn(next_step.pick(2, 'Debt Payoff Tracker', self.db, NOW)[0], (1, 5))
        with patch.object(next_step, 'pick', side_effect=RuntimeError):
            self.assertEqual(next_step.words(1, 'Monthly Budget', self.db, NOW), ('', ''))
        self.assertEqual(next_step.for_spec({'title': 'Monthly Budget'}, self.db), ('', ''))

    def test_start_here_gets_one_line(self):
        self.words(tg_second, '/second on')
        more = next_step.start_lines('2-debt', 'Debt Payoff Tracker', self.db)
        page = receipts.start_here('Debt Payoff Tracker', ['a.xlsx'], more)
        self.assertEqual(page.count('the next one is: Monthly Budget Spreadsheet.'), 1)
        self.assertLess(page.index('RATING'), page.index('NEXT'))
        self.assertEqual(receipts.start_here('X', ['a.xlsx']), receipts.start_here('X', ['a.xlsx'], next_step.start_lines('no number', 'X', self.db)))


class SecondPack(Shop):
    def setUp(self):
        super().setUp()
        for aid in range(1, 6):
            self.add(aid, f'Monthly Budget {aid}')
        for item in self.store.items.values():
            item.update({receipts.TEXT: '', receipts.BUTTON: ''})

    def test_nothing_without_yes_then_limits_live_in_the_store(self):
        self.assertEqual(second_pack.run(self.db, NOW, self.store), '')
        self.words(tg_second, '/second yes 15')
        self.assertEqual(second_pack.receipt_line(self.db, NOW), '')
        self.assertEqual(second_pack.run(self.db, NOW, self.store), 'ready')
        self.assertEqual(len(self.store.writes), 1)
        sent = self.store.writes[0][2]
        self.assertEqual((sent['max_purchase_count'], sent['amount_off'], sent['valid_at'][:10], sent['expires_at'][:10]), (30, 15, '2026-12-24', '2027-02-22'))
        self.assertRegex(sent['name'], r'^THANKS[A-Z2-9]{6}$')
        self.assertIn('until 21 February 2027', second_pack.receipt_line(self.db, NOW))
        self.assertEqual(second_pack.receipt_line(self.db, NOW + 61 * DAY), '')
        self.assertEqual(second_pack.run(self.db, NOW, self.store), '')
        self.assertFalse(second_pack.say_yes(20, self.db, NOW))                # one code at a time
        self.assertTrue(second_pack.evening_line(self.db))
        second_pack.mark_reported(self.db)
        self.assertEqual(second_pack.evening_line(self.db), '')

    def test_unclear_never_repeats_and_lost_limits_are_taken_back(self):
        self.words(tg_second, '/second yes 10')
        self.store.lose = 'before'
        second_pack.run(self.db, NOW, self.store)
        self.store.lose = ''
        self.assertEqual(second_pack.run(self.db, NOW, self.store), 'unclear')
        self.assertEqual(len(self.store.writes), 1)
        second_pack.stop(self.db)
        second_pack.say_yes(10, self.db, NOW)
        real = self.store._request
        with patch.object(self.store, '_request', lambda m, e, d=None, retry=True: real(m, e, {k: v for k, v in d.items() if k != 'max_purchase_count'})):
            self.assertEqual(second_pack.run(self.db, NOW, self.store), 'unclear')
        self.assertEqual(self.store.codes, [])

    def test_receipts_get_the_code_and_lose_it_after_stop(self):
        auto.put(receipts.SWITCH, True, self.db)
        self.assertEqual(receipts.run(self.db, NOW, self.store, self.products), [1, 2, 3])
        self.words(tg_second, '/second yes 15')
        second_pack.run(self.db, NOW, self.store)
        day = NOW + DAY
        self.assertEqual(receipts.run(self.db, day, self.store, self.products), [1, 2, 3])
        code = second_pack.state(self.db)['name']
        self.assertIn(code, self.store.items['p1'][receipts.TEXT])
        self.assertEqual(receipts.run(self.db, day, self.store, self.products), [])     # 3 a day, and the notes are not forgotten
        self.store.items['p2'][receipts.TEXT] = 'My own words'
        self.assertEqual(receipts.run(self.db, day + DAY, self.store, self.products), [4, 5])
        self.words(tg_second, '/second stop')
        second_pack.run(self.db, day + DAY, self.store)
        self.assertEqual(self.store.codes, [])
        receipts.run(self.db, day + 2 * DAY, self.store, self.products)
        self.assertNotIn(code, self.store.items['p1'][receipts.TEXT])
        self.assertEqual(self.store.items['p2'][receipts.TEXT], 'My own words')

    def test_card_and_strangers(self):
        for text in ('/second', '/second yes 10', '/second stop', '/second off', '/second on'):
            self.words(tg_second, text)
        self.assertIsNone(tg_second.handle('/second on', dict(self.ctx, chat_id='9')))
        self.assertIsNone(tg_second.handle('/second yes 90', self.ctx))
        self.assertIsNone(tg_second.handle('second', self.ctx))


if __name__ == '__main__':
    unittest.main()
