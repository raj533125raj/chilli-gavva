"""Q3-B-1: trust pages truth-fixed — the owner [CHECK] notes of the Cowork launch text are settled with true wording,
all 5 sections pass the same gate (Cowork gate + money check), and home / about / privacy / terms are in the site build.
The privacy text says 'no tracking scripts': a test keeps that true for the whole built site."""
import datetime as dt
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest

import cowork_gate
import sell_ready
import site_launch
import site_trust

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'cowork_content' / 'site-launch-q3.md'
NOW = dt.datetime(2026, 12, 17, 7, tzinfo=dt.timezone.utc)
sys.path.insert(0, str(ROOT / 'tools'))
import import_cowork_content as importer  # noqa: E402


def _texts(name, value):
    if name == 'faq':
        return [i['q'] for i in value] + [i['a'] for i in value]
    if name == 'home':
        return [value.get('title', '')] + value.get('paragraphs', [])
    return value.get('paragraphs', [])


class LaunchText(unittest.TestCase):
    def test_every_section_passes_the_gate_and_no_check_is_left(self):
        data = site_launch.load()
        self.assertEqual(sorted(data), ['about', 'contact', 'faq', 'home', 'privacy'])
        for name, value in data.items():
            for text in _texts(name, value):
                self.assertNotIn('[CHECK', text)
                self.assertEqual(cowork_gate.clean(text)[1], [], (name, text))
                self.assertFalse(sell_ready.check_money_text(text), (name, text))
                self.assertNotRegex(text.lower(), r'count page visits|no tracking\b(?! scripts)|we reply')

    def test_committed_json_is_exactly_what_the_import_makes_from_the_fixed_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'site_launch.json'
            kept, dropped = importer.import_site(SOURCE, out)
            self.assertEqual((kept, dropped), (5, []))
            self.assertEqual(json.loads(out.read_text()), site_launch.load())

    def test_store_links_are_the_profile_placeholder_and_no_personal_contact(self):
        raw = json.dumps(site_launch.load())
        self.assertNotIn('gumroad.com', raw)
        self.assertIn('{profile}', raw)
        self.assertNotRegex(raw, r'@[a-z0-9-]+\.[a-z]|\+?\d[\d -]{8,}\d')

    def test_refund_answer_has_no_period_and_points_to_gumroad(self):
        refund = [i['a'] for i in site_launch.load()['faq'] if 'refund' in i['q'].lower()][0]
        self.assertIn('Gumroad', refund)
        self.assertNotRegex(refund, r'\d+\s*(?:day|week|month)')


SCRIPT_FOLDERS = {'tools', 'apps', 'spreadsheet-help', 'templates'}      # templates: the search field of the list
SENDS = r'fetch|XMLHttp|sendBeacon|WebSocket|EventSource|https?:|new Image|\bimport\b|cookie|localStorage|sessionStorage|indexedDB'
OWN_DEVICE = {'localStorage', 'new Image'}      # an app keeps what the visitor types, and pictures they add, on their own device


class SiteBuild(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tests.test_cxcd_listing import ReadyPacksFixture
        cls.fixture = type('F', (ReadyPacksFixture,), {'runTest': lambda self: None, 'WHOLE_SITE': True})()     # no tracking on any page
        cls.fixture.setUp()
        import listed_site
        import tg_listed
        for aid in (51, 52):
            tg_listed.set_listed(aid, f'https://example.gumroad.com/l/p{aid}', cls.fixture.db, NOW)
        cls.site = cls.fixture.products / 'listed-site'
        listed_site.build(cls.fixture.db, cls.site, cls.fixture.products)
        cls.base = listed_site.selltest_site.base_url(cls.fixture.db)

    @classmethod
    def tearDownClass(cls):
        cls.fixture.doCleanups()

    def page(self, rel):
        return (self.site / rel / 'index.html').read_text(encoding='utf-8')

    def test_home_about_privacy_terms_are_built_and_in_the_sitemap(self):
        import site_seo
        urls = site_seo.sitemap_urls(self.site)
        for slug in ('about', 'privacy', 'terms'):
            self.assertTrue((self.site / slug / 'index.html').is_file(), slug)
            self.assertIn(self.base + '/' + slug + '/', urls)
        self.assertIn('Simple records and planning files', (self.site / 'index.html').read_text())
        self.assertIn('We do not promise results', self.page('about'))
        self.assertIn('no tracking scripts', self.page('privacy'))
        self.assertIn('https://example.gumroad.com/', self.page('contact'))   # {profile} filled at build time

    def test_terms_page_says_personal_use_not_advice_and_links_trust_pages(self):
        terms = self.page('terms')
        for words in ('personal use', 'not financial, tax or legal advice', 'Gumroad'):
            self.assertIn(words, terms)
        for slug in ('licence', 'refund', 'contact'):
            self.assertIn(self.base + '/' + slug + '/', terms)
        self.assertFalse(sell_ready.check_money_text(re.sub(r'<[^>]+>', ' ', terms)))

    def test_privacy_claim_holds_no_tracking_script_anywhere_on_the_site(self):
        """T4 tools count inside the page, V1 apps and V2 lists and answers work inside it too: every script on every page
        stays in the page. Only these folders may have one at all."""
        seen = set()
        for path in self.site.rglob('*.html'):
            text = path.read_text(encoding='utf-8', errors='replace')
            place = path.relative_to(self.site)
            for attributes, code in re.findall(r'<script\b([^>]*)>(.*?)</script>', text, re.I | re.S):
                if 'application/ld+json' in attributes:
                    continue
                seen.add(place.parts[0])
                self.assertEqual(attributes, '', place)
                found = set(re.findall(SENDS, code)) - (OWN_DEVICE if place.parts[0] == 'apps' else set())
                self.assertEqual(found, set(), place)
                self.assertNotRegex(code, r'''\.src\s*=\s*["'`]''', str(place))      # no picture with a fixed address
            self.assertNotRegex(text, r'<form\b[^>]*\baction' if place.parts[0] in SCRIPT_FOLDERS else r'<form\b', str(place))
            self.assertNotRegex(text, r'<iframe|<img[^>]+(?:width|height)="1"', str(place))
        self.assertLessEqual(seen, SCRIPT_FOLDERS)
        self.assertIn('tools', seen)

    def test_site_check_and_launch_required_pages_still_pass(self):
        import site_launch_check
        import site_seo
        self.assertEqual(site_seo.check_site(self.site, self.base), [])
        self.assertEqual(site_launch_check.missing_pages(self.site), [])
        self.assertEqual(site_launch_check.mobile_problems(self.site), [])
        self.assertEqual(site_launch_check.cowork_text()['held'], [])
