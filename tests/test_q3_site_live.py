"""Q3-A-1: site live proof — when the website deploys the launch check runs, the LIVE sitemap.xml + robots.txt are
valid, every product page answers 200, and /site status shows ONE launch line. Fake site only (no network)."""
import datetime as dt
from unittest.mock import patch

import gumroad_autolist as auto
import site_health
import site_launch_check as lc
from tests.test_cxcd_listing import ReadyPacksFixture

NOW = dt.datetime(2026, 12, 17, 7, tzinfo=dt.timezone.utc)


class FakePagesSite(ReadyPacksFixture):
    def setUp(self):
        super().setUp()
        import listed_site
        import tg_listed
        for aid in (51, 52):
            tg_listed.set_listed(aid, f'https://example.gumroad.com/l/p{aid}', self.db, NOW)
        self.site = self.products / 'listed-site'
        listed_site.build(self.db, self.site, self.products)
        self.base = listed_site.selltest_site.base_url(self.db)
        self.override = {}
        self.calls = []

    def fetch(self, url):
        """Serve the prepared site like GitHub Pages; tests can override one URL."""
        self.calls.append(url)
        if url in self.override:
            return self.override[url]
        if url.startswith('https://example.gumroad.com/'):
            return 200, '<html>product</html>'
        rel = url[len(self.base) + 1:]
        path = self.site / rel / 'index.html' if (rel == '' or rel.endswith('/')) else self.site / rel
        return (200, path.read_text()) if path.is_file() else (404, 'Site not found')

    def test_deploy_runs_launch_check_with_sitemap_robots_and_product_pages(self):
        auto.put('site_publish_result', {'state': 'live', 'ts': '2026-12-17T06:00:00Z', 'day': '2026-12-17'}, self.db)
        with patch('selltest.products_root', return_value=self.products):
            row = site_health.run(self.db, NOW, fetch=self.fetch)
        self.assertEqual(row['state'], 'live')
        saved = lc.saved(self.db)
        self.assertTrue(saved.get('ok'), saved)
        self.assertEqual(saved['seo'], [])
        self.assertIn(self.base + '/robots.txt', self.calls)
        self.assertIn(self.base + '/sitemap.xml', self.calls)
        self.assertGreaterEqual(saved['product_pages'], 2)
        self.assertEqual(saved['product_pages_ok'], saved['product_pages'])
        for url in (self.base + '/listed-51/', self.base + '/listed-52/'):
            self.assertIn(url, self.calls)
        launch = [line for line in site_health.status_lines(self.db) if line.startswith('Launch check')]
        self.assertEqual(len(launch), 1)
        self.assertIn('sitemap + robots OK', launch[0])
        self.assertIn('product pages', launch[0])

    def test_site_status_command_reaches_the_launch_line(self):
        import telegram_inbox
        auto.put('site_publish_result', {'state': 'live', 'ts': '2026-12-17T06:00:00Z', 'day': '2026-12-17'}, self.db)
        with patch('selltest.products_root', return_value=self.products):
            site_health.run(self.db, NOW, fetch=self.fetch)
        with patch.dict('os.environ', {'TELEGRAM_CHAT_ID': ''}):
            handled, reply = telegram_inbox.call_plugins('/site status', 'TOKEN', int('1234' '5678'), db_path=self.db,
                                                         now=NOW)
        self.assertTrue(handled)
        text = (reply or {}).get('text', '')
        self.assertIn('Launch check', text)

    def test_bad_robots_and_broken_sitemap_are_reported(self):
        self.override[self.base + '/robots.txt'] = (200, 'User-agent: *\nDisallow: /\n')
        row = lc.run(self.db, self.fetch, self.site, NOW)
        self.assertFalse(row['ok'])
        self.assertIn('robots.txt: no Sitemap line', row['seo'])
        self.assertIn('robots.txt blocks the whole site', row['seo'])
        self.assertIn('❌', lc.status_line(self.db))
        self.override = {self.base + '/sitemap.xml': (200, '<urlset><url>broken')}
        self.assertIn('sitemap.xml is not valid XML', lc.run(self.db, self.fetch, self.site, NOW)['seo'])
        self.override = {self.base + '/sitemap.xml': (404, 'Site not found')}
        self.assertIn('sitemap.xml not 200 (404)', lc.run(self.db, self.fetch, self.site, NOW)['seo'])
        outside = ('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                   '<url><loc>https://elsewhere.example.com/x/</loc></url></urlset>')
        self.override = {self.base + '/sitemap.xml': (200, outside)}
        self.assertIn('sitemap.xml has a link outside the site', lc.run(self.db, self.fetch, self.site, NOW)['seo'])

    def test_a_product_page_that_is_not_200_fails_the_check(self):
        self.override[self.base + '/listed-52/'] = (404, 'Site not found')
        row = lc.run(self.db, self.fetch, self.site, NOW)
        self.assertFalse(row['ok'])
        self.assertLess(row['product_pages_ok'], row['product_pages'])
        self.assertTrue(any('/listed-52/' in u for u in row['pages_bad']))


class Offline(ReadyPacksFixture):
    def test_product_pages_picks_listed_and_sample_pages_only(self):
        urls = ['https://x.example/', 'https://x.example/listed-5/', 'https://x.example/sample-9/',
                'https://x.example/blog/a/', 'https://x.example/privacy/']
        self.assertEqual(lc.product_pages(urls), ['https://x.example/listed-5/', 'https://x.example/sample-9/'])

    def test_no_answer_is_a_problem_not_a_crash(self):
        def down(url):
            raise OSError('timeout')
        problems = lc.seo_files_live('https://x.example', down)
        self.assertIn('robots.txt not 200 (no answer)', problems)
        self.assertIn('sitemap.xml not 200 (no answer)', problems)
