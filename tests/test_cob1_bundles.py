"""COB-1: buyer bundles listed through the same guarded autolist (2/day), private price below the parts."""
import datetime as dt
import hashlib
import json
import unittest
import zipfile
from unittest.mock import Mock

import gumroad_autolist as auto
import gumroad_bundles as bundles
import listing_builder
import tg_listed
from tests.test_cxcd_listing import ReadyPacksFixture

try:
    from PIL import Image
    HAS_PILLOW = True
except ImportError:
    HAS_PILLOW = False

PRICES = {61: 700, 62: 900, 63: 1200}


@unittest.skipUnless(HAS_PILLOW, "Pillow required")
class Bundles(ReadyPacksFixture):
    PACKS = ((61, 'debt_payoff'), (62, 'couples_budget'), (63, 'sinking_funds'))

    def setUp(self):
        super().setUp()
        for pack in (self.products/'upload').iterdir():
            aid = int(pack.name.split('-')[0])
            (pack/listing_builder.PROFILE).write_text(json.dumps({'price_cents': PRICES[aid]}))
        for aid in PRICES:
            tg_listed.set_listed(aid, f'https://gumroad.com/l/pack{aid}', self.db, self.ctx['now'])
        auto.put('probe', {'ok': True}, self.db); auto.put('enabled', True, self.db)
        self.client = Mock()
        # W6-D-1: the member packs are live on the store, so the bundle's item names must match their live titles
        # (was []: an empty store made every bundle item 'not a live title')
        self.client.list_products.return_value = [
            {'id': str(p.aid), 'name': p.name, 'published': True, 'short_url': f'https://gumroad.com/l/pack{p.aid}'}
            for p in auto.choices(self.db, self.products, self.ctx['now'], {'include': set(PRICES)})]
        self.client.create_product.side_effect = lambda **kw: {'id': kw['permalink'], 'url': 'https://gumroad.com/l/'+kw['permalink']}

    def test_bundle_built_from_real_packs_with_links_cover_contents(self):
        found = bundles.choices(self.db, self.products, self.ctx['now'])
        self.assertEqual(len(found), 1)
        b = found[0]
        self.assertEqual(b.kind, 'bundle')
        self.assertEqual(sorted(b.bundle_members), [61, 62, 63])
        self.assertIn('Budget Bundle', b.name)
        for aid in PRICES:   # the bundle page links every single pack
            self.assertIn(f'https://gumroad.com/l/pack{aid}', b.description)
        parts = sum(PRICES.values())
        self.assertLess(b.price, parts)
        self.assertGreater(b.price, 0)
        self.assertNotRegex(b.description + b.name, r'[$]\s*\d|\d+\s*(?:USD|cents)')
        with zipfile.ZipFile(b.zip_path) as z:
            names = z.namelist()
            contents = z.read('CONTENTS.txt').decode()
        self.assertIn('LICENSE.txt', names)
        for n, aid in enumerate(sorted(PRICES), 1):
            member = next(p for p in auto.choices(self.db, self.products, self.ctx['now'], {'include': {aid}}))
            with zipfile.ZipFile(member.zip_path) as mz:
                for name in mz.namelist():
                    if not name.endswith('/'):
                        self.assertTrue(any(x.endswith('/' + name) and x.startswith(f'{n}-') for x in names), name)
                        self.assertIn(name, contents)
        with Image.open(b.cover_path) as im:
            self.assertEqual(im.size, (1280, 720))
        bundles.check(b, self.db, self.products)
        row = bundles.rows(self.db)[0]
        self.assertEqual((row['parts_cents'], row['advice_cents']), (parts, b.price))
        self.assertTrue(any('advice' in line and 'private' in line for line in bundles.advice_lines(self.db)))

    def test_listed_through_autolist_counts_in_daily_two_and_links_back(self):
        # free samples have their own test; here they are off so the bundle meets the daily cap
        import gumroad_samples
        from tests.t3_store import keep_pictures
        keep_pictures(self.client)   # T3-A-1: the bundle goes live only with its pictures
        self.enterContext(__import__('unittest.mock').mock.patch.object(gumroad_samples, 'choices', return_value=[]))
        day = auto.local_day(self.ctx['now'])
        with auto.connect(self.db) as conn:   # one slot already used today by another pack
            conn.execute('INSERT INTO gumroad_daily VALUES(?,?)', (day, 99))
        got = auto.run(self.db, self.products, self.ctx['now'], self.client, self.texts.append)
        bundle_aid = bundles.rows(self.db)[0]['aid']
        self.assertIn(bundle_aid, got, self.texts)
        self.assertEqual(len(got), 1)                  # the bundle used the second (last) slot of the day
        kwargs = self.client.create_product.call_args.kwargs
        self.assertFalse(kwargs['published'])
        self.assertLess(kwargs['price'], sum(PRICES.values()))
        self.client.enable.assert_called_once()
        self.assertFalse(tg_listed.get_listed(bundle_aid, self.db))   # not mixed into single-pack receipts
        back = bundles.links_for_members(self.db)
        self.assertEqual(sorted(back), [61, 62, 63])
        self.assertTrue(back[61][1].startswith('https://gumroad.com/l/pack-'))
        # no second listing of the same bundle the next day
        self.assertEqual(auto.listed_today(self.db, self.ctx['now']), 1)
        self.assertEqual(auto.run(self.db, self.products, self.ctx['now'] + dt.timedelta(days=1),
                                  self.client, self.texts.append), [])
        self.assertEqual(self.client.create_product.call_count, 1)

    def test_off_or_paused_or_too_few_members_lists_nothing(self):
        auto.put('enabled', False, self.db)
        self.assertEqual(bundles.choices(self.db, self.products, self.ctx['now']), [])
        auto.put('enabled', True, self.db)
        tg_listed.remove_listed(63, self.db)
        self.assertEqual(bundles.choices(self.db, self.products, self.ctx['now']), [])

    def test_tampered_bundle_zip_refused(self):
        b = bundles.choices(self.db, self.products, self.ctx['now'])[0]
        with zipfile.ZipFile(b.zip_path, 'a') as z:
            z.writestr('1-extra/evil.txt', 'not from a member')
        with self.assertRaisesRegex(ValueError, 'does not match'):
            bundles.check(b, self.db, self.products)


