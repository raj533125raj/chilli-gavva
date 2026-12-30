"""Y6-A: from the click of a buyer to every number the owner sees, and the faults that the forty cases found."""
import datetime as dt
import tempfile
import unittest
from pathlib import Path

import gumroad_autolist as auto
import gumroad_sales
import money_watch
import sale_sources
from tools import sell_first_sale as sale

NOW = dt.datetime(2026, 12, 29, 9, tzinfo=dt.timezone.utc)
# one case for every fault that was repaired
FAULTS = ('a bundle, its parts listed with a share', 'refund on the same day', 'refund after 20 days', 'refund after 70 days', 'dispute, then won',
          'a sale in the night', 'the owner looks at the sell test first', 'no phone for a day', 'six sales of one product at once',
          'a product the owner made by hand', 'a school buys 20 copies', "the phone's answer got lost")


class FirstSale(unittest.TestCase):
    def test_there_are_forty_different_cases(self):
        self.assertEqual((len(sale.CASES), len({name for name, _f in sale.CASES}), len({f for _n, f in sale.CASES})), (40, 40, 40))

    def test_every_repaired_fault_stays_repaired(self):
        numbers = {name: n for n, (name, _f) in enumerate(sale.CASES, 1)}
        for name in FAULTS:
            with self.subTest(case=name):
                self.assertEqual(sale.rehearse(numbers[name], small=True), (name, []))

    def test_forty_further_cases_and_three_of_them_played(self):
        names = [name for name, _f in sale.MORE]
        self.assertEqual((len(names), len(set(names))), (40, 40))
        for name in ('a code from last year, typed again', 'India, then the money back', 'a school buys 20 and gives all back'):
            with self.subTest(case=name):
                self.assertEqual(sale.rehearse(names.index(name) + 1, 'MORE', True), (name, []))

    def test_a_product_that_was_taken_off(self):
        self.assertEqual(sale.rehearse(1, sale.EXTRA, True)[1], [])

    def test_the_rehearsal_sees_a_robot_that_counts_wrong(self):
        """A check that cannot fail proves nothing."""
        from unittest import mock
        with mock.patch.object(gumroad_sales, 'counts', return_value=[]):
            self.assertTrue(sale.rehearse(3, small=True)[1])
        with mock.patch.object(gumroad_sales, 'returns_line', return_value=''):
            self.assertTrue(sale.rehearse(14, small=True)[1])


class Weekly(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db = str(Path(folder.name) / 'agent_data.db')

    def gate(self, now=NOW):
        return next((r['ok'] for r in money_watch.gates(self.db, now) if r['id'] == 'G1'), None)

    def test_the_gate_is_good_only_after_all_forty(self):
        bad = set()

        def play(todo):
            return {n: ['x'] if n in bad else [] for n in todo[:3]}
        for run in range(13):
            money_watch.first_sale(self.db, NOW, play)
        self.assertIsNone(self.gate())
        money_watch.first_sale(self.db, NOW, play)
        self.assertTrue(self.gate())
        later = NOW + dt.timedelta(days=4)
        bad.add(2)
        money_watch.first_sale(self.db, later, play)
        self.assertFalse(self.gate(later))
        bad.clear()
        for run in range(14):
            money_watch.first_sale(self.db, later, play)
        self.assertTrue(self.gate(later))

    def test_the_cases_are_played_in_a_process_of_their_own(self):
        self.assertEqual(money_watch._play([3])['3'], [])


class Words(unittest.TestCase):
    def test_many_sales_are_one_short_message(self):
        text = gumroad_sales.many_notice([(f'Pack {n % 6}', 'pins' if n % 2 else 'direct') for n in range(50)])
        self.assertTrue(text.startswith('Sale vachindi 🎉 50 kotha sales'))
        self.assertLessEqual(len(text.split('\n')), 5)
        self.assertEqual(text.count('Next:'), 1)

    def test_code_and_copies_are_kept_private(self):
        with tempfile.TemporaryDirectory() as folder:
            db = str(Path(folder) / 'a.db')
            with auto.connect(db) as conn:
                gumroad_sales.schema(conn)
                conn.execute("INSERT INTO gumroad_sales VALUES('s',1,'2026-12-29','2026-12-29',1,1,1)")
                sale_sources.record(conn, 's', 1, {'price': 5, 'quantity': 20, 'offer_code': {'code': 'NEW27', 'name': 'NEW27'}})
                evidence = conn.execute('SELECT evidence FROM sale_sources').fetchone()[0]
            self.assertEqual((sale_sources.copies(evidence), sale_sources.code_uses('new27', db), sale_sources.code_uses('OTHER', db)), (20, 1, 0))


if __name__ == '__main__':
    unittest.main()
