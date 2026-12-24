"""U6-F: the first 8 products and the one question about doubles."""
import json
import unittest

import gumroad_autolist as auto
import shelf
import tg_shelf
from tests.u6_store import DAY, NOW, Shop


class Shelf(Shop):
    def setUp(self):
        super().setUp()
        for aid, title, tabs, rows in ((1, 'Garden Notes', 2, 5), (2, 'Applicants Resume Bundle Pack', 3, 5), (3, 'Applicants Resume Bundle Pack', 9, 300),
                                       (4, 'Monthly Budget Sheet', 8, 300), (5, 'Debt Payoff Tracker', 8, 300), (6, 'Student Expense Tracker', 4, 5),
                                       (7, 'Applicants Resume Bundle Pack', 2, 5), (8, 'Invoice Template', 4, 5), (9, 'Home Repairs Log', 4, 5), (10, 'Order Tracker', 4, 5)):
            self.add(aid, title, tabs=tabs, rows=rows)
        self.store.items['p4']['covers'] = [{'url': 'https://x/1.png'}]
        self.store.disable = lambda pid: self.store.items[pid].update(published=False)

    def test_eight_no_doubles_picture_first_and_no_amounts(self):
        shelf.refresh(self.store.list_products(), self.db)
        rows = shelf.first(self.db, self.products, NOW)
        self.assertEqual(len(rows), 8)
        self.assertEqual(rows[0]['aid'], 4)                                 # the only one with a picture
        self.assertEqual(rows[1]['aid'], 5)                                 # season and deep
        self.assertEqual({r['aid'] for r in rows} & {2, 7}, set())
        self.assertIn(3, {r['aid'] for r in rows})
        self.assertEqual(set(shelf.public_rows(self.db, self.products, NOW)[0]), {'pack', 'title', 'url'})
        self.assertNotRegex(json.dumps(shelf.public_rows(self.db, self.products, NOW)), r'price|cents|[$]')

    def test_question_yes_takes_off_three_a_day_and_nothing_before(self):
        self.assertEqual(shelf.run(self.db, NOW, self.store), [])
        said = self.words(tg_shelf, '/shelf')
        self.assertIn('#3 Applicants', said)
        self.assertEqual(shelf.run(self.db, NOW, self.store), [])
        self.words(tg_shelf, tg_shelf.OFF)
        with auto.connect(self.db) as conn:                                # two other products were changed today
            import listing_repairs
            listing_repairs.connect(self.db).close()
            for pid in ('p8', 'p9'):
                conn.execute("INSERT INTO listing_repairs(key,product_id,day,state) VALUES(?,?,'2026-12-24','done')", (pid, pid))
        self.assertEqual(shelf.run(self.db, NOW, self.store), [2])
        self.assertEqual(shelf.run(self.db, NOW + DAY, self.store), [7])
        self.assertFalse(self.store.items['p7']['published'])
        self.assertTrue(self.store.items['p3']['published'])
        self.assertIn('#2, #7', shelf.evening_line(self.db))
        shelf.mark_reported(self.db)
        self.assertEqual(shelf.evening_line(self.db), '')
        self.assertIsNone(shelf.doubles(self.db, self.products, NOW))

    def test_keep_is_never_asked_again_and_bundle_members_never_offered(self):
        self.words(tg_shelf, '/shelf')
        self.words(tg_shelf, tg_shelf.KEEP)
        self.assertIsNone(shelf.doubles(self.db, self.products, NOW))
        self.assertIn('Gumroad profile', self.words(tg_shelf, '/shelf'))
        self.words(tg_shelf, tg_shelf.OFF)                                  # nothing was shown: nothing is taken off
        self.assertEqual(shelf.run(self.db, NOW, self.store), [])
        auto.put(shelf.KEY, {}, self.db)
        import gumroad_bundles
        with auto.connect(self.db) as conn:
            gumroad_bundles.schema(conn)
            conn.execute("INSERT INTO gumroad_bundles(buyer,aid,members,parts_cents,advice_cents,url) VALUES('budget',4,'[2,7]',1,1,'')")
        self.assertIsNone(shelf.doubles(self.db, self.products, NOW))
        self.assertIsNone(tg_shelf.handle('/shelf', dict(self.ctx, chat_id='9')))


if __name__ == '__main__':
    unittest.main()
