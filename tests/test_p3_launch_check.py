"""P3-C-1: launch-day check — all sitemap pages + product links answer 200, required pages, phone layout,
Cowork text status; runs from site_health when the site turns live; one line in /site status."""
import datetime as dt
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock
from unittest.mock import patch

import gumroad_autolist as auto
import site_health
import site_launch_check as lc
from tests.test_cxcd_listing import ReadyPacksFixture

NOW = dt.datetime(2026, 12, 16, 7, tzinfo=dt.timezone.utc)


class LiveSite(ReadyPacksFixture):
    WHOLE_SITE = True         # every page of the site is looked at here

    def setUp(self):
        super().setUp()
        import listed_site
        import tg_listed
        for aid in (51, 52):
            tg_listed.set_listed(aid, f'https://example.gumroad.com/l/p{aid}', self.db, NOW)
        self.site = self.products / 'listed-site'
        listed_site.build(self.db, self.site, self.products)
        self.base = listed_site.selltest_site.base_url(self.db)
        self.gone = set()
        self.calls = []

    def fetch(self, url):
        """Serve the prepared site like GitHub Pages would; Gumroad links answer 200 unless marked gone."""
        self.calls.append(url)
        if url in self.gone:
            return 404, 'Page not found'
        if url.startswith('https://example.gumroad.com/'):
            return 200, '<html>product</html>'
        rel = url[len(self.base) + 1:]
        path = self.site / rel / 'index.html' if (rel == '' or rel.endswith('/')) else self.site / rel
        return (200, path.read_text()) if path.is_file() else (404, 'Site not found')

    def test_real_build_passes_every_launch_check(self):
        # The robot itself opens the first MAX_PAGES pages a day; here every page of the site is opened.
        with mock.patch.object(lc, 'MAX_PAGES', 10 ** 6):
            row = lc.run(self.db, self.fetch, self.site, NOW)
        self.assertEqual(row['pages_bad'], [])
        self.assertEqual(row['products_broken'], [])
        self.assertEqual(row['mobile'], [], row['mobile'])
        self.assertEqual(row['missing'], [])
        self.assertTrue(row['ok'])
        import site_seo
        pages = site_seo.sitemap_urls(self.site)
        opened, days = {u for u in pages if u in self.calls}, 1
        self.assertLessEqual(len(opened), lc.MAX_PAGES)
        while set(pages) - opened and days < 15:                                  # every sitemap page is opened within a few days
            opened |= set(lc.todays_pages(pages, NOW.date() + dt.timedelta(days=days)))
            days += 1
        self.assertEqual(set(pages) - opened, set())
        self.assertLessEqual(days, 14)
        self.assertTrue(any(c.startswith('https://example.gumroad.com/l/p51') for c in self.calls))
        self.assertIn('✅', lc.status_line(self.db))

    def test_404_page_broken_store_link_and_missing_privacy_are_reported(self):
        import shutil
        shutil.rmtree(self.site / 'privacy')
        self.gone.add('https://example.gumroad.com/l/p52')
        row = lc.run(self.db, self.fetch, self.site, NOW)
        self.assertFalse(row['ok'])
        self.assertIn('privacy/index.html', row['missing'])
        self.assertTrue(any('/privacy/' in u and '404' in u for u in row['pages_bad']), row['pages_bad'])
        self.assertEqual(row['products_broken'], ['https://example.gumroad.com/l/p52'])
        lines = lc.card_lines(self.db)
        self.assertLessEqual(len(lines), 5)
        self.assertIn('❌', lines[0])
        self.assertTrue(any('Store link broken' in line for line in lines))

    def test_site_health_runs_it_the_day_the_site_turns_live_and_status_shows_it(self):
        auto.put('site_publish_result', {'state': 'live', 'ts': '2026-12-16T06:00:00Z', 'day': '2026-12-16'}, self.db)
        with patch('selltest.products_root', return_value=self.products):
            row = site_health.run(self.db, NOW, fetch=self.fetch)
        self.assertEqual(row['state'], 'live')
        self.assertTrue(lc.saved(self.db).get('ok'), lc.saved(self.db))
        self.assertTrue(any(line.startswith('Launch check') for line in site_health.status_lines(self.db)))


class Offline(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.site = Path(temp.name)

    def page(self, name, head, body='<p>x</p>'):
        path = self.site / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('<!doctype html><html><head>' + head + '</head><body>' + body + '</body></html>')

    def test_phone_layout_problems(self):
        good = '<meta name="viewport" content="width=device-width,initial-scale=1"><style>img{max-width:100%}</style>'
        self.page('index.html', good, '<img src="a.png" alt="a">')
        self.assertEqual(lc.mobile_problems(self.site), [])
        self.page('a/index.html', '<style>main{width:900px}</style>')
        self.page('b/index.html', good.replace('max-width:100%', 'max-width:none'), '<img src="a.png" alt="a">')
        self.page('c/index.html', good + '<style>.button{height:24px}</style>')
        self.page('d/index.html', good + '<style>@media (min-width: 640px){.g{display:grid}}.g img{width:100%}</style>')
        problems = '\n'.join(lc.mobile_problems(self.site))
        self.assertNotIn('d/index.html', problems)                              # breakpoint, not a width
        self.assertIn('a/index.html: no phone viewport', problems)
        self.assertIn('a/index.html: fixed width 900px', problems)
        self.assertIn('b/index.html: images cannot shrink', problems)
        self.assertIn('c/index.html: button too small', problems)

    def test_cowork_text_held_back_sections_are_named(self):
        path = self.site / 'site_launch.json'
        path.write_text(json.dumps({'home': {'title': 'T', 'paragraphs': ['P']}}))
        self.assertEqual(lc.cowork_text(path), {'used': ['home'], 'held': ['about', 'privacy', 'contact', 'faq']})

    def test_timeout_on_store_link_is_unknown_not_broken(self):
        def fetch(url):
            if 'gumroad' in url:
                raise OSError('timeout')
            return 200, '<a href="https://x.gumroad.com/l/abc">buy</a>'
        ok, bad, broken = lc.live_check(['https://o.github.io/s/'], fetch)
        self.assertEqual((len(ok), bad, broken), (1, [], []))


if __name__ == '__main__':
    unittest.main()
