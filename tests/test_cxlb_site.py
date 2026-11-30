"""CXLB-1/2: website publishes itself only after /site auto on; SEO pages, free-sample page, guides, IndexNow."""
import datetime as dt
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import gumroad_autolist as auto
import listed_site
import mockups
import site_seo
import telegram_inbox as inbox
import tg_listed
from tests.test_cxcd_listing import ReadyPacksFixture, CHAT

NOW = dt.datetime(2026, 11, 26, 7, tzinfo=dt.timezone.utc)
ENV = {'GITHUB_TOKEN': 'private-' + 'fake', 'GITHUB_REPOSITORY': 'owner/robot', 'LISTED_STATE_SHA': 'revision'}


def response(payload=None, status=200):
    stream = io.BytesIO(json.dumps(payload).encode() if payload is not None else b'')
    stream.status = status
    return stream


class AutoSwitch(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db = str(Path(temp.name) / 'robot.db')
        auto.put('pages_catalog', 'digest-1', self.db)
        with auto.guardrails.connect(self.db) as conn:
            conn.execute("INSERT INTO approvals(id,kind,title,payload,status) VALUES(51,'public_draft','A','{}','approved')")
            conn.execute("INSERT INTO approvals(id,kind,title,payload,status) VALUES(52,'public_draft','B','{}','approved')")
        tg_listed.set_listed(51, 'https://example.gumroad.com/l/a', self.db, NOW)

    def test_default_off_never_dispatches(self):
        self.assertFalse(site_seo.auto_on(self.db))
        self.assertIsNone(site_seo.request(self.db, NOW))
        opener = Mock()
        self.assertFalse(listed_site.dispatch(self.db, ENV, opener, lambda text: None))
        opener.assert_not_called()

    def test_request_rules_new_listing_and_once_a_day(self):
        site_seo.set_auto(True, self.db)
        self.assertEqual(site_seo.request(self.db, NOW)['reason'], 'first publish')
        self.assertIsNone(site_seo.request(self.db, NOW))                       # nothing new
        auto.put('pages_catalog', 'digest-2', self.db)
        self.assertIsNone(site_seo.request(self.db, NOW + dt.timedelta(hours=2)))  # changed, but same day
        self.assertEqual(site_seo.request(self.db, NOW + dt.timedelta(days=1))['reason'], 'site changed')
        tg_listed.set_listed(52, 'https://example.gumroad.com/l/b', self.db, NOW)
        self.assertEqual(site_seo.request(self.db, NOW + dt.timedelta(days=1, hours=1))['reason'], 'new listing')

    def test_dispatch_serves_a_request_once(self):
        site_seo.set_auto(True, self.db)
        row = site_seo.request(self.db, NOW)
        opener = Mock(side_effect=[response({'workflow_runs': []}), response(status=204)])
        self.assertTrue(listed_site.dispatch(self.db, ENV, opener, lambda text: None))
        self.assertEqual(json.loads(opener.call_args.args[0].data), {'ref': 'main', 'inputs': {'publish_approved': True}})
        later = {'workflow_runs': [{'head_sha': 'other', 'status': 'completed', 'conclusion': 'success',
                                    'created_at': row['ts']}]}
        opener = Mock(return_value=response(later))
        self.assertFalse(listed_site.dispatch(self.db, ENV, opener, lambda text: None))
        self.assertEqual(opener.call_count, 1)
        failed = {'workflow_runs': [{'head_sha': 'other', 'status': 'completed', 'conclusion': 'failure',
                                     'created_at': row['ts']}]}
        opener = Mock(side_effect=[response(failed), response(status=204)])
        self.assertTrue(listed_site.dispatch(self.db, ENV, opener, lambda text: None))   # failed run -> retry
        site_seo.set_auto(False, self.db)
        self.assertFalse(listed_site.dispatch(self.db, ENV, Mock(), lambda text: None))

    def test_owner_commands_through_inbox(self):
        ctx = {'chat_id': CHAT, 'db_path': self.db, 'now': NOW}
        with patch.dict(os.environ, TELEGRAM_CHAT_ID=CHAT), patch.object(inbox, 'build_plugin_ctx', return_value=ctx):
            handled, reply = inbox.call_plugins('/site auto on', 't', CHAT, db_path=self.db, now=NOW)
            self.assertTrue(handled)
            self.assertIn('Site auto ON', reply['text'])
            self.assertTrue(site_seo.auto_on(self.db))
            handled, reply = inbox.call_plugins('/site status', 't', CHAT, db_path=self.db, now=NOW)
            self.assertIn('Site auto: ON', reply['text'])
            for text in (reply['text'],):
                self.assertLessEqual(len(text.splitlines()), 5)
                self.assertTrue(text.splitlines()[-1].startswith('Next:'))
            inbox.call_plugins('/site auto off', 't', CHAT, db_path=self.db, now=NOW)
            self.assertFalse(site_seo.auto_on(self.db))
            handled, reply = inbox.call_plugins('/google google1a2b3c4d5e6f7a8b.html', 't', CHAT, db_path=self.db, now=NOW)
            self.assertIn('Google HTML file', reply['text'])
        self.assertEqual(auto.get(site_seo.GOOGLE_FILE_KEY, '', self.db), 'google1a2b3c4d5e6f7a8b.html')
        with self.assertRaises(ValueError):
            site_seo.set_google_file('../evil.html', self.db)


class IndexNow(unittest.TestCase):
    def test_ping_sends_sitemap_urls_with_hosted_key(self):
        with tempfile.TemporaryDirectory() as temp:
            db, site = str(Path(temp) / 'robot.db'), Path(temp) / 'site'
            site.mkdir()
            self.assertEqual(site_seo.indexnow(site, db, Mock()), 0)      # no key, no sitemap -> skip
            written = site_seo.write_root_files(site, db)
            key = site_seo.indexnow_key(db)
            self.assertEqual(written, [key + '.txt'])
            self.assertEqual((site / (key + '.txt')).read_text(), key)
            base = listed_site.selltest_site.base_url(db)
            (site / 'sitemap.xml').write_text('<?xml version="1.0"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                                              f'<url><loc>{base}/</loc></url><url><loc>https://elsewhere.example/x</loc></url></urlset>')
            opener = Mock(return_value=response(status=202))
            self.assertEqual(site_seo.indexnow(site, db, opener), 202)
            sent = json.loads(opener.call_args.args[0].data)
            self.assertEqual(sent['urlList'], [base + '/'])
            self.assertEqual(sent['keyLocation'], base + '/' + key + '.txt')
            self.assertEqual(opener.call_args.args[0].full_url, 'https://api.indexnow.org/indexnow')


def second_sheets_spec(kind):
    """A second, differently named workbook of the same format (two real packs of one niche)."""
    from tools import sell_proof
    if kind != 'sheets_b':
        return ORIGINAL_SPEC(kind)
    spec = ORIGINAL_SPEC('sheets')
    spec.update(name='Household Bill Sheet', short_name='household-bill-sheet')
    spec['listing'] = dict(spec['listing'], title='Household Bill Tracker Spreadsheet', description=(
        'Includes one Excel workbook with an Income Log tab and automatic balance formulas. It also has a status '
        'options menu and sample rows you can replace. The workbook helps you list household bills and see the '
        'balance update as you type. Personal use only.'))
    return spec


from tools import sell_proof as _sell_proof  # noqa: E402
ORIGINAL_SPEC = _sell_proof.spec_for


@unittest.skipUnless(mockups.available(), 'Pillow and Poppler required')
class RealSite(ReadyPacksFixture):
    PACKS = ((51, 'sheets'), (52, 'resume'), (53, 'sheets_b'))

    def setUp(self):
        with patch('tools.sell_proof.spec_for', second_sheets_spec):
            super().setUp()

    def build_site(self):
        site = self.products / 'public'
        listed_site.build(self.db, site, self.products)
        return site, listed_site.selltest_site.base_url(self.db)

    def test_full_site_pages_seo_and_checks(self):
        import gumroad_samples as samples
        import listing_builder
        for aid in (51, 52, 53):
            tg_listed.set_listed(aid, f'https://example.gumroad.com/l/p{aid}', self.db, NOW)
        parent = self.products / 'upload' / next(p['folder'] for p in listed_site.selltest.candidates(self.db, self.products, include={51})
                                                 if p['id'] == 51)
        (parent / listing_builder.PROFILE).write_text(json.dumps({'price_cents': int('2' + '00')}))
        auto.put('probe', {'ok': True}, self.db)
        auto.put('enabled', True, self.db)
        sample = next(s for s in samples.choices(self.db, self.products) if s.sample_parent == 51)
        samples.save_link(sample, 'https://example.gumroad.com/l/free51', self.db)
        with auto.connect(self.db) as conn:
            samples.schema(conn)
            conn.execute('INSERT OR IGNORE INTO gumroad_samples VALUES(?,?,?)', ('sheets', sample.aid, 51))
            conn.execute("INSERT INTO gumroad_attempts VALUES(?,1,?,'listed','p1',?,'sample','Free sample')",
                         (sample.aid, '2026-11-26', 'https://example.gumroad.com/l/free51'))
        formats = {p['id']: p['format'] for p in listed_site.selltest.candidates(self.db, self.products, include={51, 52, 53})}
        fmt = formats[51]
        self.assertEqual(formats[53], fmt)                                  # two different packs, same niche
        self.assertTrue(site_seo.add_blog(51, fmt, self.db, NOW))
        self.assertTrue(site_seo.add_blog(53, fmt, self.db, NOW))
        self.assertFalse(site_seo.blog_allowed(fmt, self.db, NOW))          # 2 per niche per week
        self.assertFalse(site_seo.add_blog(52, fmt, self.db, NOW))
        self.assertTrue(site_seo.blog_allowed(fmt, self.db, NOW + dt.timedelta(days=7)))
        site, base = self.build_site()
        self.assertEqual(site_seo.check_site(site, base), [])
        home = (site / 'index.html').read_text()
        self.assertIn('How-to guides', home)
        page = (site / 'listed-51' / 'index.html').read_text()
        self.assertIn('utm_source=site', page)
        self.assertIn('Full version on Gumroad', page)
        self.assertIn(base + '/' + site_seo.niche_slug(fmt) + '/', page)                         # category link
        self.assertIn(base + '/listed-53/', page)                            # related pack of the same niche
        self.assertIn('"@type": "Product"', page)
        self.assertNotRegex(page.lower(), r'"offers"|"price"|aggregaterating')
        sample_page = (site / f'sample-{sample.aid}' / 'index.html').read_text()
        self.assertIn('Get the free sample', sample_page)
        self.assertIn(base + '/listed-51/', sample_page)                     # Free sample -> Full version
        guide = (site / 'blog' / '51' / 'index.html').read_text()
        self.assertIn('How to use', guide)
        self.assertNotIn('[STORE LINK]', guide)
        sitemap = (site / 'sitemap.xml').read_text()
        for url in (base + '/blog/51/', base + f'/sample-{sample.aid}/', base + '/' + site_seo.niche_slug(fmt) + '/', base + '/listed-52/'):
            self.assertIn(url, sitemap)
        self.assertIn('Sitemap: ' + base + '/sitemap.xml', (site / 'robots.txt').read_text())
        self.assertTrue((site / (site_seo.indexnow_key(self.db) + '.txt')).is_file())
        # Unlisting removes its page and guide; the check still finds no broken links.
        tg_listed.remove_listed(53, self.db)
        site, base = self.build_site()
        self.assertFalse((site / 'blog' / '53').exists())
        self.assertFalse((site / 'listed-53').exists())
        self.assertEqual(site_seo.check_site(site, base), [])

    def test_check_finds_real_problems(self):
        for aid in (51, 52):
            tg_listed.set_listed(aid, f'https://example.gumroad.com/l/p{aid}', self.db, NOW)
        site, base = self.build_site()
        page = site / 'listed-51' / 'index.html'
        text = page.read_text()
        page.write_text(text.replace('alt="', 'data-alt="', 1).replace('</body>', '<a href="' + base + '/missing/">x</a>'
                                                                        '<script type="application/ld+json">{"offers":{}}</script></body>'))
        problems = '\n'.join(site_seo.check_site(site, base))
        self.assertIn('image without alt', problems)
        self.assertIn('broken link', problems)
        self.assertIn('JSON-LD has offers', problems)

    def test_captain_site_cube_makes_page_then_guide(self):
        from marketing import captain, team
        for aid in (51, 52):
            tg_listed.set_listed(aid, f'https://example.gumroad.com/l/p{aid}', self.db, NOW)
        captain.run_day(self.db, str(self.products), NOW)
        captain.run_day(self.db, str(self.products), NOW + dt.timedelta(days=1))
        rows = team.jobs(None, self.db, cube='site_seo', state='done')
        self.assertEqual(sorted((r['aid'], r['job']) for r in rows), [(51, 'blog'), (51, 'page'), (52, 'blog'), (52, 'page')])
        built = self.products / 'listed-site'
        self.assertTrue((built / 'blog' / '51' / 'index.html').is_file())
        self.assertEqual(site_seo.check_site(built, listed_site.selltest_site.base_url(self.db)), [])


if __name__ == '__main__':
    unittest.main()
