"""Y6: links to a product that rests lead to a small true page; the full version of a live free sample never rests."""
import datetime as dt
from pathlib import Path
import unittest

import gumroad_autolist as auto
import gumroad_samples
import shelf_links
import shelf_rest
from tests import u6_store as shop

NOW = dt.datetime(2026, 12, 30, 6, tzinfo=dt.timezone.utc)
MODELS = [dict(pack_id=n, title=t, url=f'https://site.example/listed-{n}/') for n, t in ((2, 'Garden Season Planner'), (3, 'Reading Log Sheet'), (4, 'Garden Tool Tracker'), (5, 'Meal Sheet'))]


class Links(shop.Shop):
    def setUp(self):
        super().setUp()
        import tg_listed
        for aid, name in ((1, 'Garden Budget Sheet'), (2, 'Garden Season Planner'), (9, 'Never Listed Sheet')):
            self.add(aid, name)
            tg_listed.set_listed(aid, f'https://shop.gumroad.com/l/pack-{aid}', self.db, NOW - dt.timedelta(days=100))
        with auto.connect(self.db) as conn:
            conn.execute("UPDATE gumroad_attempts SET url='https://shop.gumroad.com/l/pack-'||aid")

    def off(self, aid):
        with auto.connect(self.db) as conn:
            conn.execute("UPDATE gumroad_attempts SET state='disabled' WHERE aid=?", (aid,))

    def test_an_old_address_shows_the_nearest_packs_and_a_live_page_is_never_touched(self):
        site = Path(self.db).parent / 'site'
        (site / 'listed-2').mkdir(parents=True)
        (site / 'listed-2' / 'index.html').write_text('live')
        self.assertEqual(shelf_links.build(site, MODELS, 'https://site.example', self.db), [])
        self.off(1)
        self.assertEqual(shelf_links.build(site, MODELS, 'https://site.example', self.db), ['listed-1'])
        page = (site / 'listed-1' / 'index.html').read_text()
        for words in ('not for sale right now', 'noindex', '/listed-2/', '/listed-4/', 'https://site.example/listed-1/'):
            self.assertIn(words, page)
        self.assertNotIn('gumroad.com/l/pack-1', page)
        self.assertNotIn('Garden Budget Sheet', page)
        import selltest_site
        selltest_site.public_check(page)
        self.off(2)                                                      # its page still stands: a model that is live wins over an old record
        self.assertEqual(shelf_links.build(site, MODELS, 'https://site.example', self.db), [])
        self.assertEqual((site / 'listed-2' / 'index.html').read_text(), 'live')

    def test_the_full_version_of_a_live_sample_never_rests(self):
        with auto.connect(self.db) as conn:
            gumroad_samples.schema(conn)
            conn.execute("INSERT INTO gumroad_samples VALUES('sheets',9,1)")
        self.assertIn(1, shelf_rest._live(self.db, NOW)[1])
        self.off(9)
        self.assertNotIn(1, shelf_rest._live(self.db, NOW)[1])


class SlowShop(unittest.TestCase):
    def test_old_pages_get_a_part_of_the_time_and_today_goes_on(self):
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
        import sell_slow_shop
        row = sell_slow_shop.play(days=2, products=34, seconds=20.0)
        self.assertEqual((row['cut'], row['listing'], row['sales']), (0, 2, 2))
        self.assertLess(row['longest'], sell_slow_shop.LIMIT)

    def test_a_write_is_never_stopped_and_the_limit_ends_with_the_care(self):
        class Client:
            def get_product(self, pid):
                return {'id': pid}
        with auto.care(-1):
            self.assertTrue(auto.care_over())
            with self.assertRaises(auto.APIError):
                auto.read_page(Client(), 'p1')
            self.assertEqual(Client().get_product('p1'), {'id': 'p1'})      # reading back a write does not go through read_page
        self.assertFalse(auto.care_over())
        self.assertEqual(auto.read_page(Client(), 'p1'), {'id': 'p1'})


if __name__ == '__main__':
    unittest.main()
