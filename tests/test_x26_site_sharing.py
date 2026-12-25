"""Built and fake-live product pages keep approved artwork and complete discovery metadata."""
import re
import unittest
import xml.etree.ElementTree as ET
import tests.test_p3_launch_check as p3_launch_check_tests
from tests.test_p3_launch_check import NOW
import site_launch_check as check
import site_sharing as sharing


class Sharing(unittest.TestCase):
    def setUp(self):
        fixture = p3_launch_check_tests.LiveSite()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.site, self.base, self.db = fixture.site, fixture.base, fixture.db
        self.fetch = fixture.fetch

    def test_approved_cover_tags_sitemap_dates_and_friendly_404(self):
        for folder in self.site.glob('listed-*'):
            url = self.base+'/'+folder.name+'/'
            self.assertEqual(sharing.page_problems(url, (folder/'index.html').read_text()), [])
        self.assertTrue((self.site/'404.html').is_file())
        self.assertIn('Browse the store', (self.site/'404.html').read_text())
        self.assertIn('https://example.gumroad.com/', (self.site/'404.html').read_text())
        root = ET.parse(self.site/'sitemap.xml').getroot()
        self.assertEqual(sharing.sitemap_problems(root), [])
        for row in root.findall(sharing.NS+'url'):
            if '/listed-' in row.findtext(sharing.NS+'loc'):
                self.assertTrue(row.findtext(sharing.NS+'lastmod'))
        self.assertEqual(sharing.local_problems(self.site, self.base), [])

    def test_missing_share_tag_404_or_product_sitemap_row_is_caught(self):
        page = self.site/'listed-51'/'index.html'
        page.write_text(re.sub(r'<meta name="twitter:image"[^>]*>', '', page.read_text()))
        (self.site/'404.html').unlink()
        root = ET.parse(self.site/'sitemap.xml').getroot()
        for row in list(root):
            if '/listed-52/' in row.findtext(sharing.NS+'loc'):
                root.remove(row)
        ET.ElementTree(root).write(self.site/'sitemap.xml', encoding='utf-8')
        row = check.run(self.db, self.fetch, self.site, NOW)
        self.assertFalse(row['ok'])
        text = '\n'.join(row['seo'])
        self.assertIn('twitter:image', text)
        self.assertIn('404.html missing', text)
        self.assertIn('product missing from sitemap', text)

    def test_fake_live_stripped_tag_and_lastmod_are_caught(self):
        def live(url):
            if url.endswith('/404.html'):
                return 404, 'missing'
            code, body = self.fetch(url)
            if '/listed-' in url:
                body = re.sub(r'<meta property="og:image"[^>]*>', '', body)
            if url.endswith('/sitemap.xml'):
                body = re.sub(r'<lastmod>[^<]+</lastmod>', '', body)
            return code, body
        row = check.run(self.db, live, self.site, NOW)
        self.assertFalse(row['ok'])
        self.assertTrue(any('og:image' in line for line in row['seo']))
        self.assertTrue(any('lastmod' in line for line in row['seo']))
        self.assertIn('404.html unavailable or store link missing', row['seo'])
