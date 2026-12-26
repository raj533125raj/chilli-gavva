"""R1-PATH-B: a pasted Google/Bing tag asks for a publish now, the robot reads the live page and tells the owner once."""
import datetime as dt
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import google_verification as gv
import gumroad_autolist as auto
import listed_site
import notify
import site_health
import site_seo
import telegram_inbox as inbox
import test_cache
import tg_listed
from tests.test_cxlb_site import ENV, response

NOW = dt.datetime(2026, 12, 22, 5, 53, tzinfo=dt.timezone.utc)   # 11:23 IST, the owner's real paste time
CHAT = str(int('1234' '5678'))
CODE = 'SearchConsolePublicFixture_Only'
TAG = f'<meta name="google-site-verification" content="{CODE}" />'


class TagLive(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db = str(Path(temp.name) / 'robot.db')
        self.products = str(Path(temp.name) / 'products')
        with auto.guardrails.connect(self.db) as conn:
            conn.execute("INSERT INTO approvals(id,kind,title,payload,status) VALUES(51,'public_draft','A','{}','approved')")
        tg_listed.set_listed(51, 'https://example.gumroad.com/l/a', self.db, NOW)
        auto.put('pages_catalog', 'digest-1', self.db)
        site_seo.set_auto(True, self.db)
        self.posted = []
        self.enterContext(patch.dict(os.environ, TELEGRAM_CHAT_ID=CHAT))
        self.enterContext(test_cache.small_site())             # the question is the tag on the pages, not the free pages
        self.enterContext(patch.object(inbox, 'build_plugin_ctx', return_value={
            'db_path': self.db, 'products_dir': self.products, 'chat_id': CHAT, 'now': NOW}))

    def paste(self, text=TAG):
        handled, reply = inbox.call_plugins(text, 'unused', CHAT, db_path=self.db, now=NOW)
        self.assertTrue(handled)
        self.assertLessEqual(len(reply['text'].splitlines()), 5)
        self.assertEqual(sum(line.startswith('Next:') for line in reply['text'].splitlines()), 1)
        self.assertNotIn('/site verify', reply['text'])
        return reply['text']

    def probe(self, body, now=NOW):
        with patch.object(notify, '_telegram_configured', return_value=(True, 'fake', CHAT)), \
                patch.object(notify, '_post', side_effect=lambda t, c, m: self.posted.append(m) or True):
            site_health.probe(self.db, now, lambda url: (200, body))

    def live_messages(self):
        return [m for m in self.posted if 'tag LIVE' in m]

    def test_tag_does_not_wait_for_the_once_a_day_slot(self):
        site_seo.request(self.db, NOW - dt.timedelta(hours=3))        # today's normal publish already went out
        self.assertIn('Site publish adigesanu', self.paste())
        row = auto.get(site_seo.REQUEST_KEY, None, self.db)
        self.assertEqual(row['reason'], 'verify tag')
        self.assertIsNone(site_seo.request(self.db, NOW + dt.timedelta(hours=1)))   # once per tag, no loop
        opener = Mock(side_effect=[response({'workflow_runs': [
            {'id': 1, 'created_at': '2026-12-22T03:00:00Z', 'status': 'completed', 'conclusion': 'success', 'head_sha': 'x'}]}),
            response(status=204)])
        self.assertTrue(listed_site.dispatch(self.db, ENV, opener, lambda text: None))

    def test_switch_off_says_so_with_the_one_command(self):
        site_seo.set_auto(False, self.db)
        text = self.paste()
        self.assertIn('site publish switch OFF', text)
        self.assertTrue(text.endswith('Next: /site auto on'))
        self.assertIsNone(site_seo.pending_request(self.db))
        inbox.call_plugins('/site auto on', 'unused', CHAT, db_path=self.db, now=NOW)
        self.assertIsNotNone(site_seo.pending_request(self.db))

    def test_robot_tells_once_when_the_live_page_has_the_tag(self):
        self.paste()
        self.probe('<html><head></head></html>')
        self.assertEqual(self.live_messages(), [])
        live = '<html><head>' + gv.meta(self.db) + '</head></html>'
        self.probe(live)
        self.probe(live, NOW + dt.timedelta(hours=1))
        self.probe(live, NOW + dt.timedelta(days=1))
        self.assertEqual(self.live_messages(), [
            'Google tag LIVE ✅. Ippudu Google lo Verify nokkandi\nNext: https://search.google.com/search-console'])

    def test_night_waits_for_the_morning(self):
        self.paste()
        live = '<html><head>' + gv.meta(self.db) + '</head></html>'
        self.probe(live, NOW + dt.timedelta(hours=14))
        self.assertEqual(self.live_messages(), [])
        self.probe(live, NOW + dt.timedelta(hours=22))
        self.assertEqual(len(self.live_messages()), 1)

    def test_publish_finished_but_tag_still_missing_is_asked_again_next_day_only(self):
        self.paste()
        site_seo.record_result('live', db_path=self.db, now=NOW)
        self.probe('<html><head></head></html>')
        self.assertIsNone(site_seo.request(self.db, NOW + dt.timedelta(hours=2)))
        self.assertEqual(site_seo.request(self.db, NOW + dt.timedelta(days=1))['reason'], 'verify tag live lo ledu')


if __name__ == '__main__':
    unittest.main()
