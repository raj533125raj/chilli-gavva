"""T4-A: the extra pages plug: free tools are built, linked from the home page, in the sitemap, and survive the
robot's clean-up of the published folder."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import gumroad_autolist as auto
import site_extras
import test_cache
import site_seo

BASE = 'https://shop.example.com/site'


def model(number, title, fmt='sheets', **more):
    url = f'{BASE}/listed-{number}/'
    return dict(dict(pack_id=number, title=title, format=fmt, url=url, sample=False, folder=f'p{number}', tags=['planner'],
                     files=['README.md', 'LICENSE.txt', 'file.xlsx'], images=['cover.png'], faq=[('How do I start?', 'Unzip it.')],
                     description='A simple workbook with 3 tabs. It keeps your records in one place. Personal use only.',
                     link=f'https://example.gumroad.com/l/p{number}?utm_source=site'), **more)


MODELS = [model(1, 'Family Budget Spreadsheet'), model(2, 'Debt Payoff Tracker'), model(3, 'Freelance Invoice Tracker'),
          model(4, 'Resume and Job Tracker', 'resume'), model(5, 'Study Planner Printable', 'study_planner'),
          model(6, '2027 Dated Planner', 'dated_planner')]


class Site(unittest.TestCase):
    """A small site folder with a finished home page and product folders (no builders, fast)."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.db, self.site, self.products = str(self.root / 'robot.db'), self.root / 'site', self.root / 'products'
        self.products.mkdir()
        self.enterContext(patch('selltest_site.base_url', lambda db=None: BASE))
        self.enterContext(test_cache.free_planners())        # the 54 free planner files are drawn once per test run, then copied
        self.enterContext(test_cache.pages_read_once())
        self.fresh()

    def fresh(self):
        import public_catalog
        import site_trust
        self.site.mkdir(exist_ok=True)
        site_trust.build(self.site, self.db)
        for m in MODELS:
            folder = self.site / f"listed-{m['pack_id']}"
            folder.mkdir(exist_ok=True)
            (folder / 'cover.png').write_bytes(b'png')
            (folder / 'index.html').write_text(public_catalog.page(m['title'], 'About ' + m['title'], m['url'], '<p>x</p>',
                                                                   base=BASE, db_path=self.db))

    def build(self):
        import public_catalog
        urls = site_extras.build(self.site, MODELS, BASE, self.db, self.products)
        import site_trust
        public_catalog.render(self.site, MODELS, self.db, urls + site_trust.urls(BASE))
        site_extras.after_render(self.site, MODELS, BASE, self.db, self.products)
        return urls


class Plug(Site):
    def test_tools_are_on_the_site_the_home_page_and_the_sitemap(self):
        urls = self.build()
        home = (self.site / 'index.html').read_text()
        for slug in ('freelance-hourly-rate', 'budget-50-30-20', 'invoice-late-fee', 'study-hours-planner'):
            url = f'{BASE}/tools/{slug}/'
            self.assertIn(url, urls)
            self.assertTrue((self.site / 'tools' / slug / 'index.html').is_file())
            self.assertIn('href="' + url + '"', home)
            self.assertIn(url, site_seo.sitemap_urls(self.site))
        self.assertIn(BASE + '/tools/', urls)
        problems = [p for p in site_seo.check_site(self.site, BASE) if 'listed-' not in p and 'niche-' not in p]
        self.assertEqual(problems, [])

    def test_the_robot_clean_up_keeps_the_extra_pages(self):
        import listed_site
        import site_builder

        def fake(db, site, products):
            self.build()
            return []
        with patch.dict(os.environ, GITHUB_ACTOR='github-actions[bot]'), patch.object(listed_site, 'build', fake):
            (self.site / 'old-page').mkdir()
            site_builder.build(self.db, str(self.site), str(self.products))
        self.assertTrue((self.site / 'tools' / 'index.html').is_file())
        self.assertFalse((self.site / 'old-page').exists())

    def test_a_broken_page_is_left_out_with_its_reason_and_the_rest_goes_out(self):
        import free_tools
        good = free_tools.TOOLS
        bad = dict(good[0], slug='bad-tool', title='Bad tool', about='It costs ' + '$' + '5 today.')
        with patch.object(free_tools, 'TOOLS', good + [bad]):
            with self.assertLogs('site_extras', 'WARNING'):
                self.build()
        self.assertFalse((self.site / 'tools' / 'bad-tool').exists())
        self.assertTrue((self.site / 'tools' / good[0]['slug'] / 'index.html').is_file())
        self.assertNotIn('bad-tool', (self.site / 'tools' / 'index.html').read_text())
        self.assertIn('money', auto.get(site_extras.LEFT_OUT_KEY, {}, self.db)['tools/bad-tool'])

    def test_share_items_for_the_other_jobs(self):
        self.build()
        rows = json.loads((self.products / 'share_items.json').read_text())
        self.assertTrue(rows)
        for row in rows:
            self.assertTrue(row['title'] and row['line'] and row['link'].startswith(BASE + '/'))


if __name__ == '__main__':
    unittest.main()
