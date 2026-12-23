"""CUE-1 / CUE-2: Cowork free-sample specs through the EXISTING free-sample path: one real tab from the paid
workbook (header copied, blank 'Example' rows, link-back line), truth + quality gates, listed only by the guarded
autolist at price 0 / pay-what-you-want minimum 0 with the shared daily cap; evening line; fake API only."""
import json
import zipfile
from unittest.mock import Mock, patch

import gumroad_autolist as auto
import gumroad_samples as samples
import listing_builder
import message_diet
import mockups
import sample_tab
import tg_listed
from tests.test_cxcd_listing import ReadyPacksFixture

PAID = 'https://example.gumroad.com/l/pack-31'


class CoworkSamples(ReadyPacksFixture):
    PACKS = ((51, 'sheets'),)

    def setUp(self):
        super().setUp()
        for pack in (self.products / 'upload').iterdir():
            (pack / listing_builder.PROFILE).write_text(json.dumps({'price_cents': int('2' + '00')}))
        tg_listed.set_listed(51, PAID, self.db, self.ctx['now'])
        auto.put('probe', {'ok': True}, self.db)
        auto.put('enabled', True, self.db)
        self.client = Mock()
        self.client.list_products.return_value = []
        self.client.create_product.side_effect = lambda **kw: {'id': kw['permalink'], 'url': 'https://example.gumroad.com/l/' + kw['permalink']}
        from tests.t3_store import keep_pictures
        keep_pictures(self.client)   # T3-A-1
        source = next(p for p in self.products.iterdir() if p.is_dir() and list(p.glob('*.xlsx')))
        names = [n for n, _rows in mockups._xlsx_sheets(next(source.glob('*.xlsx')))]
        helpers = {'start here', 'dashboard', 'settings', 'example', 'instructions'}      # T1-B: pages without a buyer's table
        self.tab = next(n for n in names if n.lower() not in helpers)

    def sample(self):
        with patch.dict(sample_tab.SPECS, {'pack-31': self.tab}):
            found = samples.choices(self.db, self.products, self.ctx['now'])
        self.assertEqual(len(found), 1)
        return found[0]

    def test_real_tab_example_rows_and_link_back(self):
        sample = self.sample()
        with zipfile.ZipFile(sample.pack / 'product.zip') as archive:
            self.assertEqual(set(archive.namelist()), {'sample.pdf', 'sample.xlsx', 'README.txt', 'LICENSE.txt'})
            archive.extract('sample.xlsx', self.products)
        sheets = mockups._xlsx_sheets(self.products / 'sample.xlsx')
        self.assertEqual([n for n, _ in sheets], [self.tab])            # one tab only, the real one
        rows = [r for r in sheets[0][1] if any(str(c).strip() for c in r)]
        flat = [' '.join(map(str, r)) for r in rows]
        self.assertTrue(flat[0].startswith('FREE SAMPLE: the real ' + self.tab + ' tab'))
        self.assertEqual(sum(1 for r in rows if r and r[0] == 'Example'), 5)
        self.assertTrue(all(not any(str(c).strip() for c in r[1:]) for r in rows if r and r[0] == 'Example'))
        self.assertIn(PAID, flat[-1])
        self.assertTrue(flat[-1].startswith('Full version:'))
        paid = next(p for p in self.products.iterdir() if p.is_dir() and list(p.glob('*.xlsx')))
        _, real = sample_tab.find_tab(paid, self.tab)
        header = next(r for r in real if sum(1 for c in r if str(c).strip()) >= 2)
        self.assertIn([c for c in header if c != '(formula)'], [r[:len(header)] for r in rows])   # header copied
        self.assertIn('sample.xlsx', sample.description)
        self.assertIn(self.tab, sample.description)
        samples.check(sample.pack, PAID)

    def test_missing_tab_keeps_the_pdf_only_sample(self):
        with patch.dict(sample_tab.SPECS, {'pack-31': 'Grooming Log'}):
            found = samples.choices(self.db, self.products, self.ctx['now'])
        with zipfile.ZipFile(found[0].pack / 'product.zip') as archive:
            self.assertNotIn('sample.xlsx', archive.namelist())

    def test_guarded_autolist_zero_price_cap_and_evening_line(self):
        sample = self.sample()
        with auto.connect(self.db) as conn:   # the paid parent already used one of today's two slots
            conn.execute('INSERT INTO gumroad_daily VALUES(?,?)', (auto.local_day(self.ctx['now']), 51))
        with patch.dict(sample_tab.SPECS, {'pack-31': self.tab}):
            got = auto.run(self.db, self.products, self.ctx['now'], self.client, self.texts.append)
        self.assertEqual(got, [sample.aid], self.texts)
        kwargs = self.client.create_product.call_args.kwargs
        self.assertEqual(kwargs['price'], 0)
        self.assertTrue(kwargs['customizable_price'])
        self.assertEqual(auto.listed_today(self.db, self.ctx['now']), 1)
        with patch.dict(sample_tab.SPECS, {'pack-31': self.tab}):   # both daily slots used: nothing more today
            self.assertEqual(auto.run(self.db, self.products, self.ctx['now'], self.client, self.texts.append), [])
        self.assertEqual(self.client.create_product.call_count, 1)
        self.assertEqual(samples.evening_line(self.db, self.ctx['now']), 'Free sample live: 1 (free, /unlist N tho teeyochu)')
        evening = self.ctx['now'].replace(hour=14)
        self.assertIn('Free sample live: 1', message_diet.card('evening', self.db, evening))

    def test_switch_off_means_nothing_is_listed(self):
        self.sample()
        auto.put('enabled', False, self.db)
        self.assertEqual(auto.run(self.db, self.products, self.ctx['now'], self.client, self.texts.append), [])
        self.client.create_product.assert_not_called()
        self.assertEqual(samples.evening_line(self.db, self.ctx['now']), '')


if __name__ == '__main__':
    __import__('unittest').main()
