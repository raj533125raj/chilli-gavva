"""V1-J-3: /apps/ on the public site: every app free in a small edition, own words, clean files, no shop button without a product."""
import re

import app_pages
import app_shop
import site_seo
from tests import test_t4_a_extras as harness

BASE = harness.BASE


class Apps(harness.Site):
    def test_hub_and_every_app_are_real_pages_with_a_free_edition(self):
        urls = self.build()
        hub = (self.site / 'apps' / 'index.html').read_text()
        seen = set()
        for key, page in app_pages.PAGES.items():
            folder, url = self.site / 'apps' / page['slug'], f"{BASE}/apps/{page['slug']}/"
            text, app = (folder / 'index.html').read_text(), (folder / 'app.html').read_text()
            with self.subTest(key):
                self.assertIn(url, urls)
                self.assertIn(url, site_seo.sitemap_urls(self.site))
                self.assertIn(url, hub)
                self.assertIn(f'{url}app.html', text)
                self.assertGreater((folder / 'screen.jpg').stat().st_size, 20000)
                own = page['words']
                self.assertGreaterEqual(sum(len(p.split()) for p in own), 150)
                self.assertEqual(len({s for p in own for s in p.split('. ')} & seen), 0)       # no sentence is used twice
                seen |= {s for p in own for s in p.split('. ')}
                self.assertNotIn('The full app</h2>', text)                                # nothing for sale yet
                self.assertIn('noindex', app)
                self.assertIn("default-src 'none'", app)
                self.assertNotRegex(app, r'src="?https?:')
                self.assertEqual(re.findall(r'<link[^>]*>', app), [f'<link rel="canonical" href="{url}app.html">'])
                self.assertIn('Free edition.', app)
        self.assertFalse([u for u in site_seo.sitemap_urls(self.site) if u.endswith('app.html')])
        self.assertEqual([p for p in site_seo.check_site(self.site, BASE) if '/apps' in p or p.startswith('apps')], [])

    def test_the_shop_button_leads_to_the_right_pack(self):
        model = harness.model(9, app_shop.title('study-plan'), 'offline_app')
        ctx = dict(base=BASE, models=harness.MODELS + [model], items=[], site=self.site, db=self.db, products=self.products, skip=set())
        app_pages.build_pages(ctx)
        text = (self.site / 'apps/exam-study-planner/index.html').read_text()
        self.assertRegex(text, r'gumroad\.com/l/p9\?[^"]*exam-study-planner')
        self.assertNotIn('/l/p9', (self.site / 'apps/order-tracker/index.html').read_text())

    def test_the_words_about_the_free_edition_are_its_real_limits(self):
        numbers = {'five': 5, 'one': 1, 'three': 3, 'eight': 8, 'two': 2, 'twelve': 12}
        for key, page in app_pages.PAGES.items():
            said = {numbers.get(w.lower(), int(w) if w.isdigit() else 0) for w in re.findall(r'\w+', page['free'])} - {0}
            limits = set(app_shop.APPS[key]['limits'].values())
            self.assertTrue(limits <= said, (key, limits, said))
