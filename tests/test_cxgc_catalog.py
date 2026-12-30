"""Public discovery pages contain only LISTED products and approved image assets."""
from pathlib import Path
import os
import unittest
import xml.etree.ElementTree as ET
from unittest.mock import patch
import listed_site
import selltest_site
import site_builder
import tg_listed
from tests.test_cxcd_listing import ReadyPacksFixture


class Catalog(ReadyPacksFixture):
    WHOLE_SITE = True         # every page of the site is looked at here

    def test_home_niches_sitemap_meta_and_unlisting(self):
        site = self.products / 'public'
        tg_listed.set_listed(51, 'https://gumroad.com/l/budget-pack', self.db, self.ctx['now'])
        with patch.dict(os.environ, GITHUB_ACTOR='github-actions[bot]'):
            self.assertEqual(site_builder.build(self.db, site, self.products), ['listed-51'])
        home = (site / 'index.html').read_text()
        self.assertIn('cover.png', home)
        self.assertIn('View on Gumroad', home)
        self.assertIn('https://gumroad.com/l/budget-pack', home)
        self.assertNotIn('listed-52', home)
        self.assertTrue(list(site.glob('niche-*/index.html')))
        page = (site / 'listed-51/index.html').read_text()
        for token in ('rel="canonical"', 'property="og:image"', 'property="og:type" content="product"',
                      'product:retailer_item_id', 'application/ld+json', 'name="viewport"'):
            self.assertIn(token, page)
        urls = [n.text for n in ET.parse(site / 'sitemap.xml').iter() if n.tag.endswith('loc')]
        self.assertIn(selltest_site.base_url(self.db) + '/', urls)
        self.assertIn(selltest_site.base_url(self.db) + '/listed-51/', urls)
        self.assertFalse(any('-52/' in url for url in urls))   # pack 52 (T4: not the page 52-week-savings-chart)
        self.assertIn('sitemap.xml', (site / 'robots.txt').read_text())
        free_files = {p.read_bytes() for end in ('xlsx', 'docx')
                      for p in (Path(__file__).resolve().parents[1] / 'site_assets').rglob('*.' + end)}
        for path in site.rglob('*'):
            if path.is_file():
                self.assertIn(path.suffix, ('.html', '.xml', '.txt', '.png', '.jpg', '.pdf', '.json', '.zip', '.xlsx', '.docx'))   # T4: free tools and printables
                if path.suffix in ('.xlsx', '.docx'):     # V2: only the public free files, byte for byte, never a product
                    self.assertIn(path.read_bytes(), free_files)
                if path.suffix == '.zip':      # U3: only the free January kit, never a product
                    self.assertEqual(path.parent.name, 'january-kit')
                self.assertNotIn(path.name, ('product.zip', 'agent_data.db', 'products.version'))
                if path.suffix not in ('.png', '.jpg', '.pdf', '.zip', '.xlsx', '.docx'):
                    text = path.read_text()
                    selltest_site.public_check(text)
                    self.assertNotIn(str(self.products), text)
                    self.assertNotIn('exported_content/', text)
        tg_listed.set_listed(52, 'https://gumroad.com/l/resume-pack', self.db, self.ctx['now'])
        self.assertEqual(set(listed_site.build(self.db, site, self.products)), {'listed-51', 'listed-52'})
        self.assertIn('listed-52', (site / 'index.html').read_text())
        tg_listed.remove_listed(51, self.db)
        listed_site.build(self.db, site, self.products)
        self.assertFalse((site / 'listed-51').exists())
        self.assertNotIn('listed-51', (site / 'sitemap.xml').read_text())

    def test_robot_catalog_cannot_keep_stale_private_articles(self):
        site = self.products / 'public'
        stale = site / 'private-article';stale.mkdir(parents=True)
        (stale / 'index.html').write_text('Private draft text')
        with patch.dict(os.environ, GITHUB_ACTOR='github-actions[bot]'):
            self.assertEqual(site_builder.build(self.db, site, self.products), [])
        self.assertFalse(stale.exists())
        self.assertTrue((site / 'sitemap.xml').is_file())
