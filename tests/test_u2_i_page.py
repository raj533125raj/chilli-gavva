"""U2-I: the "Made for you" page is there only with the owner's link, shows our samples, and promises nothing."""
import re
import unittest

import custom_page
import gumroad_autolist as auto
import order_words
from tests.test_t4_a_extras import BASE, Site

LINK = 'https://example.com/me?a=1&b=2'


class Page(Site):
    def test_no_link_no_page(self):
        self.assertNotIn(f'{BASE}/made-for-you/', self.build())
        self.assertFalse((self.site / 'made-for-you').exists())

    def test_page_with_link_and_gone_again(self):
        import site_seo
        auto.put('order_link', LINK, self.db)
        self.assertIn(f'{BASE}/made-for-you/', self.build())
        text = (self.site / 'made-for-you' / 'index.html').read_text()
        main = text[text.index('<main>'):text.index('</main>')]
        self.assertEqual(main.count('href="https://example.com/me?a=1&amp;b=2"'), 2)
        self.assertEqual(len(re.findall(r'<ol>.*?</ol>', main)[0].split('<li>')) - 1, 4)
        for picture in re.findall(r'<img src="([^"]+)"', main):
            self.assertTrue((self.site / picture[len(BASE) + 1:]).is_file(), picture)
        self.assertEqual(main.count('<img '), 3)
        self.assertIn('invented clients', main)
        self.assertIn('made with AI help', main)
        self.assertIsNone(order_words.BANNED.search(re.sub('<[^>]+>', ' ', main)))
        self.assertNotRegex(main, r'[$€£₹]\s?\d')
        self.assertEqual([p for p in site_seo.check_site(self.site, BASE) if 'made-for-you' in p], [])
        self.assertIn(f'{BASE}/made-for-you/', site_seo.sitemap_urls(self.site))
        auto.put('order_link', '', self.db)
        self.build()
        self.assertFalse((self.site / 'made-for-you').exists())

    def test_commission_text(self):
        whole = ' '.join(t for _h, t in custom_page.COMMISSION)
        self.assertIsNone(order_words.BANNED.search(whole))
        self.assertNotRegex(whole, r'[$€£₹]|\d+ ?%')
        self.assertIn('made with AI help', whole)
        saved = (custom_page.gig_pages.FOLDER / 'COPY-GUMROAD.html').read_text()
        self.assertEqual(saved, custom_page.commission_page())
        self.assertEqual(saved.count('<button '), len(custom_page.COMMISSION))


if __name__ == '__main__':
    unittest.main()
