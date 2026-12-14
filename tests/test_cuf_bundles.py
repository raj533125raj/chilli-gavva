"""CUF-1: Cowork two-pack bundles are built only from packs that are listed AND visible on the public store page
(the /hidden check); the price comes from the existing private rule (below the sum of its parts); the bundle
still goes through the same guarded autolist path."""
import json
import unittest
from unittest.mock import patch

import gumroad_autolist as auto
import gumroad_bundles as bundles
import listing_builder
import tg_listed
from tests.test_cxcd_listing import ReadyPacksFixture

try:
    import PIL  # noqa: F401
    HAS_PILLOW = True
except ImportError:
    HAS_PILLOW = False

PRICES = {61: 700, 62: 900}
PAIRS = [("pair-test", "Home and Pet Costs", ("pack-61", "pack-62"))]


@unittest.skipUnless(HAS_PILLOW, "Pillow required")
class CoworkPairs(ReadyPacksFixture):
    PACKS = ((61, 'debt_payoff'), (62, 'resume'))

    def setUp(self):
        super().setUp()
        for pack in (self.products / 'upload').iterdir():
            aid = int(pack.name.split('-')[0])
            (pack / listing_builder.PROFILE).write_text(json.dumps({'price_cents': PRICES[aid]}))
        for aid in PRICES:
            tg_listed.set_listed(aid, f'https://example.gumroad.com/l/pack-{aid}', self.db, self.ctx['now'])
        with auto.connect(self.db) as conn:
            for aid in PRICES:
                conn.execute("INSERT INTO gumroad_attempts VALUES(?,1,'2026-12-13','listed',?,?,'paid','x')",
                             (aid, f'prod{aid}', f'https://example.gumroad.com/l/pack-{aid}'))
        auto.put('probe', {'ok': True}, self.db)
        auto.put('enabled', True, self.db)
        self.enterContext(patch.object(bundles, 'COWORK_PAIRS', PAIRS))

    def store_check(self, hidden=()):
        auto.put('public_store_check', {'day': '2026-12-14', 'api': 2, 'public': 2 - len(hidden),
                                        'hidden': [{'id': h, 'name': h, 'reason': 'section'} for h in hidden]}, self.db)

    def test_pair_built_when_both_live_and_visible_price_from_existing_rule(self):
        self.store_check()
        found = bundles.choices(self.db, self.products, self.ctx['now'])
        self.assertEqual(len(found), 1)
        b = found[0]
        self.assertEqual(sorted(b.bundle_members), [61, 62])
        self.assertEqual(b.name, 'Home and Pet Costs Bundle: 2 Packs in One Download')
        parts, advice = bundles.price_advice(PRICES.values())
        self.assertEqual(b.price, advice)
        self.assertLess(b.price, parts)
        self.assertNotRegex(b.description + b.name, r'[$]\s*\d|\d+\s*(?:USD|cents)')
        bundles.check(b, self.db, self.products)
        self.assertEqual(bundles.rows(self.db)[0]['buyer'], 'pair-test')

    def test_hidden_member_means_no_bundle(self):
        self.store_check(hidden=('prod62',))
        self.assertEqual(bundles.choices(self.db, self.products, self.ctx['now']), [])

    def test_no_store_check_yet_means_no_bundle(self):
        self.assertEqual(bundles.choices(self.db, self.products, self.ctx['now']), [])

    def test_unlisted_member_means_no_bundle(self):
        self.store_check()
        tg_listed.remove_listed(62, self.db)
        self.assertEqual(bundles.choices(self.db, self.products, self.ctx['now']), [])

    def test_autolist_off_builds_nothing(self):
        self.store_check()
        auto.put('enabled', False, self.db)
        self.assertEqual(bundles.choices(self.db, self.products, self.ctx['now']), [])


if __name__ == '__main__':
    unittest.main()
