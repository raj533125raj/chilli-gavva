"""U6-B: price advice from the real files, and price changes only after the owner's yes."""
import unittest

import gumroad_autolist as auto
import gumroad_bundles
import listing_repairs
import price_advice
import price_writer
import sell_ready
import tg_prices
from owner_private import OwnerPrivateText
from tests.u6_store import DAY, NOW, Shop


class Prices(Shop):
    def setUp(self):
        super().setUp()
        self.add(1, 'Small Sheet', tabs=3)
        self.add(2, 'Budget System', tabs=12, rows=320)
        self.add(3, 'Study Planner', tabs=8)
        self.add(4, 'Debt Tracker', tabs=12, rows=320)
        self.add(5, 'Rent Tracker', tabs=8)

    def run_store(self, day=0):
        return price_writer.run(self.db, NOW + day * DAY, self.store, self.products)

    def price(self, aid):
        return self.store.items[f'p{aid}']['price']

    def test_advice_counts_the_real_files(self):
        rows = {r['aid']: r for r in price_advice.table(self.db, self.products)}
        self.assertEqual([(rows[n]['step'], rows[n]['want'], rows[n]['state']) for n in (1, 2, 3)],
                         [('small', 500, 'same'), ('deep', 900, 'go'), ('full', 700, 'go')])
        self.assertIn('12 tabs', rows[2]['why'])
        self.assertTrue(all(r['want'] >= 500 for r in rows.values()))

    def test_twins_and_unknown_files_get_no_high_price(self):
        self.add(6, 'Budget System', tabs=12, rows=320)
        (self.products / 'upload' / '3-pack' / 'product.zip').unlink()
        rows = {r['aid']: r for r in price_advice.table(self.db, self.products)}
        self.assertEqual((rows[2]['step'], rows[6]['step']), ('full', 'full'))
        self.assertEqual((rows[3]['state'], rows[3]['want']), ('unknown', None))

    def test_the_old_advice_reads_the_real_snapshot(self):
        from unittest.mock import patch
        folder = self.products / 'upload' / '2-pack'
        with patch('product_counts.snapshot', return_value={'packs': [(2, 'Budget System', folder, {})]}):     # tuples, as in real life
            self.assertEqual(price_advice.compute(2, self.db, self.products)['approval_id'], 2)
            self.assertIsNone(price_advice.compute(77, self.db, self.products))

    def test_nothing_without_a_yes_and_strangers_get_nothing(self):
        self.assertIsNone(tg_prices.handle('/prices', dict(self.ctx, chat_id='9')))
        self.assertIsNone(tg_prices.handle('price list', self.ctx))
        self.assertIn('Mundu table', self.words(tg_prices, '/prices yes'))
        text = self.words(tg_prices, '/prices')
        self.assertIsInstance(self.texts[0], OwnerPrivateText)
        self.assertEqual(len(self.photos), 1)
        self.assertIn('4 marchavachu', text)
        self.words(tg_prices, tg_prices.KEEP)
        self.assertIn('Mundu table', self.words(tg_prices, tg_prices.YES))
        self.assertEqual((self.run_store(), self.store.writes), ([], []))

    def test_three_a_day_read_back_and_undo(self):
        self.words(tg_prices, '/prices')
        self.words(tg_prices, tg_prices.YES)
        self.assertEqual(self.run_store(), [2, 3, 4])
        self.assertEqual(self.run_store(), [])
        self.assertEqual(self.run_store(1), [5])
        self.assertEqual([self.price(n) for n in (1, 2, 3, 4, 5)], [500, 900, 700, 900, 700])
        self.assertTrue(all(set(w[2]) == {'price'} for w in self.store.writes))
        line = price_writer.evening_line(self.db)
        self.assertIn('4 products', line)
        self.assertFalse(sell_ready.check_money_text(line))
        price_writer.mark_reported(self.db)
        self.assertEqual(price_writer.evening_line(self.db), '')
        self.assertTrue(all(r['state'] == 'same' for r in price_advice.table(self.db, self.products)))
        self.words(tg_prices, '/prices undo')
        self.assertEqual(len(self.run_store(2)), 3)
        self.assertEqual(len(self.run_store(3)), 1)
        self.assertEqual({self.price(n) for n in range(1, 6)}, {500})

    def test_switch_off_pause_and_the_shared_ledger(self):
        self.words(tg_prices, '/prices')
        self.words(tg_prices, tg_prices.YES)
        auto.put('enabled', False, self.db)
        self.assertEqual(self.run_store(), [])
        auto.put('enabled', True, self.db)
        with listing_repairs.connect(self.db) as conn:
            for n in 'abc':
                conn.execute("INSERT INTO listing_repairs(key,product_id,day,state,expected) VALUES(?,?,?,'done','{}')", (n, n, auto.local_day(NOW)))
        self.assertEqual((self.run_store(), self.store.writes), ([], []))
        self.assertEqual(self.run_store(1), [2, 3, 4])

    def test_lost_answers_are_never_sent_twice(self):
        for lose, end in (('after', 'live'), ('before', 'owner')):
            with self.subTest(lose):
                self.setUp()
                self.words(tg_prices, '/prices')
                self.words(tg_prices, tg_prices.YES)
                self.store.lose = lose
                self.assertEqual(self.run_store(), [])
                self.assertEqual(len(self.store.writes), 1)
                self.store.lose = ''
                self.run_store()
                self.assertEqual(len(self.store.writes), 1)            # still unclear: nothing else is written
                for day in range(1, 6):
                    listing_repairs.reconcile(self.store.list_products(), self.db, NOW + day * DAY)
                    self.run_store(day)
                self.assertEqual(price_writer.rows(self.db)[2]['state'], end)
                self.assertEqual(sum(w[1].endswith('/p2') for w in self.store.writes), 1)

    def test_owner_hand_price_old_file_and_lowest_price_win(self):
        self.words(tg_prices, '/prices')
        self.words(tg_prices, tg_prices.YES)
        self.store.items['p2']['price'] = 1234                          # changed by hand on the store
        self.store.items['p3']['files'][0]['size'] = 5000               # the small old file is still live
        self.assertEqual(self.run_store(), [4, 5])
        self.assertEqual((self.price(2), self.price(3)), (1234, 500))
        self.assertEqual(price_writer.rows(self.db)[3]['state'], 'yes')
        self.store.items['p3']['files'][0]['size'] = (self.products / 'upload/3-pack/product.zip').stat().st_size
        self.assertEqual(self.run_store(1), [3])
        self.words(tg_prices, '/prices min 8')
        rows = {r['aid']: r for r in price_advice.table(self.db, self.products)}
        self.assertEqual(rows[1]['want'], 800)
        self.assertEqual(price_writer.say_yes({'1': [500, 700]}, self.db, NOW), 0)

    def test_a_bundle_stays_cheaper_than_its_parts(self):
        self.add(9, 'Money Bundle: 3 Packs', price=1000)
        with auto.connect(self.db) as conn:
            gumroad_bundles.schema(conn)
            conn.execute("INSERT INTO gumroad_bundles VALUES('budget',9,'[2,3,4]',1500,1000,'https://x')")
        rows = {r['aid']: r for r in price_advice.table(self.db, self.products)}
        self.assertEqual((rows[9]['step'], rows[9]['want']), ('bundle', 1700))
        self.words(tg_prices, '/prices')
        self.words(tg_prices, tg_prices.YES)
        self.assertEqual(self.run_store(), [2, 3, 4])
        self.assertEqual(self.price(9), 1000)
        self.assertEqual(self.run_store(1), [5, 9])
        self.assertLess(self.price(9), sum(self.price(n) for n in (2, 3, 4)))


if __name__ == '__main__':
    unittest.main()
