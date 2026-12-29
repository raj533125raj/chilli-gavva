"""Y6-H-1 and I-1: the shop looked at many times a day, and a shop with many sales."""
import contextlib
import datetime as dt
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import gumroad_api
import gumroad_autolist as auto
import gumroad_sales

NOW = dt.datetime(2027, 6, 20, 4, tzinfo=dt.timezone.utc)


class Many:
    """50 sales a day for 90 days, ten on a page, newest first."""
    def __init__(self, days=90, a_day=50):
        self.rows = [dict(id=f's{d}-{k}', product_id='p1', created_at=(NOW - dt.timedelta(days=d, minutes=k)).strftime('%Y-%m-%dT%H:%M:%SZ'), price=900, currency='usd')
                     for d in range(days) for k in range(a_day)]
        self.asked, self.bad = 0, None

    def list_sales(self, after=None, page_key=None, product_id=None):
        self.asked += 1
        if self.bad and page_key == self.bad:
            raise gumroad_api.APIError('page key', 404)
        rows = [r for r in self.rows if not after or r['created_at'][:10] >= after]
        start = int(page_key or 0)
        return {'sales': [dict(r) for r in rows[start:start + 10]], 'next_page_key': str(start + 10) if start + 10 < len(rows) else None}


class LongLook(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db, self.said = str(Path(folder.name) / 'a.db'), []
        with auto.connect(self.db) as conn:
            conn.execute("INSERT INTO gumroad_attempts VALUES(1,1,'2027-01-01','listed','p1','https://x.gumroad.com/l/a','sheets','Pack')")
        auto.put('sales_cursor', (NOW - dt.timedelta(hours=3)).isoformat(), self.db)
        auto.put('sales_long_day', '2027-06-19', self.db)
        for patched in (mock.patch.object(gumroad_sales, 'deliver', return_value=0), mock.patch('aftersale_drafts.on_sale'), mock.patch('aftersale_drafts.run')):
            patched.start()
            self.addCleanup(patched.stop)

    def look(self, shop, hours=0):
        with contextlib.redirect_stdout(io.StringIO()):
            gumroad_sales.watch(self.db, NOW + dt.timedelta(hours=hours), shop, self.said.append)

    def test_a_look_back_longer_than_one_run_goes_on_in_the_next(self):
        shop = Many()
        with mock.patch.object(gumroad_sales, 'PAGES', 12), mock.patch('sale_sources.queue_evening'):
            shop.rows = [r for n, r in enumerate(shop.rows) if n % 10 == 0]          # 5 a day: 61 days back = 31 pages: three runs
            shop.rows[40 * 5]['refunded'] = True                                      # money back 40 days later
            self.look(shop)
            self.assertIsNotNone(auto.get(gumroad_sales.REST, None, self.db))
            for hours in (3, 6, 9):
                self.look(shop, hours)
        self.assertIsNone(auto.get(gumroad_sales.REST, None, self.db))
        self.assertEqual(self.said, [])                                               # it is no error any more
        with auto.connect(self.db) as conn:
            self.assertGreaterEqual(conn.execute('SELECT COUNT(*) FROM gumroad_sales').fetchone()[0], 300)
            self.assertEqual(conn.execute('SELECT active FROM gumroad_sales WHERE sale_id=?', (shop.rows[40 * 5]['id'],)).fetchone()[0], 0)

    def test_a_dead_place_marker_never_turns_the_shop_off(self):
        auto.put('enabled', True, self.db)
        shop = Many(3, 5)
        shop.bad = '999'
        auto.put(gumroad_sales.REST, {'after': '2027-04-01', 'page': '999', 'turn': 1}, self.db)
        with mock.patch('sale_sources.queue_evening'):
            self.look(shop)
        self.assertIsNone(auto.get(gumroad_sales.REST, None, self.db))
        self.assertTrue(auto.get('enabled', False, self.db))
        self.assertEqual(self.said, [])


class OnePage(unittest.TestCase):
    def client(self, answers):
        def door(req, timeout=0):
            self.asked.append((req.method, req.full_url))
            body = io.BytesIO(json.dumps({'success': True, 'product': {'id': 'p1', 'name': answers[0]}}).encode())
            return contextlib.closing(body)
        return gumroad_api.Client('test', opener=door)

    def test_a_page_is_read_once_and_again_after_a_write(self):
        self.asked, names = [], ['one']
        client = self.client(names)
        first = auto.read_page(client, 'p1')
        first['name'] = 'changed by the caller'
        self.assertEqual(auto.read_page(client, 'p1')['name'], 'one')
        self.assertEqual(len(self.asked), 1)
        self.assertEqual(client.get_product('p1')['name'], 'one')                      # a check always asks the shop
        self.assertEqual(len(self.asked), 2)
        client.set_fields('p1', {'name': 'two'})
        names[0] = 'two'
        self.assertEqual(auto.read_page(client, 'p1')['name'], 'two')
        with mock.patch.object(gumroad_api.time, 'monotonic', return_value=gumroad_api.time.monotonic() + 601):
            asked = len(self.asked)
            auto.read_page(client, 'p1')
            self.assertEqual(len(self.asked), asked + 1)

    def test_two_shops_never_share_a_page(self):
        self.asked = []
        a, b = self.client(['a']), self.client(['b'])
        self.assertEqual([auto.read_page(c, 'p1')['name'] for c in (a, b, a)], ['a', 'b', 'a'])


class Verdicts(unittest.TestCase):
    def test_a_page_is_judged_again_only_when_something_changed(self):
        import listing_repairs
        with tempfile.TemporaryDirectory() as folder:
            pack, db = Path(folder) / '1-pack', str(Path(folder) / 'a.db')
            pack.mkdir()
            (pack / 'product.zip').write_bytes(b'one')
            pages = [{'id': 'p1', 'name': 'A', 'description': 'x'}, {'id': 'p2', 'name': 'B', 'description': 'y'}]
            with mock.patch('file_facts.read', return_value={}) as read, mock.patch('listing_truth.check', return_value=[]):
                for call in (2, 2):
                    listing_repairs.promise_first(pages, lambda p: pack, db)
                    self.assertEqual(read.call_count, call)
                pages[0]['name'] = 'C'
                listing_repairs.promise_first(pages, lambda p: pack, db)
                self.assertEqual(read.call_count, 3)
                (pack / 'product.zip').write_bytes(b'two')
                listing_repairs.promise_first(pages, lambda p: pack, db)
                self.assertEqual(read.call_count, 5)
                with mock.patch.object(listing_repairs, '_rules', return_value='new rules'):
                    listing_repairs.promise_first(pages, lambda p: pack, db)
                self.assertEqual(read.call_count, 7)


class ManyProducts(unittest.TestCase):
    def test_the_shop_page_of_600_products_still_fits(self):
        import shop_page
        with tempfile.TemporaryDirectory() as folder:
            db = str(Path(folder) / 'a.db')
            with auto.connect(db):
                pass
            made = lambda count: shop_page.rows([dict(id=f'p{n}', name=f'Weekend Baby Log Number {n} Sheet', published=True, short_url=f'https://shop.gumroad.com/l/pack{n}',
                                                      thumbnail_url='https://public-files.gumroad.com/abc123', covers=[]) for n in range(count)], db)
            small, big = shop_page.page(made(26)), shop_page.page(made(600))
        self.assertNotIn('more are in the shop', small)
        self.assertIn('more are in the shop', big)
        self.assertLessEqual(len(big.encode()), shop_page.MAX_BYTES)
        self.assertGreater(big.count('/l/pack'), 40)


if __name__ == '__main__':
    unittest.main()
