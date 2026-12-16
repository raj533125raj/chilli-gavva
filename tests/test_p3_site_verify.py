"""P3-H-1: /site verify google|bing CODE end to end — owner message -> prepared site -> robot publish build -> live
home page check -> '/site verify' says when to press Verify. Plus the Tenglish help doc."""
import datetime as dt
import os
from pathlib import Path
from unittest import mock
import unittest

import google_verification
import mockups
import site_launch_check as lc
import site_seo
from tests.test_cxcd_listing import ReadyPacksFixture

NOW = dt.datetime(2026, 12, 16, 7, tzinfo=dt.timezone.utc)
GOOGLE_CODE = 'abcDEF123_-xyz789QRS'
BING_CODE = '0123456789ABCDEF0123456789ABCDEF'
DOC = Path(__file__).resolve().parents[1] / 'docs' / 'GOOGLE-SEARCH-TENGLISH.md'


class Doc(unittest.TestCase):
    def test_tenglish_help_card_matches_real_commands(self):
        text = DOC.read_text(encoding='utf-8')
        for words in ('/site verify google CODE', '/site verify bing CODE', '/site verify', '/site status',
                      'URL prefix', 'HTML tag', 'sitemap.xml', 'Bing', 'LIVE'):
            self.assertIn(words, text)
        self.assertNotRegex(text, r'[$€£₹]')
        import tg_site
        self.assertIn('/site verify', tg_site.COMMANDS[0]['help_en'])


@unittest.skipUnless(mockups.available(), 'Pillow and Poppler required')
class EndToEnd(ReadyPacksFixture):
    def setUp(self):
        super().setUp()
        import tg_listed
        tg_listed.set_listed(51, 'https://example.gumroad.com/l/pack-51', self.db, NOW)

    def test_owner_code_to_live_tag_to_verify_click(self):
        reply = self.call('/site verify google <meta name="google-site-verification" content="' + GOOGLE_CODE + '" />')
        text = reply['text']
        self.assertIn('tag undi ✅', text)
        prepared = self.products / 'listed-site'
        self.assertIn(GOOGLE_CODE, (prepared / 'index.html').read_text().split('</head>')[0])
        status = self.call('/site verify')['text']
        self.assertIn('Google: tag site build lo undi', status)
        self.assertIn('Bing: code ledu', status)
        self.assertTrue(status.splitlines()[-1].startswith('Next: /site verify bing CODE'))
        self.call('/site verify bing ' + BING_CODE.lower())

        import site_builder                                     # the robot's publish build (publish.yml)
        public = self.products / 'public-site'
        with mock.patch.dict(os.environ, {'GITHUB_ACTOR': 'github-actions[bot]'}):
            site_builder.build(self.db, str(public), str(self.products))
        home = (public / 'index.html').read_text()
        self.assertIn('content="' + GOOGLE_CODE + '"', home)
        self.assertIn('<meta name="msvalidate.01" content="' + BING_CODE + '">', home)
        self.assertTrue((public / 'google-site-verification.html').is_file())
        base = site_builder.selltest_site.base_url(self.db) if hasattr(site_builder, 'selltest_site') else \
            __import__('selltest_site').base_url(self.db)
        self.assertEqual(site_seo.check_site(public, base), [])

        def serve(root):
            def fetch(url):
                if url.startswith('https://example.gumroad.com/'):
                    return 200, 'product'
                rel = url[len(base) + 1:]
                path = root / rel / 'index.html' if (rel == '' or rel.endswith('/')) else root / rel
                return (200, path.read_text()) if path.is_file() else (404, 'Site not found')
            return fetch
        row = lc.run(self.db, serve(public), public, NOW)
        self.assertEqual(row['verify'], {'google': 'live', 'bing': 'live'})
        status = self.call('/site verify')['text']
        self.assertIn('Google: tag LIVE ✅ → Search Console lo Verify nokkandi', status)
        self.assertIn('Bing: tag LIVE ✅ → Bing Webmaster Tools lo Verify nokkandi', status)
        self.assertTrue(any('Verify nokkandi' in line for line in lc.card_lines(self.db)))

        old = self.products / 'old-site'                         # Pages still serves an older home without the tag
        old.mkdir()
        (old / 'index.html').write_text((public / 'index.html').read_text().replace(google_verification.meta(self.db), ''))
        self.assertEqual(lc.live_tags(base, serve(old), self.db), {'google': 'missing', 'bing': 'live'})

    def test_bad_code_and_other_chat_change_nothing(self):
        text = self.call('/site verify google my password is hunter2')['text']
        self.assertEqual(google_verification.meta(self.db), '')
        self.assertIn('Next: /site help', text)
        import tg_site
        self.assertIsNone(tg_site.handle('/site verify google ' + GOOGLE_CODE, dict(self.ctx, chat_id='999')))
        self.assertEqual(google_verification.meta(self.db), '')


if __name__ == '__main__':
    unittest.main()
