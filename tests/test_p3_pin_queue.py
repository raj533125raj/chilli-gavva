"""P3-G-1: Cowork pin texts -> checked Pin queue -> Pinterest RSS items (one new per product per day, max 5 a day)."""
import datetime as dt
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock
import xml.etree.ElementTree as ET

import cowork_gate
import mockups
import pin_queue
from tests.test_cxcd_listing import ReadyPacksFixture

NOW = dt.datetime(2026, 12, 16, 7, tzinfo=dt.timezone.utc)


class CommittedTexts(unittest.TestCase):
    def test_path_e_texts_imported_and_gated(self):
        data = json.loads(pin_queue.TEXTS_FILE.read_text())
        total = sum(len(v.get('titles', [])) + len(v.get('descriptions', [])) for v in data.values())
        self.assertGreaterEqual(total, 300)
        import pin_ready
        for code, parts in data.items():
            for title in parts.get('titles', []):
                self.assertEqual(cowork_gate.sentence_problems(title), [], (code, title))
                self.assertFalse(pin_ready.check_money_text(title), (code, title))
            for desc in parts.get('descriptions', []):
                self.assertEqual(cowork_gate.clean(desc)[1], [], (code, desc))


@unittest.skipUnless(mockups.available(), 'Pillow and Poppler required')
class Queue(ReadyPacksFixture):
    def setUp(self):
        super().setUp()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.texts = Path(tmp.name) / 'pin_texts.json'
        self.texts.write_text(json.dumps({
            'pack-51': {'titles': ['Keep your weekly costs in one place', 'Track each cost on the day you pay it',
                                   'Guaranteed to make you rich', 'A sheet with 40 tabs for every cost',
                                   'Budget tracker for Notion users'],
                        'descriptions': ['Write each cost in one row and check the list once a week.',
                                         'It costs $10 and saves you money.']},
            'pack-52': {'titles': ['Keep every job application in one list'],
                        'descriptions': ['Write the date, the company and the next step for each application.']}}))
        self.enterContext(mock.patch.object(pin_queue, 'TEXTS_FILE', self.texts))
        import tg_listed
        for aid in (51, 52):
            tg_listed.set_listed(aid, f'https://example.gumroad.com/l/pack-{aid}', self.db, NOW)

    def models(self):
        import listed_site
        site = self.products / 'public'
        listed_site.build(self.db, site, self.products)
        return site

    def test_only_checked_texts_one_per_product_per_day_into_the_feed(self):
        import listed_site
        import pinterest_rss
        with mock.patch('gumroad_autolist.local_day', return_value='2026-12-16'):
            site = self.models()
        pack = next(p for p in listed_site.selltest.candidates(self.db, self.products, include={51}) if p['id'] == 51)
        pairs = pin_queue.checked_pairs(51, pin_queue.facts_for({'folder': pack['folder']}, self.products))
        titles = [t for t, _d in pairs]
        self.assertEqual(titles, ['Keep your weekly costs in one place', 'Track each cost on the day you pay it'])
        self.assertTrue(all(d == 'Write each cost in one row and check the list once a week.' for _t, d in pairs))
        def feed_text():
            return ''.join(p.read_text() for p in (site / 'pins').glob('*.xml'))
        text = feed_text()
        self.assertIn('Keep your weekly costs in one place', text)
        self.assertNotIn('Track each cost on the day', text)                # one new text per product per day
        self.assertIn('Keep every job application in one list', text)
        for bad in ('Guaranteed', '40 tabs', 'Notion', '$10'):
            self.assertNotIn(bad, text)
        with mock.patch('gumroad_autolist.local_day', return_value='2026-12-16'):
            self.models()                                                    # same day: nothing new
        self.assertEqual(feed_text().count('pack-51-q'), 1)
        with mock.patch('gumroad_autolist.local_day', return_value='2026-12-17'):
            self.models()
        text = feed_text()
        self.assertIn('Track each cost on the day you pay it', text)
        self.assertIn('Keep your weekly costs in one place', text)           # a released Pin text never changes
        root = ET.fromstring((site / 'pins' / (pinterest_rss.feeds(self.db)[0]['slug'] + '.xml')).read_text())
        for item in root.iter('item'):
            self.assertTrue(item.findtext('link').startswith(listed_site.selltest_site.base_url(self.db)))
            self.assertIsNotNone(item.find('enclosure'))
        self.assertEqual(pin_queue.counts(self.db, self.texts), (3, 3))

    def test_daily_cap_across_products(self):
        models = [{'pack_id': n, 'folder': 'x'} for n in range(1, 9)]
        with mock.patch.object(pin_queue, 'checked_pairs', return_value=[('T', 'D'), ('T2', 'D')]), \
                mock.patch.object(pin_queue, 'facts_for', return_value={}):
            out = pin_queue.release(models, self.db, NOW)
        self.assertEqual(sum(len(v) for v in out.values()), pin_queue.DAILY_MAX)

    def test_unreadable_pack_files_mean_no_text(self):
        self.assertEqual(pin_queue.checked_pairs(51, None), [])
        self.assertIsNone(pin_queue.facts_for({'folder': '../etc'}, self.products))


if __name__ == '__main__':
    unittest.main()
