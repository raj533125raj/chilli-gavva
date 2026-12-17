"""Q4-D-1: the pinned welcome post: a simple-words draft, owner yes/no (Todo yes welcome / /channel welcome yes),
posted + pinned once only when /channel is set and the switch is ON. Fake Telegram only."""
import datetime as dt
import os
import tempfile
import unittest
from unittest import mock

import channel_queue
import channel_welcome
import gumroad_autolist as auto
import sell_ready
import telegram_inbox

DAY = dt.datetime(2026, 12, 18, 6, 0, tzinfo=dt.timezone.utc)          # 11:30 IST
OWNER = int("1234" "5678")


class Welcome(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = os.path.join(tmp.name, "robot.db")
        self.sent, self.pinned = [], []
        self.enterContext(mock.patch.dict(os.environ, {"TELEGRAM_CHAT_ID": str(OWNER)}))
        self.enterContext(mock.patch("channel_tips.product_link", return_value=""))

    def send(self, channel, text):
        self.sent.append((channel, text))
        return {"ok": True, "result": {"message_id": 77}}

    def pin(self, channel, message_id):
        self.pinned.append((channel, message_id))
        return {"ok": True}

    def owner(self, text):
        ctx = {"chat_id": OWNER, "db_path": self.db, "now": DAY}
        with mock.patch.object(telegram_inbox, "build_plugin_ctx", return_value=ctx):
            handled, reply = telegram_inbox.call_plugins(text, "t", OWNER, db_path=self.db, now=DAY)
        self.assertTrue(handled, text)
        return reply["text"]

    def on(self):
        auto.put("public_channel", "@calm_templates", self.db)
        auto.put("enabled", True, self.db)
        auto.put("probe", {"ok": True}, self.db)

    def test_draft_is_simple_true_and_has_no_money(self):
        text = channel_welcome.text()
        self.assertLessEqual(len(text.splitlines()), 5)
        self.assertLessEqual(len(text), 600)
        self.assertFalse(sell_ready.check_money_text(text))
        self.assertNotRegex(text, r"http|@|[$₹]|guarantee|best|ADHD")
        self.assertIn("At most 3 posts a day.", text)                     # the real shared channel budget
        self.assertNotIn("night", text)            # listing posts do not wait for quiet hours: never promise it
        self.assertTrue(channel_queue.truth_ok(text.replace("\n", " ")[:280]))

    def test_owner_sees_the_draft_and_a_todo_row(self):
        reply = self.owner("/channel welcome")
        self.assertIn("Welcome post draft", reply)
        self.assertIn(channel_welcome.text(), reply)
        self.assertTrue(reply.rstrip().splitlines()[-1].startswith("Next: /channel welcome yes"))
        self.assertEqual(channel_welcome.todo_rows(self.db), [])   # lead 17 Dec: no channel yet -> no /todo row
        auto.put("public_channel", "@chilli_planners", self.db)
        rows = channel_welcome.todo_rows(self.db)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["yes"], "Todo yes welcome")
        self.assertIn("welcome post draft waiting", self.owner("/channel status"))
        self.assertLessEqual(len(self.owner("/channel status").splitlines()), 5)

    def test_nothing_posts_before_owner_yes_channel_and_switch(self):
        self.on()
        self.assertFalse(channel_welcome.run(self.db, DAY, self.send, self.pin, env={}))   # no owner yes
        auto.put("enabled", False, self.db)
        self.assertIn("OK", self.owner("Todo yes welcome"))
        self.assertEqual(channel_welcome.todo_rows(self.db), [])
        self.assertFalse(channel_welcome.run(self.db, DAY, self.send, self.pin, env={}))   # switch OFF
        auto.put("enabled", True, self.db)
        auto.put("public_channel", "", self.db)
        self.assertFalse(channel_welcome.run(self.db, DAY, self.send, self.pin, env={}))   # no channel
        self.assertEqual(self.sent, [])

    def test_yes_then_posted_and_pinned_once(self):
        self.on()
        self.owner("/channel welcome yes")
        self.assertTrue(channel_welcome.run(self.db, DAY, self.send, self.pin, env={}))
        self.assertFalse(channel_welcome.run(self.db, DAY + dt.timedelta(days=1), self.send, self.pin, env={}))
        self.assertEqual(self.sent, [("@calm_templates", channel_welcome.text())])
        self.assertEqual(self.pinned, [("@calm_templates", 77)])
        self.assertEqual(channel_welcome.state(self.db), "sent")
        self.assertIn("maarchanu", self.owner("Todo no welcome"))         # a sent post never changes
        self.assertIn("pinned", self.owner("/channel status"))

    def test_no_means_never_posted(self):
        self.on()
        self.assertIn("vaddu", self.owner("Todo no welcome"))
        self.assertFalse(channel_welcome.run(self.db, DAY, self.send, self.pin, env={}))
        self.assertEqual(self.sent, [])

    def test_queue_run_posts_the_approved_welcome_first(self):
        self.on()
        channel_welcome.decide(True, self.db, DAY)
        with mock.patch.object(channel_welcome, "run", wraps=channel_welcome.run) as welcome:
            channel_queue.run(self.db, DAY, lambda c, t: True, env={})
        welcome.assert_called_once()


if __name__ == "__main__":
    unittest.main()
