"""P3-B-1: product pages carry Product + BreadcrumbList + FAQPage JSON-LD (no price), canonical, og:image;
the offline site check catches a page that lost any of them."""
import datetime as dt
import json
import re
import unittest

import site_seo
from tests.test_cxcd_listing import ReadyPacksFixture

NOW = dt.datetime(2026, 12, 16, 7, tzinfo=dt.timezone.utc)


def jsonld(text):
    return {d.get('@type'): d for d in (json.loads(b) for b in
            re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, re.S))}


class ProductPageSeo(ReadyPacksFixture):
    def build(self):
        import listed_site
        import tg_listed
        for aid in (51, 52):
            tg_listed.set_listed(aid, f'https://example.gumroad.com/l/p{aid}', self.db, NOW)
        site = self.products / 'public'
        listed_site.build(self.db, site, self.products)
        return site, listed_site.selltest_site.base_url(self.db)

    def test_structured_data_canonical_og_and_clean_check(self):
        site, base = self.build()
        self.assertEqual(site_seo.check_site(site, base), [])
        for aid in (51, 52):
            text = (site / f'listed-{aid}' / 'index.html').read_text()
            data = jsonld(text)
            self.assertIn('Product', data)
            self.assertFalse(set(site_seo._schema_keys(data)) & set(site_seo.FORBIDDEN_SCHEMA))   # no price/offers
            crumbs = data['BreadcrumbList']['itemListElement']
            self.assertEqual([c['position'] for c in crumbs], [1, 2, 3])
            self.assertEqual(crumbs[0]['item'], base + '/')
            self.assertEqual(crumbs[-1]['item'], f'{base}/listed-{aid}/')
            self.assertTrue((site / crumbs[1]['item'][len(base) + 1:] / 'index.html').is_file())
            questions = [q['name'] for q in data['FAQPage']['mainEntity']]
            self.assertEqual(len(questions), text.count('class="faq-question"'))
            for q in questions:                                               # FAQ data = the visible FAQ
                self.assertIn('class="faq-question">' + site_seo._e(q).replace('&#x27;', "'"), text.replace('&#x27;', "'"))
            self.assertIn(f'<link rel="canonical" href="{base}/listed-{aid}/"', text)
            self.assertIn(f'<meta property="og:image" content="{base}/listed-{aid}/cover.png"', text)
            self.assertIn('og:image:alt', text)
        sitemap = (site / 'sitemap.xml').read_text()
        self.assertIn(f'{base}/listed-51/', sitemap)
        self.assertIn('Sitemap: ' + base + '/sitemap.xml', (site / 'robots.txt').read_text())
        key = site_seo.indexnow_key(self.db, create=False)
        self.assertTrue((site / (key + '.txt')).is_file())                    # IndexNow key file ships with the site

    def test_check_catches_missing_breadcrumb_faq_mismatch_and_missing_image(self):
        site, base = self.build()
        page = site / 'listed-51' / 'index.html'
        text = page.read_text()
        data = jsonld(text)
        broken = text.replace(site_seo._ld(data['BreadcrumbList']), '')
        page.write_text(broken)
        self.assertIn('listed-51/index.html: no BreadcrumbList JSON-LD', site_seo.check_site(site, base))
        faq = dict(data['FAQPage'], mainEntity=data['FAQPage']['mainEntity'][:1])
        page.write_text(text.replace(site_seo._ld(data['FAQPage']), site_seo._ld(faq)))
        self.assertIn('listed-51/index.html: FAQPage JSON-LD does not match the visible FAQ', site_seo.check_site(site, base))
        page.write_text(text)
        (site / 'listed-51' / 'cover.png').unlink()
        self.assertTrue(any('og:image missing' in p for p in site_seo.check_site(site, base)))

    def test_indexnow_pings_every_sitemap_url_after_publish(self):
        site, base = self.build()
        sent = []

        class Response:
            status = 200
            def __enter__(self): return self
            def __exit__(self, *a): return False

        def opener(request, timeout=0):
            sent.append(json.loads(request.data))
            return Response()
        self.assertEqual(site_seo.indexnow(site, self.db, opener), 200)
        self.assertEqual(sorted(sent[0]['urlList']), sorted(site_seo.sitemap_urls(site)))
        self.assertIn(f'{base}/listed-52/', sent[0]['urlList'])


class Units(unittest.TestCase):
    def test_faq_ld_skips_empty_pairs(self):
        self.assertIsNone(site_seo.faq_ld([('', 'x'), ('q', '')]))
        self.assertEqual(len(site_seo.faq_ld([('Q?', 'A.')])['mainEntity']), 1)

    def test_json_ld_cannot_close_the_script_tag(self):
        self.assertNotIn('</script><', site_seo._ld({'name': '</script><b>'})[:-9])


if __name__ == '__main__':
    unittest.main()
