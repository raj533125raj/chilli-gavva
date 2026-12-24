"""U6-H: the weekly decision, its numbers, and the first line."""
import datetime as dt
import unittest

import gumroad_autolist as auto
import keep_or_stop as keep
import robot_visits
import shelf
import tg_keep
from marketing import pack_numbers
from tests.u6_store import DAY, NOW, Shop

SUNDAY = NOW + 3 * DAY                                    # 27 December 2026


class Keep(Shop):
    def setUp(self):
        super().setUp()
        self.add(1, 'Monthly Budget Sheet', tabs=9, rows=300, price=500)
        self.add(2, 'Resume Kit', tabs=4)
        self.add(3, 'Order Tracker', tabs=4)
        for item in self.store.items.values():
            item.update(description='<p>Old text.</p>', covers=[{'url': 'https://x/1.png'}])
        shelf.refresh(self.store.list_products(), self.db)

    def views(self, aid, start, end, first='2026-12-01', last='2026-12-27'):
        with auto.connect(self.db) as conn:
            pack_numbers.schema(conn)
            for day, n in ((first, start), (last, end)):
                conn.execute('INSERT OR REPLACE INTO pack_numbers(aid,day,views,sales) VALUES(?,?,?,0)', (aid, day, n))

    def actions(self, now=SUNDAY):
        return {r['aid']: r['action'] for r in keep.decide(self.db, now, self.products)}

    def test_too_early_says_how_many_are_missing(self):
        self.views(1, 10, 50)
        found = {r['aid']: r for r in keep.decide(self.db, SUNDAY, self.products)}
        self.assertEqual((found[1]['action'], found[1]['need']), ('early', 60))
        self.assertEqual((found[2]['action'], found[2]['opened'], found[2]['need']), ('early', None, 100))
        self.assertIn('inka 60 real visits', self.words(tg_keep, '/keep'))
        self.assertIn('too early', keep.evening_line(self.db, SUNDAY))
        keep.mark_reported(self.db)
        self.assertEqual(keep.evening_line(self.db, SUNDAY), '')

    def test_our_own_visits_do_not_count(self):
        self.views(1, 0, 110)
        for _ in range(60):
            robot_visits.note('https://shop.gumroad.com/l/pack-1', 'x', self.db, SUNDAY)
        self.assertEqual(keep.decide(self.db, SUNDAY, self.products)[0]['opened'], 90)

    def test_one_step_at_a_time_and_each_needs_new_visits(self):
        self.views(1, 0, 150)
        self.assertEqual(self.actions()[1], 'picture')
        week2 = SUNDAY + 7 * DAY
        self.views(1, 150, 180, '2026-12-28', '2027-01-03')
        self.assertEqual(self.actions(week2)[1], 'early')
        self.views(1, 180, 400, '2027-01-04', '2027-01-10')
        self.assertEqual(self.actions(week2 + 7 * DAY)[1], 'line')
        self.assertIn('/keep line 1', self.words(tg_keep, '/keep'))

    def test_checkouts_without_a_sale_ask_about_the_price_and_a_sale_stops_everything(self):
        self.words(tg_keep, '/keep 1 views 40 checkouts 6')
        self.assertEqual(self.actions()[1], 'price')
        with auto.connect(self.db) as conn:
            import gumroad_sales
            gumroad_sales.schema(conn)
            conn.execute("INSERT INTO gumroad_sales VALUES('s',1,'2026-12-20T00:00:00+00:00','2026-12-20',1,1,1)")
        self.assertEqual(self.actions(SUNDAY + 7 * DAY)[1], 'keep')

    def test_first_line_written_once_and_taken_back(self):
        self.assertIn('9 tabs', self.words(tg_keep, '/keep line 1'))
        self.assertEqual(self.store.writes, [])
        self.assertEqual(keep.run(self.db, NOW, self.store, self.products), [])
        text = self.store.items['p1']['description']
        self.assertTrue(text.startswith('<p>Open one workbook with 9 tabs'), text)
        keep.run(self.db, NOW + DAY, self.store, self.products)
        self.assertEqual(len(self.store.writes), 1)
        self.words(tg_keep, '/keep undo 1')
        keep.run(self.db, NOW + DAY, self.store, self.products)
        self.assertEqual(self.store.items['p1']['description'], '<p>Old text.</p>')

    def test_unclear_line_is_not_sent_again(self):
        self.words(tg_keep, '/keep line 1')
        self.store.lose = 'before'
        keep.run(self.db, NOW, self.store, self.products)
        self.store.lose = ''
        keep.run(self.db, NOW + DAY, self.store, self.products)
        self.assertEqual(sum(w[0] == 'PUT' for w in self.store.writes), 1)

    def test_run_once_a_week_on_sunday_and_strangers(self):
        for n in range(8):
            self.assertEqual(keep.run(self.db, NOW + n * DAY, self.store, self.products), [])
        with keep.connect(self.db) as conn:
            self.assertEqual(conn.execute('SELECT DISTINCT day FROM keep_weeks').fetchall(), [('2026-12-27',)])
        self.assertIsNone(tg_keep.handle('/keep', dict(self.ctx, chat_id='9')))
        self.words(tg_keep, '/keep 99 views 3')


if __name__ == '__main__':
    unittest.main()
