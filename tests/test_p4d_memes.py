"""P4-D-1: meme channel gaps — /meme then forward (10 min window), /meme stats, 1-3 a day, OFF until set."""
from __future__ import annotations

import datetime as dt
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

import meme_channel
import telegram_inbox
import test_cuc1_memes as cuc1_memes_tests
from test_cuc1_memes import NOON, SAMPLE_CHAT_ID, Base, png
from tests.only_own import only_own_tests


class Limits(Base):
    def test_default_three_max_three(self):
        self.assertEqual(meme_channel.per_day(self.db), 3)
        meme_channel.put("per_day", 20, self.db)
        self.assertEqual(meme_channel.per_day(self.db), 3)
        meme_channel.put("per_day", 0, self.db)
        self.assertEqual(meme_channel.per_day(self.db), 1)

    def test_off_until_channel_set(self):
        meme_channel.add(png(1), self.db, self.products, NOON)
        self.assertEqual(self.run_at(NOON), "no_channel")
        self.assertEqual(self.posts, [])

    def test_never_more_than_three_a_day(self):
        for i in range(6):
            meme_channel.add(png(i), self.db, self.products, NOON)
        meme_channel.put("channel", "@my_memes", self.db)
        results = [self.run_at(NOON + dt.timedelta(hours=2 * h)) for h in range(5)]
        self.assertEqual(results.count("posted"), 3)
        self.assertEqual(len(self.posts), 3)

    def test_arm_window(self):
        meme_channel.arm(self.db, NOON)
        self.assertTrue(meme_channel.armed(self.db, NOON + dt.timedelta(minutes=9)))
        self.assertFalse(meme_channel.armed(self.db, NOON + dt.timedelta(minutes=11)))
        self.assertFalse(meme_channel.armed(str(self.tmp / "other.db"), NOON))

    def test_stats_text(self):
        for i in range(4):
            meme_channel.add(png(i), self.db, self.products, NOON)
        meme_channel.put("channel", "@my_memes", self.db)
        self.run_at(NOON)
        text = meme_channel.stats_text(self.db, NOON + dt.timedelta(hours=1))
        self.assertIn("ee roju 1/3", text)
        self.assertIn("7 rojullo 1", text)
        self.assertIn("Waiting 3 (~1 rojulu", text)
        self.assertLessEqual(len(text.splitlines()), 5)


@only_own_tests
class Forwarding(cuc1_memes_tests.TelegramTests):
    def test_meme_then_forwarded_photo_is_saved(self):
        texts, _ = self.inbox({"text": "/meme"})
        self.assertIn("10 min", texts[0])
        texts, brain = self.inbox({"photo": self.PHOTO, "forward_origin": {"type": "channel"}})
        brain.assert_not_called()
        self.assertIn("Meme save chesanu (waiting 1)", texts[0])

    def test_unarmed_plain_photo_goes_to_photo_brain(self):
        texts, _brain = self.inbox({"photo": self.PHOTO})          # a normal photo keeps its normal path
        self.assertNotIn("Meme save", texts[0])
        self.assertEqual(meme_channel.counts(self.db)["waiting"], 0)

    def test_window_closes(self):
        self.inbox({"text": "/meme"})
        meme_channel.put("armed_until", "2000-01-01T00:00:00Z", self.db)
        texts, _brain = self.inbox({"photo": self.PHOTO})
        self.assertNotIn("Meme save", texts[0])
        self.assertEqual(meme_channel.counts(self.db)["waiting"], 0)

    def test_meme_stats_command(self):
        with mock.patch.object(telegram_inbox, "send_text", return_value=True):
            for cmd in ("/meme stats", "/memes stats", "meme stats"):
                handled, reply = telegram_inbox.call_plugins(cmd, "t", SAMPLE_CHAT_ID, db_path=self.db)
                self.assertTrue(handled, cmd)
                self.assertIn("Meme stats:", reply["text"])
                self.assertIn("set cheyaledu (OFF)", reply["text"])

    def test_other_chat_cannot_arm(self):
        sent = []
        msg = {"message_id": 3, "chat": {"id": int("999" "333")}, "text": "/meme"}
        with mock.patch.object(telegram_inbox, "_call", side_effect=lambda *a, **k: sent.append(a) or {"ok": True}):
            telegram_inbox.process_updates("test-token", str(SAMPLE_CHAT_ID), db_path=self.db,
                                           _worker_update={"update_id": 79, "message": msg})
        self.assertFalse(meme_channel.armed(self.db))


if __name__ == "__main__":
    unittest.main()
