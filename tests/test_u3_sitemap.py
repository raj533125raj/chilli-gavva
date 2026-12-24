"""U3-E-1: 200 pages: a sitemap with pictures and true days, and every new or changed page goes to IndexNow once."""
import json
import re
import xml.etree.ElementTree as ET
from unittest.mock import patch

import gumroad_autolist as auto
import public_catalog
import selltest_site
import site_finish
import site_seo
from tests.test_q3_indexnow import NOW, FakeIndexNow
from tests.test_t4_a_extras import BASE, MODELS, Site

NS = '{' + site_finish.NS + '}'
IMAGE = '{' + site_finish.IMAGE_NS + '}'


class Big(Site):
    def make(self, day, changed=()):
        urls = []
        for n in range(200):
            words = f'<p>Page number {n}' + (' with new words' if n in changed else '') + '</p>'
            folder = self.site / f'page-{n}'
            folder.mkdir(exist_ok=True)
            (folder / 'p.png').write_bytes(b'png')
            url = f'{BASE}/page-{n}/'
            (folder / 'index.html').write_text(public_catalog.page(f'Page {n}', f'About page {n}', url, words, url + 'p.png', base=BASE, db_path=self.db))
            urls.append(url)
        site_seo.write_root_files(self.site, self.db)
        public_catalog.render(self.site, MODELS, self.db, urls)
        site_finish.finish(self.site, BASE, self.db, day)

    def days(self):
        return {e.findtext(NS + 'loc'): e.findtext(NS + 'lastmod') for e in ET.parse(self.site / 'sitemap.xml').getroot()}

    def publish(self, status=200, live=True):
        server = FakeIndexNow(status)
        with patch('site_seo.due', return_value=(True, 'test')):
            site_seo.request(self.db, NOW)
        state = site_seo.indexnow_after_publish(self.site, self.db, server)
        site_seo.record_result('live' if live else 'failed', db_path=self.db, now=NOW)
        return state[0], [u for r in server.requests for u in json.loads(r.data)['urlList']]

    def test_200_pages(self):
        self.make('2026-12-26')
        rows = ET.parse(self.site / 'sitemap.xml').getroot()
        pages = [e for e in rows if '/page-' in e.findtext(NS + 'loc')]
        self.assertEqual(len(pages), 200)
        for e in pages:
            self.assertEqual(e.find(IMAGE + 'image').findtext(IMAGE + 'loc'), e.findtext(NS + 'loc') + 'p.png')
        self.make('2027-01-02', changed={3, 7})
        days = self.days()
        self.assertEqual({u for u, d in days.items() if '/page-' in u and d == '2027-01-02'}, {f'{BASE}/page-3/', f'{BASE}/page-7/'})

        self.assertEqual(self.publish(), ('off', []))                    # the owner's switch is off: nothing is sent, nothing ticked
        self.assertGreaterEqual(len(site_seo.never_sent(self.db)), 200)
        site_seo.set_indexnow(True, self.db)
        state, sent = self.publish(live=False)
        self.assertEqual((state, len(sent) >= 200), ('sent', True))
        self.assertGreaterEqual(len(site_seo.never_sent(self.db)), 200)   # a failed publish ticks nothing
        self.assertIn('pages inka cheppaledu', site_seo.indexnow_status_line(self.db))
        _state, sent = self.publish()
        self.assertEqual(set(sent), set(days))
        self.assertEqual(site_seo.never_sent(self.db), [])
        self.assertEqual(self.publish(), ('skipped', []))                # nothing new: no call
        self.make('2027-01-03', changed={3, 7, 9})
        self.assertEqual(self.publish(), ('sent', [f'{BASE}/page-9/']))   # once, and only the changed page

    def test_a_new_colour_is_no_new_content(self):
        self.make('2026-12-26')
        site_seo.set_indexnow(True, self.db)
        self.publish()
        page = self.site / 'page-1' / 'index.html'
        page.write_text(re.sub(r'</style>', 'p{color:red}</style>', page.read_text(), count=1))
        site_finish.sitemap(self.site, BASE, self.db, '2027-01-09')
        self.assertEqual(site_seo.unsent_pages(self.db), {})
        self.assertEqual(auto.get(site_finish.DATES_KEY, {}, self.db)['page-1/'][1], '2026-12-26')


if __name__ == '__main__':
    import unittest
    unittest.main()