class Grouping(unittest.TestCase):
    def item(self, aid, name, kind='sheets', price=500, tags=()):
        return listing_builder.Listing(aid, None, name, '', price, 'usd', tuple(tags), None, None, kind, '')

    def test_freelancer_example_and_minimum_three(self):
        packs = [self.item(1, 'Freelancer Invoice Tracker'), self.item(2, 'Client Rate Calculator Sheet'),
                 self.item(3, 'Freelance Client Tracker'), self.item(4, 'Resume Template', 'resume'),
                 self.item(5, 'Cover Letter Pack', 'resume')]
        g = bundles.groups(packs)
        self.assertEqual(list(g), ['freelancer'])
        self.assertEqual([m.aid for m in g['freelancer'][1]], [1, 2, 3])

    def test_free_packs_and_max_four(self):
        packs = [self.item(i, f'Budget Sheet {i}') for i in range(1, 7)] + [self.item(9, 'Budget free', price=0)]
        self.assertEqual([m.aid for m in bundles.groups(packs)['budget'][1]], [1, 2, 3, 4])

    def test_price_advice_always_below_parts(self):
        for prices in ([700, 900, 1200], [100, 100, 100], [1, 1, 1], [999, 999, 999, 999]):
            parts, advice = bundles.price_advice(prices)
            self.assertEqual(parts, sum(prices))
            self.assertLess(advice, parts)
            self.assertGreater(advice, 0)


if __name__ == '__main__':
    unittest.main()
