"""Q3-E-1: internal links — every published article links its product page(s) and each of those product pages
links back to the article; the site check (site_seo.check_site, run by publish.yml) catches a missing back-link and
a broken article link."""
import datetime as dt
from pathlib import Path
import re
import shutil
import tempfile
import unittest
from unittest import mock

import guardrails
import mockups
import site_articles
import site_seo
from tests.test_cxcd_listing import ReadyPacksFixture

ROOT = Path(__file__).resolve().parents[1]
NOW = dt.datetime(2026, 12, 17, 7, tzinfo=dt.timezone.utc)
ARTICLES = ('how-to-write-a-one-page-debt-plan-in-january',               # pack-12 only
            'how-to-review-your-debt-plan-after-the-first-quarter',       # pack-12 + pack-32
            'how-to-start-a-weekly-money-check-habit-in-january')         # pack-32 only


class Offline(unittest.TestCase):
    def test_guides_block_is_escaped_sorted_and_capped(self):
        items = [('https://x.example/blog/b/', 'B <guide>'), ('https://x.example/blog/a/', 'A guide')] + [
            ('https://x.example/blog/z%d/' % n, 'Z %d' % n) for n in range(6)]
        block = site_articles.guides_html(items)
        self.assertEqual(block.count('<li>'), 5)
        self.assertLess(block.index('A guide'), block.index('B &lt;guide&gt;'))

    def test_add_guide_links_is_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            page = Path(tmp) / 'listed-7' / 'index.html'
            page.parent.mkdir()
            page.write_text('<!doctype html><html><body><p>Pack</p></body></html>')
            links = {7: [('https://x.example/blog/a/', 'A guide')], 8: [('https://x.example/blog/b/', 'B')]}
            self.assertEqual(site_articles.add_guide_links(tmp, links), ['listed-7'])   # no page 8: skipped
            site_articles.add_guide_links(tmp, links)
            self.assertEqual(page.read_text().count('class="guides"'), 1)


@unittest.skipUnless(mockups.available(), 'Pillow and Poppler required')
class BothWays(ReadyPacksFixture):
    def setUp(self):
        super().setUp()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        folder = Path(tmp.name) / 'articles'
        folder.mkdir()
        for slug in ARTICLES:
            shutil.copy(ROOT / 'site_articles' / (slug + '.md'), folder / (slug + '.md'))
        self.enterContext(mock.patch.object(site_articles, 'ARTICLES_DIR', folder))
        import tg_listed
        tg_listed.set_listed(51, 'https://example.gumroad.com/l/pack-12', self.db, NOW)
        tg_listed.set_listed(52, 'https://example.gumroad.com/l/pack-32', self.db, NOW)
        for aid in site_articles.queue(self.db, NOW):
            guardrails.decide(aid, True, self.db)
        import listed_site
        self.site = self.products / 'public'
        listed_site.build(self.db, self.site, self.products)
        self.base = listed_site.selltest_site.base_url(self.db)

    def test_every_article_and_product_page_link_both_ways(self):
        built = sorted(p.parent.name for p in (self.site / 'blog').glob('*/index.html') if p.parent.name in ARTICLES)
        self.assertEqual(built, sorted(ARTICLES))
        pairs = 0
        for slug in built:
            article = (self.site / 'blog' / slug / 'index.html').read_text()
            for pack in set(re.findall(r'href="' + re.escape(self.base) + r'/(listed-\d+)/"', article)):
                product = (self.site / pack / 'index.html').read_text()
                self.assertIn('href="' + self.base + '/blog/' + slug + '/"', product, (slug, pack))
                pairs += 1
        self.assertGreaterEqual(pairs, 4)                       # 1 + 2 + 1 article->product links, all returned
        self.assertIn('Guides that use this pack', (self.site / 'listed-52' / 'index.html').read_text())
        self.assertEqual(site_seo.check_site(self.site, self.base), [])

    def test_site_check_catches_a_missing_back_link_and_a_broken_article_link(self):
        product = self.site / 'listed-51' / 'index.html'
        text = product.read_text()
        product.write_text(re.sub(r'<section class="guides">.*?</section>', '', text, flags=re.S))
        problems = site_seo.check_site(self.site, self.base)
        self.assertTrue(any(p.startswith('listed-51/index.html: no link back to blog/') for p in problems), problems)
        product.write_text(text)
        shutil.rmtree(self.site / 'blog' / ARTICLES[0])
        problems = site_seo.check_site(self.site, self.base)
        self.assertTrue(any('broken link' in p and ARTICLES[0] in p for p in problems), problems)


if __name__ == '__main__':
    unittest.main()
