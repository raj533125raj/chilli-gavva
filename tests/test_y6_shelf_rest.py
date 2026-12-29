"""Y6-C-3: a year of the rest rule: what rests, comes back and leaves, and what it never touches."""
import datetime as dt
import unittest
from unittest import mock

import gumroad_autolist as auto
import gumroad_bundles
import shelf_rest
import tg_golive
from marketing import pack_numbers
from tests import u6_store as shop

START = dt.datetime(2026, 11, 1, 6, tzinfo=dt.timezone.utc)


class Year(shop.Shop):
    def fill(self):
        names = {1: 'Christmas Card List Sheet', 2: 'Valentine Dinner Planner', 3: '2026 Garden Planner', 4: 'Quiet Pantry Sheet', 5: 'Sold Once Sheet',
                 6: 'Bundle Part Sheet', 7: 'Unknown Numbers Sheet', 8: 'Improved Reading Log', 9: '2027 Goal Planner'}
        names.update({n: f'Busy Sheet {n}' for n in range(10, 26)})
        import tg_listed
        for aid, name in names.items():
            self.add(aid, name)
            tg_listed.set_listed(aid, f'https://shop.gumroad.com/l/pack-{aid}', self.db, START)
        with auto.connect(self.db) as conn:
            gumroad_bundles.schema(conn)
            conn.execute("INSERT INTO gumroad_bundles(buyer,aid,members,parts_cents,advice_cents) VALUES('x',25,'[6, 10, 11]',3,2)")
            pack_numbers.schema(conn)

    def views(self, day):
        """Running totals: 4, 5, 6 and 8 stand still, 7 is unknown, the others grow."""
        with auto.connect(self.db) as conn:
            for aid in range(1, 26):
                if aid != 7:
                    grow = 0 if aid in (4, 5, 6) or aid == 8 and day < 200 else day * 3
                    conn.execute('INSERT OR REPLACE INTO pack_numbers(aid,day,views) VALUES(?,?,?)', (aid, auto.local_day(self.now), grow))

    def change(self, aid, relist=False, db_path=None, products_dir=None, now=None, client=None, **_more):
        state = 'listed' if relist else 'disabled'
        self.moves.append(((now.date() - START.date()).days, aid, state))
        with auto.connect(self.db) as conn:
            conn.execute('UPDATE gumroad_attempts SET state=? WHERE aid=?', (state, aid))
            if relist:
                conn.execute('INSERT OR IGNORE INTO gumroad_success VALUES(?,?)', (auto.local_day(now), aid))

    def play(self, days, step=1):
        import gumroad_sales
        with mock.patch.object(auto, 'change_listing', self.change), mock.patch.object(gumroad_sales, 'counts', lambda db=None: [{'id': 5, 'day': '2026-12-20', 'sales': 1}]):
            for day in range(self.first, self.first + days, step):
                self.now = START + dt.timedelta(days=day)
                if day % 5 == 0 or not self.moves and day % 2 == 0:
                    self.views(day)
                if day == 190:
                    (self.products / 'upload' / '8-pack' / 'product.zip').write_bytes(b'better files')
                shelf_rest.run(self.db, self.now, self.store, self.products)
                line = shelf_rest.evening_line(self.db, self.now)
                if line:
                    self.lines.append(line)
                    shelf_rest.mark_reported(self.db)
            self.first += days

    def setUp(self):
        super().setUp()
        self.moves, self.lines, self.first = [], [], 0
        self.fill()

    def test_off_by_default_and_the_owners_switch(self):
        self.play(90, 5)
        self.assertEqual(self.moves, [])
        self.assertIn('products ki turn vastundi', self.words(tg_golive, '/golive rest', now=self.now))
        self.words(tg_golive, '/golive rest on')
        self.assertTrue(shelf_rest.is_on(self.db))
        self.assertIsNone(tg_golive.handle('/golive rest on', dict(self.ctx, chat_id='9')))
        self.words(tg_golive, '/golive rest off')
        self.assertFalse(shelf_rest.is_on(self.db))

    def test_one_year(self):
        shelf_rest.switch(True, self.db)
        self.play(420)
        by = {aid: [(d, s) for d, a, s in self.moves if a == aid] for aid in range(1, 26)}
        for aid in (5, 6, 7, *range(10, 25)):                           # sold until June, bundle part, unknown numbers, opened every week
            early = [m for m in by[aid] if m[0] < 180]
            self.assertEqual(early, [], (aid, by))
        self.assertEqual([by[6], by[7]], [[], []])
        self.assertEqual([s for _d, s in by[1]][:2], ['disabled', 'listed'])      # Christmas: rests in January, comes back in August
        self.assertTrue(75 <= by[1][0][0] <= 85 and 290 <= by[1][1][0] <= 300, by[1])
        self.assertTrue(110 <= by[2][0][0] <= 120, by[2])                         # Valentine: after 20 February
        self.assertEqual([s for _d, s in by[3]], ['disabled'])                    # a 2026 planner stays away
        self.assertTrue(60 <= by[4][0][0] <= 70, by[4])
        self.assertEqual([s for _d, s in by[4]], ['disabled'])                    # nobody looked, nothing better: it leaves
        self.assertEqual(shelf_rest.rows(self.db)[4]['state'], 'left')
        self.assertEqual([s for _d, s in by[8]][:2], ['disabled', 'listed'])      # it was made better while it rested
        self.assertTrue(by[9][0][0] > 425 if by[9] else True)                     # a 2027 planner stays the whole year 2027
        days = [d for d, _a, _s in self.moves]
        self.assertEqual(len(days), len(set(days)), 'more than one product on a day')
        self.assertEqual(len(self.lines), len(self.moves))
        self.assertFalse([x for x in self.lines if '$' in x])

    def test_new_packs_go_first_and_twelve_stay(self):
        import listing_days
        shelf_rest.switch(True, self.db)
        self.play(100, 2)
        with mock.patch.object(listing_days, 'stock', return_value=2):
            before = len([m for m in self.moves if m[2] == 'listed'])
            self.play(230, 5)
            self.assertEqual(len([m for m in self.moves if m[2] == 'listed']), before)
        with auto.connect(self.db) as conn:
            conn.execute("UPDATE gumroad_attempts SET state='disabled' WHERE aid>12")
        gone = len(self.moves)
        with mock.patch.object(shelf_rest, 'candidates', return_value=[(10, 'x', 'quiet')]):
            self.play(3)
        self.assertEqual(len([m for m in self.moves[gone:] if m[2] == 'disabled']), 0)

    def test_the_ledger_is_shared(self):
        import listing_repairs
        shelf_rest.switch(True, self.db)
        self.now = START + dt.timedelta(days=80)
        with listing_repairs.connect(self.db) as conn:
            conn.executemany("INSERT INTO listing_repairs(key,product_id,day,state,expected) VALUES(?,?,?,'done','{}')",
                             [(f'k{n}', f'p{n}', auto.local_day(self.now), ) for n in (20, 21, 22)])
        self.first = 80
        self.play(1)
        self.assertEqual(self.moves, [])


if __name__ == '__main__':
    unittest.main()
