"""Q4-C-1: the buyer channel's first 14 posts: a tip + ONE real product each (the verified listed link, utm
channel), no money amounts, queued; nothing posts until /channel @name is set AND the Autolist switch is ON.
Fake sender only."""
import datetime as dt
import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import channel_queue
import gumroad_autolist as auto
import sell_ready

ROOT = Path(__file__).resolve().parent.parent
FIRST14 = ROOT / "cowork_content" / "channel_posts_q4_first14.json"
DAY = dt.datetime(2026, 12, 18, 6, 0, tzinfo=dt.timezone.utc)          # 11:30 IST
# The 9 products on the public store page (live read 16 Dec 2026, cowork-out5 live-snapshot).
STORE_PAGE = {"pack-167", "pack-165", "pack-110", "pack-36", "pack-39", "pack-37", "pack-31", "pack-90", "pack-35"}


def link_for(codes, db=None):
    code = codes[0] if codes else ""
    return f"https://example.gumroad.com/l/{code}?utm_source=channel" if code in STORE_PAGE else ""


class First14(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = os.path.join(tmp.name, "robot.db")
        self.sent = []
        self.enterContext(mock.patch("channel_tips.product_link", side_effect=link_for))

    def send(self, channel, text):
        self.sent.append((channel, text))
        return True

    def run_day(self, n):
        return channel_queue.run(self.db, DAY + dt.timedelta(days=n), self.send, env={})

    def test_fourteen_posts_tip_plus_one_real_product_no_money(self):
        posts = channel_queue.load((FIRST14,))
        self.assertEqual(len(posts), 14)
        self.assertEqual([p["n"] for p in posts], list(range(1, 15)))
        self.assertEqual(len({p["text"] for p in posts}), 14)
        for post in posts:
            self.assertTrue(post["text"].startswith("Tip %d" % post["n"]))
            self.assertEqual(len(post["codes"]), 1)
            self.assertIn(post["codes"][0], STORE_PAGE)           # a real product, visible on the store page
            self.assertTrue(post["always"])
            self.assertTrue(channel_queue.truth_ok(post["text"]), post["text"])
            self.assertFalse(sell_ready.check_money_text(post["text"]))
            self.assertNotRegex(post["text"], r"[$₹€£]|\bUSD\b|\bINR\b|http|@")
            final = channel_queue.compose(post, link_for(post["codes"]))
            self.assertLessEqual(len(final), channel_queue.MAX_CHARS + 120)
        self.assertEqual(channel_queue.SOURCES[0], FIRST14)        # queued first

    def test_nothing_posts_until_channel_set_and_switch_on(self):
        for n in range(3):
            self.assertEqual(self.run_day(n), [])                  # no channel, switch off
        auto.put("public_channel", "@calm_templates", self.db)
        self.assertEqual(self.run_day(3), [])                      # channel set, switch still OFF
        auto.put("public_channel", "", self.db)
        auto.put("enabled", True, self.db)
        auto.put("probe", {"ok": True}, self.db)
        self.assertEqual(self.run_day(4), [])                      # switch ON, no channel
        self.assertEqual(self.sent, [])
        auto.put("public_channel", "@calm_templates", self.db)
        self.assertEqual(len(self.run_day(5)), 1)                  # both: the first post goes out
        self.assertTrue(self.sent[0][1].startswith("Tip 1 for pet owners"))

    def test_fourteen_days_fourteen_posts_each_with_its_product_link(self):
        auto.put("public_channel", "@calm_templates", self.db)
        auto.put("enabled", True, self.db)
        auto.put("probe", {"ok": True}, self.db)
        for n in range(14):
            self.run_day(n)
            self.run_day(n)                                        # a second run the same day sends nothing
        texts = [t for _c, t in self.sent]
        self.assertEqual(len(texts), 14)
        for n, text in enumerate(texts, 1):
            self.assertTrue(text.startswith("Tip %d" % n), text)
            links = re.findall(r"https://\S+", text)
            self.assertEqual(len(links), 1)
            self.assertIn("utm_source=channel", links[0])
        self.assertEqual(channel_queue.status_line(self.db).split(";")[0].split(", ")[1], "14 sent")

    def test_post_waits_while_its_product_is_not_listed(self):
        auto.put("public_channel", "@calm_templates", self.db)
        auto.put("enabled", True, self.db)
        auto.put("probe", {"ok": True}, self.db)
        unlisted = lambda codes, db=None: "" if codes == ["pack-31"] else link_for(codes)  # noqa: E731
        with mock.patch("channel_tips.product_link", side_effect=unlisted):
            self.run_day(0)
        self.assertTrue(self.sent[0][1].startswith("Tip 2 for freelancers"))
        self.run_day(1)                                            # listed again: the pet tip goes out now
        self.assertTrue(self.sent[1][1].startswith("Tip 1 for pet owners"))

    def test_preview_shows_the_first_three_with_links(self):
        text = channel_queue.preview_text(self.db)
        self.assertIn("1. Tip 1 for pet owners", text)
        self.assertIn("3. Tip 3 for students", text)
        self.assertEqual(text.count("utm_source=channel"), 3)
        self.assertIn("channel set cheyaledu", text)


if __name__ == "__main__":
    unittest.main()
