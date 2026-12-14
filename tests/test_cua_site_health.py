"""CUA-1 / CUA-2: website alive check (fixtures: 404 'Site not found', 200, timeout; fake fetch, no network).
One evening line the day it turns off (then Sundays only), one 'Website live' line the day it turns 200;
/site status shows the check, the missing step and whether /site auto is OFF."""
import datetime as dt
import os
import socket
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("CHILLI_TEST", "1")

import gumroad_autolist as auto  # noqa: E402
import site_health  # noqa: E402
import site_seo  # noqa: E402

MON = dt.datetime(2026, 12, 14, 12, tzinfo=dt.timezone.utc)   # Monday
SAMPLE_CHAT_ID = int("1234" "5678")
PAGES_404 = ('<!DOCTYPE html><html><head><title>Site not found &middot; GitHub Pages</title></head>'
             "<body><h1>404</h1><p><strong>There isn't a GitHub Pages site here.</strong></p></body></html>")
LIVE_PAGE = '<!doctype html><html><head><title>Digital product packs</title></head><body>ok</body></html>'


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = os.path.join(tmp.name, "robot.db")
        self.fetched = []

    def fetch(self, code, body):
        def get(url):
            self.fetched.append(url)
            return code, body
        return get

    def at(self, days, hour=12):
        return MON + dt.timedelta(days=days, hours=hour - 12)


class Classify(unittest.TestCase):
    def test_fixtures(self):
        self.assertEqual(site_health.classify(404, PAGES_404), "off")
        self.assertEqual(site_health.classify(200, PAGES_404), "off")   # a 200 'Site not found' page is off too
        self.assertEqual(site_health.classify(200, LIVE_PAGE), "live")
        self.assertEqual(site_health.classify(503, "busy"), "error")

    def test_http_get_refuses_plain_http(self):
        with self.assertRaises(OSError):
            site_health.http_get("http://example.github.io/")


class Checks(Base):
    def test_not_due_while_auto_off_and_no_publish(self):
        self.assertIsNone(site_health.run(self.db, MON, self.fetch(404, PAGES_404)))
        self.assertEqual(self.fetched, [])

    def test_daily_when_auto_on_once_a_day(self):
        site_seo.set_auto(True, self.db)
        row = site_health.run(self.db, MON, self.fetch(404, PAGES_404))
        self.assertEqual((row["state"], row["code"]), ("off", 404))
        self.assertTrue(self.fetched[0].startswith("https://") and self.fetched[0].endswith("/"))
        self.assertIsNone(site_health.run(self.db, MON + dt.timedelta(hours=2), self.fetch(404, PAGES_404)))
        self.assertEqual(len(self.fetched), 1)
        self.assertEqual(site_health.run(self.db, self.at(1), self.fetch(404, PAGES_404))["state"], "off")
        self.assertEqual(len(self.fetched), 2)

    def test_after_publish_request_even_when_auto_off(self):
        site_health.run(self.db, MON, self.fetch(404, PAGES_404))
        site_seo.record_result("started", db_path=self.db, now=MON)
        row = site_health.run(self.db, MON + dt.timedelta(minutes=5), self.fetch(200, LIVE_PAGE))
        self.assertEqual(row["state"], "live")
        self.assertEqual(row["why"], "after publish")
        self.assertIsNone(site_health.run(self.db, MON + dt.timedelta(minutes=30), self.fetch(200, LIVE_PAGE)))

    def test_timeout_is_an_error_not_off(self):
        site_seo.set_auto(True, self.db)

        def slow(url):
            raise socket.timeout("timed out")
        row = site_health.run(self.db, MON, slow)
        self.assertEqual(row["state"], "error")
        self.assertIn("timeout", row["why"].lower())
        self.assertEqual(site_health.evening_line(self.db, MON), "")

    def test_no_network_in_tests(self):
        site_seo.set_auto(True, self.db)
        with mock.patch.object(site_health, "http_get", side_effect=AssertionError("network in a test")):
            self.assertIsNone(site_health.run(self.db, MON))


