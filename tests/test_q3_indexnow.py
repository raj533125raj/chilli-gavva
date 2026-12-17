"""Q3-C-1: free IndexNow (Bing/Yandex) — key file in the site, ping after each publish only when the owner's
switch is ON (default OFF). Fake server only: no real network call in any test."""
import datetime as dt
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import gumroad_autolist as auto
import site_seo

NOW = dt.datetime(2026, 12, 17, 7, tzinfo=dt.timezone.utc)


class FakeIndexNow:
    """Records each POST like api.indexnow.org would receive it."""
    def __init__(self, status=200):
        self.status, self.requests = status, []

    def __call__(self, request, timeout=None):
        self.requests.append(request)
        response = Mock(status=self.status)
        response.__enter__ = Mock(return_value=response)
        response.__exit__ = Mock(return_value=False)
        return response


class IndexNowSwitch(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)
        self.db = str(self.dir / 'agent.db')
        self.site = self.dir / 'site'
        self.site.mkdir()
        import selltest_site
        self.base = selltest_site.base_url(self.db)
        written = site_seo.write_root_files(self.site, self.db)
        self.key = site_seo.indexnow_key(self.db, create=False)
        self.assertIn(self.key + '.txt', written)
        (self.site / 'sitemap.xml').write_text(
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
            f'<url><loc>{self.base}/</loc></url><url><loc>{self.base}/listed-51/</loc></url></urlset>')

    def test_key_file_is_in_the_site_and_holds_only_the_key(self):
        self.assertRegex(self.key, r'^[a-f0-9]{32}$')
        self.assertEqual((self.site / (self.key + '.txt')).read_text(), self.key)

    def test_switch_is_off_by_default_and_then_nothing_is_sent(self):
        self.assertFalse(site_seo.indexnow_on(self.db))
        server = FakeIndexNow()
        self.assertEqual(site_seo.indexnow_after_publish(self.site, self.db, server), ('off', 0))
        self.assertEqual(server.requests, [])
        self.assertIn('OFF', site_seo.indexnow_status_line(self.db))

    def test_switch_on_sends_every_sitemap_url_with_the_key(self):
        site_seo.set_indexnow(True, self.db)
        server = FakeIndexNow(202)
        self.assertEqual(site_seo.indexnow_after_publish(self.site, self.db, server), ('sent', 202))
        self.assertEqual(len(server.requests), 1)
        sent = json.loads(server.requests[0].data)
        self.assertEqual(sent['key'], self.key)
        self.assertEqual(sent['keyLocation'], self.base + '/' + self.key + '.txt')
        self.assertEqual(sorted(sent['urlList']), sorted([self.base + '/', self.base + '/listed-51/']))
        self.assertEqual(server.requests[0].full_url, site_seo.INDEXNOW_URL)
        self.assertIn('ON', site_seo.indexnow_status_line(self.db))

    def test_switch_on_but_no_key_file_skips_without_a_call(self):
        site_seo.set_indexnow(True, self.db)
        (self.site / (self.key + '.txt')).unlink()
        server = FakeIndexNow()
        self.assertEqual(site_seo.indexnow_after_publish(self.site, self.db, server), ('skipped', 0))
        self.assertEqual(server.requests, [])

    def test_cli_respects_the_switch(self):
        import io
        from contextlib import redirect_stdout
        out = io.StringIO()
        with patch('urllib.request.urlopen') as urlopen, redirect_stdout(out):
            self.assertEqual(site_seo.main(['indexnow', '--site', str(self.site), '--db', self.db]), 0)
        urlopen.assert_not_called()
        self.assertIn('switch OFF', out.getvalue())
        site_seo.set_indexnow(True, self.db)
        out = io.StringIO()
        with patch('urllib.request.urlopen', FakeIndexNow(200)), redirect_stdout(out):
            site_seo.main(['indexnow', '--site', str(self.site), '--db', self.db])
        self.assertIn('IndexNow ping: 200', out.getvalue())


class Command(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db = str(Path(temp.name) / 'agent.db')

    def test_site_indexnow_on_off_through_the_plugin_router(self):
        import telegram_inbox
        chat = int('1234' '5678')
        with patch.dict('os.environ', {'TELEGRAM_CHAT_ID': str(chat)}):
            handled, reply = telegram_inbox.call_plugins('/site indexnow on', 'TOKEN', chat, db_path=self.db, now=NOW)
            self.assertTrue(handled)
            self.assertIn('IndexNow ON', reply['text'])
            self.assertTrue(site_seo.indexnow_on(self.db))
            handled, reply = telegram_inbox.call_plugins('/site indexnow off', 'TOKEN', chat, db_path=self.db, now=NOW)
            self.assertIn('IndexNow OFF', reply['text'])
            self.assertFalse(site_seo.indexnow_on(self.db))
            self.assertLessEqual(len(reply['text'].splitlines()), 5)

    def test_site_status_shows_the_indexnow_line(self):
        self.assertIn('IndexNow: OFF', site_seo.status_text(self.db))
        auto.put(site_seo.INDEXNOW_ON_KEY, True, self.db)
        self.assertIn('IndexNow: ON', site_seo.status_text(self.db))
