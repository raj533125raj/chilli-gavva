"""CC-BIG-6 CSC-1: one card line for the free traffic switches still OFF (every 3 days at most), the last
website publish result in /site auto status, and the site publish path end to end with a fake GitHub API."""
import datetime as dt
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import gumroad_autolist as auto
import listed_site
import message_diet
import mockups
import site_seo
import telegram_inbox as inbox
import tg_listed
import traffic_switches

CHAT = str(int('1234' '5678'))
MORNING = dt.datetime(2026, 12, 7, 3, 45, tzinfo=dt.timezone.utc)   # 09:15 owner time (IST)
NO_PIN = {}
PIN = {'PINTEREST_ACCESS_TOKEN': 'pin-' + 'fake', 'PINTEREST_BOARD_ID': '42'}
ENV = {'GITHUB_TOKEN': 'private-' + 'fake', 'GITHUB_REPOSITORY': 'owner/robot', 'LISTED_STATE_SHA': 'revision'}


def stamp(when):
    return when.astimezone(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


class FakeGitHub:
    """The two GitHub Actions endpoints the publish path uses: list publish.yml runs, start publish.yml."""

    def __init__(self):
        # A run starts after the owner's request even when CI shifts the wall clock (clock-sensitive parity).
        self.runs, self.requests = [], []

    def __call__(self, request, timeout=None):
        self.requests.append(request)
        url = request.full_url
        if not url.startswith('https://api.github.com/repos/owner/robot/actions/workflows/publish.yml/'):
            raise OSError('unexpected URL')
        if request.get_header('Authorization') != 'Bearer ' + ENV['GITHUB_TOKEN']:
            raise OSError('401')
        if url.endswith('/dispatches') and request.get_method() == 'POST':
            body = json.loads(request.data)
            assert body == {'ref': 'main', 'inputs': {'publish_approved': True}}, body
            self.runs.insert(0, {'id': len(self.runs) + 1, 'head_sha': 'main-head', 'status': 'queued',
                                 'conclusion': None,
                                 'created_at': stamp(max(dt.datetime.now(dt.timezone.utc), MORNING) + dt.timedelta(seconds=1))})
            out = io.BytesIO(b'')
            out.status = 204
            return out
        if '/runs' in url:
            out = io.BytesIO(json.dumps({'workflow_runs': self.runs}).encode())
            out.status = 200
            return out
        raise OSError('unexpected request')

    def finish(self, conclusion):
        self.runs[0].update(status='completed', conclusion=conclusion)


class TrafficLine(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db = str(Path(temp.name) / 'robot.db')

    def test_only_switches_still_off_each_with_a_why(self):
        self.assertEqual([s for s, _ in traffic_switches.off_switches(self.db, NO_PIN)],
                         ['/site auto on', '/channel @name', 'Pinterest token GitHub Secrets lo'])
        site_seo.set_auto(True, self.db)
        auto.put('public_channel', '@chilligavva_buyers', self.db)
        self.assertEqual([s for s, _ in traffic_switches.off_switches(self.db, NO_PIN)],
                         ['Pinterest token GitHub Secrets lo'])
        self.assertEqual(traffic_switches.off_switches(self.db, PIN), [])
        self.assertEqual(traffic_switches.line(self.db, MORNING, PIN), '')   # all on: the line disappears

    def card_text(self, now):
        sent = []
        with patch.dict(os.environ, {'PINTEREST_ACCESS_TOKEN': '', 'PINTEREST_BOARD_ID': ''}):
            message_diet.scheduled(lambda text: sent.append(text) or True, self.db, now)
        return sent[0] if sent else ''

    def test_morning_card_line_at_most_every_three_days_and_card_stays_short(self):
        # B11-H-1: the long 'Traffic OFF: ...' line left the cards; the EVENING card shows only the count
        # ('Traffic 0/4 ON — /traffic'), at most once a week, or again when the count changes (B11-E-1).
        evening = MORNING.replace(hour=14)
        self.assertNotIn('Traffic', self.card_text(MORNING))
        first = self.card_text(evening)
        self.assertIn('Traffic 0/4 ON — /traffic', first)
        self.assertNotIn('Traffic OFF', first)
        self.assertLessEqual(len(first.splitlines()), 5)
        self.assertTrue(first.splitlines()[-1].startswith('Next:'))
        for days in (1, 2):
            self.assertNotIn('Traffic', self.card_text(evening + dt.timedelta(days=days)))
        auto.put('public_channel', '@chilligavva_buyers', self.db)          # the count changes: told again
        self.assertIn('Traffic 1/4 ON — /traffic', self.card_text(evening + dt.timedelta(days=3)))
        for days in (4, 9):
            self.assertNotIn('Traffic', self.card_text(evening + dt.timedelta(days=days)))
        self.assertIn('Traffic 1/4 ON', self.card_text(evening + dt.timedelta(days=10)))   # same count: weekly

    def test_line_is_not_used_up_when_the_card_was_not_delivered(self):
        evening = MORNING.replace(hour=14)
        with patch.dict(os.environ, {'PINTEREST_ACCESS_TOKEN': ''}):
            message_diet.scheduled(lambda text: False, self.db, evening)
        self.assertEqual(auto.get('card_reminders', {}, self.db), {})   # the week did not start
        self.assertIn('Traffic 0/4 ON', self.card_text(evening + dt.timedelta(days=1)))


class SitePublishEndToEnd(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db = str(Path(temp.name) / 'robot.db')
        auto.put('pages_catalog', 'digest-1', self.db)
        with auto.guardrails.connect(self.db) as conn:
            conn.execute("INSERT INTO approvals(id,kind,title,payload,status) VALUES(51,'public_draft','A','{}','approved')")
        tg_listed.set_listed(51, 'https://example.gumroad.com/l/a', self.db, MORNING)
        self.github = FakeGitHub()

    def status(self):
        ctx = {'chat_id': CHAT, 'db_path': self.db, 'now': MORNING}
        with patch.dict(os.environ, TELEGRAM_CHAT_ID=CHAT), patch.object(inbox, 'build_plugin_ctx', return_value=ctx):
            handled, reply = inbox.call_plugins('/site auto status', 't', CHAT, db_path=self.db, now=MORNING)
        self.assertTrue(handled)
        lines = reply['text'].splitlines()
        self.assertLessEqual(len(lines), 5)
        self.assertTrue(lines[-1].startswith('Next:'))
        return reply['text']

    def test_request_dispatch_run_and_live_result(self):
        self.assertIn('Last publish: inka ledu', self.status())
        site_seo.set_auto(True, self.db)
        self.assertEqual(site_seo.request(self.db, MORNING)['reason'], 'first publish')
        self.assertTrue(listed_site.dispatch(self.db, ENV, self.github, lambda text: None))
        self.assertEqual([r.get_method() for r in self.github.requests], ['GET', 'POST'])
        self.assertIn('start ayyindi', self.status())
        # Next cycle: the run is still deploying, then it finishes; the status follows the real run.
        self.assertFalse(listed_site.dispatch(self.db, ENV, self.github, lambda text: None))
        self.assertIn('jarugutondi', self.status())
        self.github.finish('success')
        self.assertFalse(listed_site.dispatch(self.db, ENV, self.github, lambda text: None))
        self.assertIn('LIVE ✅', self.status())
        self.assertEqual(sum(r.get_method() == 'POST' for r in self.github.requests), 1)   # one publish only

    def test_failed_run_is_shown_and_retried(self):
        site_seo.set_auto(True, self.db)
        site_seo.request(self.db, MORNING)
        self.assertTrue(listed_site.dispatch(self.db, ENV, self.github, lambda text: None))
        self.github.finish('failure')
        site_seo.record_runs(self.github.runs, self.db)    # what the next cycle reads first
        self.assertIn('FAIL ❌ (publish.yml failure)', self.status())
        self.assertTrue(listed_site.dispatch(self.db, ENV, self.github, lambda text: None))   # failed -> retry
        self.assertEqual(sum(r.get_method() == 'POST' for r in self.github.requests), 2)
        self.assertIn('start ayyindi', self.status())

    def test_github_refusal_is_recorded_as_failed(self):
        site_seo.set_auto(True, self.db)
        site_seo.request(self.db, MORNING)
        bad = dict(ENV, GITHUB_TOKEN='wrong')
        self.assertFalse(listed_site.dispatch(self.db, bad, self.github, lambda text: None))
        self.assertIn('FAIL ❌ (GitHub Pages request kaaledu)', self.status())


@unittest.skipUnless(mockups.available(), 'Pillow and Poppler required')
class RealSiteBuildThenPublish(unittest.TestCase):
    def test_real_listed_site_build_then_fake_github_publish(self):
        from tests.test_cxcd_listing import ReadyPacksFixture

        class Packs(ReadyPacksFixture):
            PACKS = ((51, 'sheets'),)

            def runTest(self):
                pass
        packs = Packs()
        packs.setUp()
        try:
            tg_listed.set_listed(51, 'https://example.gumroad.com/l/p51', packs.db, MORNING)
            built = listed_site.prepare(packs.db, packs.products)
            self.assertTrue(built)
            site = Path(packs.products) / 'listed-site'
            self.assertTrue((site / 'index.html').is_file())
            self.assertEqual(site_seo.check_site(site, listed_site.selltest_site.base_url(packs.db)), [])
            site_seo.set_auto(True, packs.db)
            self.assertTrue(site_seo.request(packs.db, MORNING))
            github = FakeGitHub()
            self.assertTrue(listed_site.dispatch(packs.db, ENV, github, lambda text: None))
            github.finish('success')
            listed_site.dispatch(packs.db, ENV, github, lambda text: None)
            self.assertIn('LIVE ✅', site_seo.status_text(packs.db))
        finally:
            packs.doCleanups()


if __name__ == '__main__':
    unittest.main()