class EveningLine(Base):
    def test_off_once_then_sundays_only(self):
        site_seo.set_auto(True, self.db)
        site_health.run(self.db, MON, self.fetch(404, PAGES_404))
        self.assertEqual(site_health.evening_line(self.db, MON), site_health.OFF_LINE)
        self.assertIn("Pages → Source = GitHub Actions", site_health.OFF_LINE)
        shown = []
        for day in range(1, 8):
            when = self.at(day)
            site_health.run(self.db, when, self.fetch(404, PAGES_404))
            shown.append((when.weekday(), site_health.evening_line(self.db, when)))
        self.assertEqual([w for w, line in shown if line], [6])   # only Sunday repeats it

    def test_live_line_once_when_it_turns_200(self):
        site_seo.set_auto(True, self.db)
        site_health.run(self.db, MON, self.fetch(404, PAGES_404))
        site_health.run(self.db, self.at(1), self.fetch(200, LIVE_PAGE))
        line = site_health.evening_line(self.db, self.at(1))
        self.assertTrue(line.startswith("Website live ✅ https://"))
        site_health.run(self.db, self.at(2), self.fetch(200, LIVE_PAGE))
        self.assertEqual(site_health.evening_line(self.db, self.at(2)), "")

    def test_line_reaches_the_existing_evening_card(self):
        import message_diet
        site_seo.set_auto(True, self.db)
        evening = MON.replace(hour=14)
        site_health.run(self.db, evening, self.fetch(404, PAGES_404))
        card = message_diet.card("evening", self.db, evening)
        self.assertIn("Website ON cheyyaledu", card)
        self.assertLessEqual(len(card.splitlines()), 5)


class SiteStatus(Base):
    def call(self, text):
        import telegram_inbox
        fake = {"send_text": lambda t, keyboard=None: True, "send_document": lambda p, caption="": True,
                "send_photo": lambda p, caption="": True, "send_media_group": lambda p, caption="": True}
        real = telegram_inbox.build_plugin_ctx

        def ctx(*a, **k):
            c = real(*a, **k)
            c.update(fake)
            return c
        with mock.patch.dict(os.environ, {"TELEGRAM_CHAT_ID": str(SAMPLE_CHAT_ID)}), \
                mock.patch.object(telegram_inbox, "build_plugin_ctx", side_effect=ctx):
            handled, reply = telegram_inbox.call_plugins(text, "t", SAMPLE_CHAT_ID, db_path=self.db, now=MON)
        self.assertTrue(handled)
        return reply["text"]

    def test_status_says_auto_off_and_first_step(self):
        text = self.call("/site status")
        self.assertIn("Site auto: OFF", text)
        self.assertIn("Website check: inka jaragaledu", text)
        self.assertIn("publish-content inka run avvaledu", text)
        self.assertTrue(text.splitlines()[-1].startswith("Next: /site auto on"))
        self.assertLessEqual(len(text.splitlines()), 5)

    def test_status_names_pages_source_after_green_publish_but_404(self):
        site_seo.set_auto(True, self.db)
        site_seo.record_result("live", db_path=self.db, now=MON)
        site_health.run(self.db, MON, self.fetch(404, PAGES_404))
        text = self.call("/site status")
        self.assertIn("Site auto: ON", text)
        self.assertIn("Website check: OFF", text)
        self.assertIn("Settings → Pages → Source = GitHub Actions", text)

    def test_status_names_environment_after_failed_publish(self):
        site_seo.record_result("failed", "publish.yml failure", db_path=self.db, now=MON)
        site_health.run(self.db, MON, self.fetch(404, PAGES_404))
        self.assertIn("github-pages", self.call("/site status"))

    def test_live_status_has_no_missing_step(self):
        site_seo.set_auto(True, self.db)
        site_health.run(self.db, MON, self.fetch(200, LIVE_PAGE))
        text = self.call("/site status")
        self.assertIn("Website check: LIVE ✅", text)
        self.assertNotIn("Missing step", text)


if __name__ == "__main__":
    unittest.main()
