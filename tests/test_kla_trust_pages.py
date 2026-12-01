"""KLA-1/2: trust pages on the public site with footer links."""
import os
import unittest
from pathlib import Path
from unittest import mock
import tempfile

try:
    from PIL import Image
except ImportError:
    Image = None

import guardrails
import listed_site
import site_builder
import site_trust
import tg_listed
from tests.test_cxcd_listing import ReadyPacksFixture, NOW


@unittest.skipUnless(Image is not None, 'Pillow required')
class TrustPagesTests(ReadyPacksFixture):
    def setUp(self):
        super().setUp()
        tg_listed.set_listed(51, 'https://example.gumroad.com/l/real-pack', self.db, NOW)
        self.site = self.products / 'public-site'

    def _build(self):
        return listed_site.build(self.db, self.site, self.products)

    def test_trust_pages_written_with_footer_links(self):
        self._build()
        for slug in site_trust.PAGES:
            page = self.site / slug / 'index.html'
            self.assertTrue(page.is_file(), slug)
            text = page.read_text(encoding='utf-8')
            self.assertIn('<title>', text)
            for other in site_trust.PAGES:
                self.assertIn(f'/{other}/', text)
            self.assertNotRegex(text, r'[\w.+-]+@[\w-]+\.[\w.-]+')
            self.assertNotRegex(text, r'\$\d|USD\s*\d|\d+\s*USD|₹|€|£')
        contact = (self.site / 'contact' / 'index.html').read_text(encoding='utf-8')
        self.assertIn('https://example.gumroad.com/', contact)
        self.assertNotIn('name@example.com', contact.lower())

    def test_product_and_catalog_pages_have_footer_links(self):
        self._build()
        for name in ('index.html', 'listed-51/index.html'):
            text = (self.site / name).read_text(encoding='utf-8')
            self.assertIn('class="trust-links"', text)
            for slug in site_trust.PAGES:
                self.assertIn('/' + slug + '/', text)

    def test_site_builder_articles_get_footer_links(self):
        with guardrails.connect(self.db) as conn:
            conn.execute("INSERT INTO approvals(id,kind,title,payload,status) VALUES(77,'public_draft','My article','# Hello\n\nBody','approved')")
        site = self.products / 'article-site'
        site_builder.build(self.db, site, self.products)
        article = next(site.glob('77-*/index.html'))
        text = article.read_text(encoding='utf-8')
        self.assertIn('/licence/', text)
        self.assertIn('/contact/', text)
        self.assertNotRegex(text, r'[\w.+-]+@[\w-]+\.[\w.-]+')

    def test_sitemap_includes_trust_pages(self):
        self._build()
        sitemap = (self.site / 'sitemap.xml').read_text(encoding='utf-8')
        for slug in site_trust.PAGES:
            self.assertIn('/' + slug + '/', sitemap)

    def test_contact_falls_back_without_listed_link(self):
        with tempfile.TemporaryDirectory() as td:
            site = Path(td) / 'site'
            site.mkdir()
            with mock.patch('tg_listed.all_listed', return_value=[]):
                site_trust.build(site, self.db)
            contact = (site / 'contact' / 'index.html').read_text(encoding='utf-8')
            self.assertNotRegex(contact, r'[\w.+-]+@[\w-]+\.[\w.-]+')
            self.assertIn('store profile', contact.lower())


if __name__ == '__main__':
    unittest.main()
