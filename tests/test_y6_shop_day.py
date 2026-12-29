"""Y6-B: the robot's book follows the shop, a person's change is told once and stays, and one lost answer never stops the page repairs."""
import datetime as dt
import tempfile
import unittest
from unittest import mock

import gumroad_autolist as auto
import listing_repairs as repairs
import shop_day
from tools import sell_shop_day as desk


class ShopDay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.start = desk.settled(temp.name)

    def play(self, *names):
        titles = [title for title, _f, _e in desk.CASES + desk.MORE]
        for name in names:
            with self.subTest(name):
                self.assertEqual(desk.rehearse(titles.index(name) + 1, self.start), [])

    def test_the_book_follows_the_shop(self):
        self.play('a product deleted by hand', 'switched off, and the owner wants it back', 'a new address by hand', 'the launch code deleted by hand')

    def test_a_persons_change_stays_and_the_old_one_comes_back_only_on_his_word(self):
        self.play('a true new name by hand stays', 'a price by hand, and the owner wants the old one', 'a code by hand that never ends, and the owner ends it')

    def test_what_the_files_do_not_hold_goes_and_the_owner_hears_it(self):
        self.play('a page that says something the file does not hold')

    def test_buyers_get_their_file_back_only_when_it_is_the_promised_one(self):
        self.play('the file is gone, the file switch is OFF', 'the file is gone, the file switch is ON', "file gone, but the robot's copy is not the promised one")

    def test_bundles_and_nothing_at_all(self):
        self.play('both bundles without a picture', 'a bundle without a category', 'nothing is different')

    def test_too_much_missing_at_once_is_not_believed(self):
        self.play('six products missing at once: nothing is believed')

    def test_two_changes_on_one_day(self):
        self.assertEqual((len(desk.CASES), len(desk.MORE), len({t for t, _f, _e in desk.CASES + desk.MORE})), (62, 60, 122))
        self.play('the price and the words, one product', 'the name and no search words, one product')

    def test_the_same_repair_comes_again_after_a_week_and_never_sooner(self):
        w = self.world()
        tagged = []
        for _ in range(16):                                            # somebody empties the search words every evening
            desk.item(w, 3)['tags'] = []
            w.run()
            tagged.append(bool(desk.item(w, 3)['tags']))
        days = [n for n, yes in enumerate(tagged) if yes]
        self.assertGreaterEqual(len(days), 2)
        self.assertTrue(all(b - a >= 7 for a, b in zip(days, days[1:])), days)

    def world(self):
        import copy
        import shutil
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        shutil.copytree(self.start.folder, temp.name + '/w')
        w = desk.World(temp.name + '/w', copy.deepcopy(self.start.shop))
        w.day = self.start.day
        return w

    def test_the_rehearsal_notices_a_robot_that_corrects_nothing(self):
        titles = [title for title, _f, _e in desk.CASES]
        with mock.patch.object(shop_day, '_believe_off'):
            self.assertTrue(desk.rehearse(titles.index('a product deleted by hand') + 1, self.start))

    def test_a_ledger_word_that_cannot_be_read_never_stops_the_repairs(self):
        w = self.world()
        with repairs.connect(w.db) as conn:
            conn.execute("INSERT INTO listing_repairs(key,product_id,day,state,expected) VALUES('crosssell:p1:x','p1',?,'reserved','crosssell')", (auto.local_day(w.shop.now),))
        desk.item(w, 2)['tags'] = []
        w.run(3)
        self.assertTrue(desk.item(w, 2)['tags'])
        self.assertEqual(repairs.stuck(w.db, w.shop.now)[0]['product_id'], 'p1')

    def test_both_line_writers_save_what_a_later_read_can_confirm(self):
        product = desk.item(self.start, 1)
        row = repairs.expected_of(repairs.expect(product, {'name': product['name']}))
        self.assertTrue(repairs._matches(product, row))
        self.assertEqual(repairs.expected_of('crosssell'), {})

    def test_a_big_shop_goes_on_in_the_next_run_and_the_gate_waits(self):
        w = self.world()
        now = w.shop.now + dt.timedelta(days=1)
        old = auto.get('money_gate_G2', {}, w.db)
        self.assertIsNone(shop_day.run(w.db, now, w.shop, w.products, seconds=-1))
        self.assertEqual(auto.get('money_gate_G2', {}, w.db), old)
        self.assertEqual(shop_day.run(w.db, now, w.shop, w.products), {})
        self.assertEqual(auto.get('money_gate_G2', {}, w.db), {'day': auto.local_day(now), 'good': 8, 'total': 8})
        reads = w.shop.reads
        shop_day.run(w.db, now, w.shop, w.products)
        self.assertEqual(w.shop.reads, reads)                       # once a day

    def test_in_a_very_slow_shop_every_product_gets_its_turn(self):
        import itertools
        from types import SimpleNamespace
        from unittest import mock
        w = self.world()
        auto.put(shop_day.KEY, {}, w.db)
        looked = []
        for n in range(1, 4):                                       # time for three of the eight products a day
            clock = itertools.count()
            with mock.patch.object(shop_day, 'time', SimpleNamespace(monotonic=lambda: next(clock))):
                self.assertIsNone(shop_day.run(w.db, w.shop.now + dt.timedelta(days=n), w.shop, w.products, seconds=3))
            looked.append(set(auto.get(shop_day.KEY, {}, w.db)['seen']))
        self.assertEqual(([len(day) for day in looked], len(set.union(*looked))), ([3, 3, 3], 8))

    def test_only_the_owner(self):
        import tg_shopday
        with mock.patch.dict('os.environ', TELEGRAM_CHAT_ID='1'):
            self.assertIsNone(tg_shopday.handle('/shopday nijam', {'chat_id': '2', 'db_path': self.start.db}))
            self.assertIsNone(tg_shopday.handle('shop', {'chat_id': '1', 'db_path': self.start.db}))


if __name__ == '__main__':
    unittest.main()
