"""P4-C-1: Cowork channel posts (cowork-out4 path-d 90 + cowork-out5 path-i 14) -> buyer channel queue.

Truth-gated, product link only every 3rd post (listed products only), 1 a day inside the shared budget,
quiet hours, nothing sent until /channel is set, /channel preview shows the next 3. Fake sender only.
"""
import datetime as dt
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import channel_queue
import guardrails
import gumroad_autolist as auto
import telegram_inbox

ROOT = Path(__file__).resolve().parent.parent
DAY = dt.datetime(2026, 12, 15, 6, 0, tzinfo=dt.timezone.utc)          # 11:30 IST, not quiet hours
SAMPLE_CHAT_ID = int("1234" "5678")
URL = "https://example.gumroad.com/l/pack-31?utm_source=channel"


class Queue(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = os.path.join(tmp.name, "robot.db")
        self.src = Path(tmp.name) / "posts.json"
        posts = [{"n": 1, "text": "Tip 1: Write each cost on the same day you pay it.", "codes": []},
                 {"n": 2, "text": "Tip 2: Name your files by month and year.", "codes": []},
                 {"n": 3, "text": "Tip 3 for pet owners: keep one row per purchase. Pet Expense Tracker",
                  "codes": ["pack-31"]},
                 {"n": 4, "text": "Tip 4: Make a copy before you change a formula.", "codes": []},
                 {"n": 5, "text": "Tip 5: Look at your totals once a month.", "codes": []},
                 {"n": 6, "text": "Earn [amount] guaranteed with this best sheet, hurry!", "codes": []},
                 {"n": 7, "text": "Visit https://evil.example.com now", "codes": []}]
        self.src.write_text(json.dumps(posts))
        self.sent = []
        patch = mock.patch.object(channel_queue, "SOURCES", (self.src,))
        patch.start()
        self.addCleanup(patch.stop)
        link = mock.patch("channel_tips.product_link", side_effect=lambda codes, db=None: URL if "pack-31" in codes else "")
        link.start()
        self.addCleanup(link.stop)

    def on(self):
        auto.put("public_channel", "@calm_templates", self.db)
        auto.put("enabled", True, self.db)
        auto.put("probe", {"ok": True}, self.db)

    def send(self, channel, text):
        self.sent.append((channel, text))
        return True

    def run_day(self, n, **kw):
        return channel_queue.run(self.db, DAY + dt.timedelta(days=n), self.send, env={}, **kw)

    def test_real_sources_load_and_pass_the_gate(self):
        posts = channel_queue.load((ROOT / "cowork_content" / "channel_posts_first14.json",
                                    ROOT / "cowork_content" / "channel_posts.json"))
        self.assertGreaterEqual(len(posts), 80)
        self.assertEqual(posts[0]["src"], "channel_posts_first14.json")
        good = [p for p in posts if channel_queue.truth_ok(p["text"])]
        self.assertGreaterEqual(len(good), 80)
        self.assertFalse(any("http" in p["text"] for p in posts))

    def test_truth_gate_drops_hype_money_and_links(self):
        texts = [p["text"] for p in channel_queue.waiting(self.db)]
        self.assertEqual(len(texts), 5)
        self.assertFalse(any("guaranteed" in t or "http" in t for t in texts))

    def test_nothing_sent_until_channel_set(self):
        self.assertEqual(self.run_day(0), [])
        self.assertEqual(self.sent, [])

    def test_one_a_day_link_only_every_third(self):
        self.on()
        for n in range(6):
            self.run_day(n)
        texts = [t for _c, t in self.sent]
        self.assertEqual(len(texts), 5)                       # 5 clean posts, 1 per day
        self.assertEqual([("http" in t) for t in texts], [False, False, True, False, False])
        self.assertTrue(texts[2].endswith("Pet Expense Tracker: " + URL))
        self.assertEqual(self.run_day(0), [])                 # already sent today (day 0)

    def test_product_post_waits_when_product_not_listed(self):
        self.on()
        with mock.patch("channel_tips.product_link", return_value=""):
            for n in range(6):
                self.run_day(n)
        self.assertEqual(len(self.sent), 4)                   # the product post waits for a listed product
        self.assertFalse(any("Pet Expense" in t for _c, t in self.sent))

    def test_quiet_hours_kill_switch_budget(self):
        self.on()
        night = dt.datetime(2026, 12, 15, 20, 0, tzinfo=dt.timezone.utc)   # 01:30 IST
        self.assertEqual(channel_queue.run(self.db, night, self.send, env={}), [])
        with mock.patch.object(guardrails, "automation_allowed", return_value=False):
            self.assertEqual(self.run_day(0), [])
        with mock.patch("public_channel.claim", return_value="cap"):
            self.assertEqual(self.run_day(0), [])
        self.assertEqual(self.sent, [])
        self.assertEqual(len(self.run_day(0)), 1)

    def test_failed_send_never_retried(self):
        self.on()
        channel_queue.run(self.db, DAY, lambda c, t: False, env={})
        self.assertEqual(len(self.run_day(1)), 1)
        self.assertTrue(self.sent[0][1].startswith("Tip 2:"))
        with channel_queue.connect(self.db) as conn:
            states = [r[0] for r in conn.execute("SELECT state FROM channel_queue ORDER BY ts")]
        self.assertEqual(states[0], "uncertain")
        self.assertNotIn("Tip 1:", " ".join(t for _c, t in self.sent))

    def test_owner_rejected_draft_never_sent(self):
        self.on()
        aid = guardrails.request_approval("channel_post", "Channel post 1",
                                          "CHANNEL POST 1 ()\n\nTip 1: Write each cost on the same day you pay it.",
                                          db_path=self.db)
        guardrails.decide(aid, False, self.db)
        self.run_day(0)
        self.assertTrue(self.sent[0][1].startswith("Tip 2:"))

    def preview(self):
        ctx = {"chat_id": SAMPLE_CHAT_ID, "db_path": self.db, "now": DAY}
        with mock.patch.dict(os.environ, {"TELEGRAM_CHAT_ID": str(SAMPLE_CHAT_ID)}), \
                mock.patch.object(telegram_inbox, "build_plugin_ctx", return_value=ctx):
            return telegram_inbox.call_plugins("/channel preview", "t", SAMPLE_CHAT_ID, db_path=self.db, now=DAY)

    def test_preview_shows_next_three_and_sends_nothing(self):
        handled, reply = self.preview()
        self.assertTrue(handled)
        text = reply["text"]
        self.assertIn("channel set cheyaledu", text)
        self.assertIn("1. Tip 1:", text)
        self.assertIn("2. Tip 2:", text)
        self.assertIn("3. Tip 3 for pet owners", text)
        self.assertIn("utm_source=channel", text)
        self.assertNotIn("4.", text)
        self.assertEqual(self.sent, [])

    def test_status_has_queue_line_max_five_lines(self):
        ctx = {"chat_id": SAMPLE_CHAT_ID, "db_path": self.db, "now": DAY}
        with mock.patch.dict(os.environ, {"TELEGRAM_CHAT_ID": str(SAMPLE_CHAT_ID)}), \
                mock.patch.object(telegram_inbox, "build_plugin_ctx", return_value=ctx):
            handled, reply = telegram_inbox.call_plugins("/channel status", "t", SAMPLE_CHAT_ID, db_path=self.db,
                                                         now=DAY)
        self.assertIn("Queue posts: 5 waiting", reply["text"])
        self.assertLessEqual(len(reply["text"].splitlines()), 5)


if __name__ == "__main__":
    unittest.main()
