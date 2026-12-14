"""CUK-1: channel tip queue — one tip a day from APPROVED articles (gated FAQ answers), a product link only every
3rd post (verified, not hidden), existing channel limits (set channel, Autolist ON, kill switch, quiet hours,
shared 3/day budget). Not set: nothing is sent and /channel status says what is waiting. Fake sender only."""
import datetime as dt
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest import mock

import channel_tips
import guardrails
import gumroad_autolist as auto
import site_articles
import telegram_inbox
import tg_listed

ROOT = Path(__file__).resolve().parent.parent
DAY = dt.datetime(2026, 12, 15, 6, 0, tzinfo=dt.timezone.utc)          # 11:30 IST, not quiet hours
SAMPLE_CHAT_ID = int("1234" "5678")
SLUGS = ("how-to-track-job-applications-in-a-spreadsheet", "how-to-track-pet-expenses-in-a-spreadsheet")


class Tips(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = os.path.join(tmp.name, "robot.db")
        self.folder = Path(tmp.name) / "articles"
        self.folder.mkdir()
        for slug in SLUGS:
            shutil.copy(ROOT / "site_articles" / (slug + ".md"), self.folder / (slug + ".md"))
        self.sent = []

    def approve(self):
        ids = site_articles.queue(self.db, DAY, self.folder)
        self.assertEqual(len(ids), 2)
        for approval in ids:
            self.assertTrue(guardrails.decide(approval, True, self.db))
        self.assertEqual(site_articles.approved_slugs(self.db), set(SLUGS))

    def on(self):
        auto.put("public_channel", "@calm_templates", self.db)
        auto.put("enabled", True, self.db)
        auto.put("probe", {"ok": True}, self.db)

    def send(self, channel, text):
        self.sent.append((channel, text))
        return True

    def run_day(self, n, **kw):
        return channel_tips.run(self.db, DAY + dt.timedelta(days=n), self.send, self.folder, env={}, **kw)

    def test_only_approved_articles_feed_the_queue(self):
        ids = site_articles.queue(self.db, DAY, self.folder)              # queued, not approved
        self.assertEqual(channel_tips.waiting(self.db, DAY.date(), self.folder), [])
        for approval in ids:
            guardrails.decide(approval, True, self.db)
        tips = channel_tips.waiting(self.db, DAY.date(), self.folder)
        self.assertGreaterEqual(len(tips), 4)
        self.assertEqual(tips[0][1], SLUGS[0])                           # job search peak (Dec 15) first
        for _key, _slug, question, answer, _codes in tips:
            self.assertNotRegex(question + answer, r"[$€£₹]|https?://")

    def test_one_a_day_link_every_third_post(self):
        self.approve()
        self.on()
        tg_listed.set_listed(58, "https://example.gumroad.com/l/pack-58", self.db, DAY)
        with auto.connect(self.db) as conn:
            conn.execute("INSERT INTO gumroad_attempts VALUES(58,1,'2026-12-01','listed','p58',"
                         "'https://example.gumroad.com/l/pack-58','tracker','Job Applications')")
        self.assertIsNotNone(self.run_day(0))
        self.assertIsNone(self.run_day(0))                                # one tip a day
        self.run_day(1)
        self.run_day(2)
        self.assertEqual(len(self.sent), 3)
        texts = [t for _c, t in self.sent]
        self.assertTrue(all(t.startswith("Tip: ") for t in texts))
        self.assertNotIn("http", texts[0] + texts[1])
        self.assertIn("Template: https://example.gumroad.com/l/pack-58", texts[2])
        self.assertEqual({c for c, _t in self.sent}, {"@calm_templates"})

    def test_hidden_product_never_linked(self):
        self.approve()
        self.on()
        tg_listed.set_listed(58, "https://example.gumroad.com/l/pack-58", self.db, DAY)
        with auto.connect(self.db) as conn:
            conn.execute("INSERT INTO gumroad_attempts VALUES(58,1,'2026-12-01','listed','p58',"
                         "'https://example.gumroad.com/l/pack-58','tracker','Job Applications')")
        auto.put("public_store_check", {"api": 1, "public": 0, "hidden": [{"id": "p58", "name": "x", "reason": "s"}]},
                 self.db)
        for n in range(3):
            self.run_day(n)
        self.assertEqual(len(self.sent), 3)
        self.assertNotIn("http", "".join(t for _c, t in self.sent))

    def test_limits_not_set_quiet_hours_kill_switch_budget(self):
        self.approve()
        self.assertIsNone(self.run_day(0))                                # channel not set
        self.on()
        night = dt.datetime(2026, 12, 15, 20, 0, tzinfo=dt.timezone.utc)  # 01:30 IST
        self.assertIsNone(channel_tips.run(self.db, night, self.send, self.folder, env={}))
        with mock.patch.object(guardrails, "automation_allowed", return_value=False):
            self.assertIsNone(self.run_day(0))
        with mock.patch("public_channel.claim", return_value="cap"):          # 3 channel posts already today
            self.assertIsNone(self.run_day(0))
        self.assertEqual(self.sent, [])
        self.assertIsNotNone(self.run_day(0))

    def test_channel_status_says_what_is_waiting(self):
        self.approve()
        ctx = {"chat_id": SAMPLE_CHAT_ID, "db_path": self.db, "now": DAY}
        with mock.patch.dict(os.environ, {"TELEGRAM_CHAT_ID": str(SAMPLE_CHAT_ID)}), \
                mock.patch.object(telegram_inbox, "build_plugin_ctx", return_value=ctx), \
                mock.patch.object(channel_tips, "waiting", return_value=[1, 2, 3, 4, 5]):
            handled, reply = telegram_inbox.call_plugins("/channel status", "t", SAMPLE_CHAT_ID, db_path=self.db,
                                                         now=DAY)
        self.assertTrue(handled)
        self.assertIn("Tips waiting: 5", reply["text"])
        lines = reply["text"].splitlines()
        self.assertLessEqual(len(lines), 5)
        self.assertTrue(lines[-1].startswith("Next:"))


if __name__ == "__main__":
    unittest.main()
