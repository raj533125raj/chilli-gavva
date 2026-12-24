"""U6-E: the free January kit and the real picture of the full pack on every sample."""
import datetime as dt
import json
import unittest
import zipfile

import free_sample
import gumroad_autolist as auto
import gumroad_samples as samples
import january_kit_shop as january_kit
import listing_builder
import listing_truth
import sample_plan
import tg_listed
from tests.test_cxcd_listing import ReadyPacksFixture

NOW = dt.datetime(2026, 12, 26, 7, tzinfo=dt.timezone.utc)


class Kit(ReadyPacksFixture):
    PACKS = ((61, 'debt_payoff'),)

    def test_kit_once_a_year_and_a_picture_on_the_last_page(self):
        pack = next((self.products / 'upload').iterdir())
        (pack / listing_builder.PROFILE).write_text(json.dumps({'price_cents': 700}))
        tg_listed.set_listed(61, 'https://gumroad.com/l/pack61', self.db, NOW)
        for key, value in (('probe', {'ok': True}), ('enabled', True)):
            auto.put(key, value, self.db)
        with auto.connect(self.db) as conn:
            conn.execute("INSERT OR REPLACE INTO gumroad_attempts VALUES(61,1,'2026-12-01','listed','p61','https://gumroad.com/l/pack61','sheets','Debt Payoff Tracker')")
        plain = samples.choices(self.db, self.products, NOW)[0]                 # plan OFF: the normal sample, no kit
        self.assertNotIn('January', plain.name)
        self.assertEqual((plain.pack / 'sample.pdf').read_bytes().count(b'/Subtype /Image'), 1)
        self.assertEqual(len(free_sample.pages(plain.pack / 'sample.pdf')), 3)
        with auto.connect(self.db) as conn:
            conn.execute('DELETE FROM gumroad_samples')
        auto.put(sample_plan.SWITCH, True, self.db)
        found = samples.choices(self.db, self.products, NOW)
        self.assertEqual([p.name for p in found], [january_kit.title()])
        kit = found[0]
        self.assertEqual((kit.price, kit.sample_parent, len(free_sample.pages(kit.pack / 'sample.pdf'))), (0, 61, 6))
        with zipfile.ZipFile(kit.zip_path) as archive:
            self.assertEqual(set(archive.namelist()), {'sample.pdf', 'sample-letter.pdf', 'README.txt', 'LICENSE.txt'})
        self.assertTrue(samples.ends_with_paid_link(kit.description, 'https://gumroad.com/l/pack61?utm_source=sample'))
        self.assertEqual(listing_truth.gate(kit.name, kit.description, kit.pack, [], sample=True), [])
        self.assertEqual([p.aid for p in samples.choices(self.db, self.products, NOW)], [kit.aid])      # the same kit, no second one
        with auto.connect(self.db) as conn:
            conn.execute("INSERT INTO gumroad_attempts VALUES(?,1,'2026-12-26','listed','k','https://gumroad.com/l/kit','sheets','Kit')", (kit.aid,))
        self.assertEqual(january_kit.live_url(self.db), 'https://gumroad.com/l/kit')
        self.assertFalse(any('January' in p.name for p in samples.choices(self.db, self.products, NOW)))
        self.assertIsNone(january_kit.year(NOW + dt.timedelta(days=60)))


if __name__ == '__main__':
    unittest.main()
