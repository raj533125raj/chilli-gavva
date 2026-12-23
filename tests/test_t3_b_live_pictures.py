"""T3-B-1: the live products without a proper picture get one, 3 a day, through the shared ledger, with undo."""
import datetime as dt
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import gumroad_autolist as auto
import gumroad_bundles
import gumroad_samples
import listing_repairs
import shop_pictures as sp
import tg_listed
from tests.t3_store import Store
from tests.test_t3_a_before_publish import READY, pictures

NOW = dt.datetime(2026, 12, 23, 9, tzinfo=dt.timezone.utc)
NONE = (167, 165, 90, 35, 89, 32, 57, 150, 143, 142)      # no picture at all (lead, 23 Dec)
NO_SQUARE = tuple(range(1, 10))                            # a cover, but no square one
CUT = tuple(range(20, 26))                                 # a square cut from the wide cover by the robot


@unittest.skipUnless(READY, 'needs Pillow + poppler')
class LivePictures(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / 'products'
        self.db = str(Path(tmp.name) / 'robot.db')
        auto.put('probe', {'ok': True}, self.db)
        auto.put('enabled', True, self.db)

    def shop(self, none=(), no_square=(), cut=(), **kw):
        """Real folders + a store with these products."""
        rows = []
        for n, aid in enumerate(none + no_square + cut):
            name = f'{aid}-pack'
            place = self.root / 'upload' / name
            if aid == 167:          # a bundle: only a cover of its own
                pictures(self.root / 'bundles' / name, 0)
                with gumroad_bundles.guardrails.connect(self.db) as conn:
                    gumroad_bundles.schema(conn)
                    conn.execute("INSERT INTO gumroad_bundles VALUES('budget',167,'[1,2,3]',0,0,'x')")
            elif aid in (150, 143, 142):       # samples are kept under the parent pack's number
                parent = aid - 100
                pictures(self.root / 'lead-samples' / f'{parent}-pack', 3, n)
                with gumroad_samples.guardrails.connect(self.db) as conn:
                    gumroad_samples.schema(conn)
                    conn.execute('INSERT INTO gumroad_samples VALUES(?,?,?)', (f'n{aid}', aid, parent))
            else:
                pictures(place, 3, n)
            link = f'https://shop.gumroad.com/l/pack-{aid}'
            cover = {'id': f'old{aid}', 'url': f'https://public-files.gumroad.com/o{aid}.png', 'type': 'image'}
            rows.append({'id': f'p{aid}', 'name': f'Planner Number {aid}', 'description': 'd', 'price': 0, 'short_url': link,
                         'files': [{'id': 'f', 'name': 'product.zip', 'size': 9, 'filetype': 'zip'}],
                         'covers': [cover] if aid not in none else [],
                         'thumbnail_url': f'https://public-files.gumroad.com/cut{aid}.jpg' if aid in cut else None})
            with auto.connect(self.db) as conn:
                conn.execute("INSERT INTO gumroad_attempts VALUES (?,1,'2026-12-01','listed',?,?,'planner','T')",
                             (aid, f'p{aid}', link))
        return Store(rows, **kw)

    def go(self, store, day=0):
        return sp.run(self.db, self.root, NOW + dt.timedelta(days=day), store)

    def test_25_products_no_picture_first_three_a_day_until_all_are_right(self):
        store = self.shop(NONE, NO_SQUARE, CUT)
        before = [dict(p) for p in store.list_products()]
        first = [self.go(store, day) for day in range(9)]
        self.assertTrue(all(len(d) <= 3 for d in first))
        self.assertEqual({a for d in first[:4] for a in d[:10]} & set(NONE), set(NONE))     # empty boxes go first
        self.assertEqual(sorted(a for d in first for a in d), sorted(NONE + NO_SQUARE + CUT))
        for product in store.list_products():
            self.assertGreaterEqual(len(product['covers']), 4)
            self.assertTrue(sp.square_is_ours(product, self.db))
        self.assertEqual(self.go(store, 20), [])                                             # nothing is done twice
        for old, new in zip(before, store.list_products()):
            for key in ('name', 'description', 'price', 'short_url', 'files', 'published'):
                self.assertEqual(old[key], new[key])

    def test_shared_ledger_and_todays_product_first(self):
        store = self.shop((32, 35, 57, 89))
        with listing_repairs.connect(self.db) as conn:       # today two products already got a new text / file
            for pid in ('p89', 'other'):
                conn.execute("INSERT INTO listing_repairs(key,product_id,day,state,expected) VALUES(?,?,?,'done','{}')",
                             (pid, pid, auto.local_day(NOW)))
        self.assertEqual(self.go(store), [89, 32])             # 89 the same day, then only one more place today
        with listing_repairs.connect(self.db) as conn:
            self.assertEqual(len(listing_repairs.used_products(conn, auto.local_day(NOW))), 3)

    def test_failed_upload_is_told_never_blocks_repairs_and_heals_next_day(self):
        store = self.shop((32,), fail_at={3: 'lost'})
        self.assertEqual(self.go(store), [])
        self.assertIn('malli try: #32', sp.evening_line(self.db))
        self.assertFalse(listing_repairs.reconcile(store.list_products(), self.db, NOW))
        self.assertEqual(self.go(store, 1), [32])
        self.assertEqual(len(store.products['p32']['covers']), 4)
        self.assertIn('Shop photos pettanu: #32', sp.evening_line(self.db))
        sp.mark_reported(self.db)
        self.assertEqual(sp.evening_line(self.db), '')

    def test_undo_takes_only_our_pictures_away_and_is_not_redone(self):
        store = self.shop((), (7,))
        self.assertEqual(self.go(store), [7])
        self.assertTrue(sp.undo(store, 'p7', self.db, NOW))
        self.assertEqual([c['id'] for c in store.products['p7']['covers']], ['old7'])
        self.assertIsNone(store.products['p7']['thumbnail_url'])
        self.assertEqual(self.go(store, 1), [])

    def test_owner_product_switch_off_and_missing_files_are_left_alone(self):
        store = self.shop((32,))
        store.products['p32']['short_url'] = 'https://shop.gumroad.com/l/lbfcae'
        self.assertEqual(self.go(store), [])
        store.products['p32']['short_url'] = 'https://shop.gumroad.com/l/pack-32'
        auto.put('enabled', False, self.db)
        self.assertEqual(self.go(store), [])
        auto.put('enabled', True, self.db)
        with patch.object(sp, 'home', return_value=(None, ())):
            self.assertEqual(self.go(store), [])
        self.assertEqual(store.log, [])
        self.assertEqual(auto.get('shop_pictures', {}, self.db)['missing'], [32])


if __name__ == '__main__':
    unittest.main()
