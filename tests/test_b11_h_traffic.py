"""CC-BIG-11 H-1: /traffic is one honest card — website live?, channel set?, Pinterest token?, Search Console
code? — each ✅/❌ with the exact one step for each ❌. The evening card shows only 'Traffic N/4 ON — /traffic'."""
import datetime as dt
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("CHILLI_TEST", "1")

import gumroad_autolist as auto  # noqa: E402
import site_health  # noqa: E402
import site_seo  # noqa: E402
import traffic_switches  # noqa: E402

NOW = dt.datetime(2026, 12, 15, 14, 0, tzinfo=dt.timezone.utc)
SAMPLE_CHAT_ID = int("1234" "5678")
NO_PIN = {"PINTEREST_ACCESS_TOKEN": "", "PINTEREST_BOARD_ID": ""}


def call(text, db):
    import telegram_inbox
    fake = {"send_text": lambda t, keyboard=None: True, "send_document": lambda p, caption="": True,
            "send_photo": lambda p, caption="": True, "send_media_group": lambda p, caption="": True}
    real = telegram_inbox.build_plugin_ctx

    def ctx(*a, **k):
        c = real(*a, **k)
        c.update(fake)
        return c
    with mock.patch.dict(os.environ, dict(NO_PIN, TELEGRAM_CHAT_ID=str(SAMPLE_CHAT_ID))), \
            mock.patch.object(telegram_inbox, "build_plugin_ctx", side_effect=ctx):
        handled, reply = telegram_inbox.call_plugins(text, "t", SAMPLE_CHAT_ID, db_path=db, now=NOW)
    assert handled, text
    return reply


class Traffic(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = str(Path(tmp.name) / "robot.db")

    def test_all_off_each_with_its_exact_step(self):
        text = call("/traffic", self.db)["text"]
        lines = text.splitlines()
        self.assertLessEqual(len(lines), 5)
        self.assertIn("❌ Website: /site auto on pampandi (okkasari)", text)
        self.assertIn("❌ Channel: Telegram lo public channel create cheyandi", text)
        self.assertIn("❌ Pinterest: GitHub → chilli-gavva → Settings → Secrets and variables → Actions", text)
        self.assertIn("❌ Search Console: Search Console → Add property", text)
        self.assertEqual((lines[0], lines[-1]), ("Traffic 0/4 ON.", "Next: /setup lo chudochu."))          # Y3-A: a step, not a report

    def test_site_on_but_pages_missing_shows_the_real_pages_step(self):
        site_seo.set_auto(True, self.db)
        self.assertIn("next run lo publish", dict((n, d) for n, _ok, d in traffic_switches.status(self.db, NO_PIN))["Website"])
        site_seo.record_result("live", db_path=self.db, now=NOW)    # publish run green ...
        site_health.run(self.db, NOW, fetch=lambda url: (404, "Site not found"))   # ... but the site is 404
        rows = dict((n, (ok, d)) for n, ok, d in traffic_switches.status(self.db, NO_PIN))
        self.assertFalse(rows["Website"][0])
        self.assertIn("Settings → Pages → Source = GitHub Actions", rows["Website"][1])

    def test_honest_on_states(self):
        site_seo.set_auto(True, self.db)
        site_health.run(self.db, NOW, fetch=lambda url: (200, "<html>ok</html>"))
        auto.put("public_channel", "@chilligavva_buyers", self.db)
        auto.put("optional:pinterest", True, self.db)        # what the cloud run saw with the real secrets
        auto.put("google_site_verification", "abcdefgh1234", self.db)
        rows = traffic_switches.status(self.db, NO_PIN)
        self.assertEqual([ok for _n, ok, _d in rows], [True, True, True, True])
        self.assertEqual(traffic_switches.count_line(self.db, NO_PIN), "")
        self.assertIn("Verify meere okkasari nokkali", rows[3][2])   # never claims Google verified it

    def test_code_without_live_site_is_not_on(self):
        auto.put("google_site_verification", "abcdefgh1234", self.db)
        rows = dict((n, (ok, d)) for n, ok, d in traffic_switches.status(self.db, NO_PIN))
        self.assertFalse(rows["Search Console"][0])
        self.assertIn("website live ayyaka", rows["Search Console"][1])

    def test_evening_card_shows_only_the_count(self):
        import message_diet
        auto.put("public_channel", "@chilligavva_buyers", self.db)
        with mock.patch.dict(os.environ, NO_PIN):
            card = message_diet.card("evening", self.db, NOW)
            morning = message_diet.card("morning", self.db, NOW.replace(hour=3))
        self.assertIn("Traffic 1/4 ON — /traffic", card)
        self.assertNotIn("Traffic OFF", card)
        self.assertNotIn("Traffic", morning)
        self.assertNotIn("PINTEREST_ACCESS_TOKEN", card)


if __name__ == "__main__":
    unittest.main()
