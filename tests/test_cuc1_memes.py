"""CUC-1: owner memes -> private store -> owner's meme channel on a schedule. Telegram is fake."""
from __future__ import annotations

import datetime as dt
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import meme_channel
import telegram_inbox

SAMPLE_CHAT_ID = int("1234" "5678")
# 14:00 IST on a weekday: not quiet hours
NOON = dt.datetime(2026, 12, 9, 8, 30, tzinfo=dt.timezone.utc)


def png(seed):
    """A small real PNG; each seed gives different bytes."""
    try:
        from PIL import Image
        buf = io.BytesIO()
        Image.new("RGB", (8, 8), (seed % 256, 10, 20)).save(buf, "PNG")
        return buf.getvalue()
    except ImportError:
        return b"\x89PNG\r\n\x1a\n" + bytes([seed % 256]) * 64


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="cuc1_"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.db = str(self.tmp / "robot.db")
        self.products = self.tmp / "products"
        self.products.mkdir()
        patch = mock.patch.dict(os.environ, {"TELEGRAM_CHAT_ID": str(SAMPLE_CHAT_ID),
                                             "CHILLI_PRODUCTS_DIR": str(self.products),
                                             "CHILLI_MARKETING_DIR": str(self.tmp / "marketing")})
        patch.start()
        self.addCleanup(patch.stop)
        self.posts = []

    def send(self, target, path, caption):
        self.posts.append((target, Path(path).read_bytes()))
        return True

    def run_at(self, now):
        return meme_channel.run(self.send, self.db, str(self.products), now)


class StoreAndScheduleTests(Base):
    def test_private_store_caps_and_never_twice(self):
        self.assertEqual(meme_channel.add(png(1), self.db, self.products, NOON), "added")
        self.assertEqual(meme_channel.add(png(1), self.db, self.products, NOON), "duplicate")
        self.assertEqual(meme_channel.add(b"not an image at all", self.db, self.products, NOON), "not_image")
        self.assertEqual(meme_channel.add(b"\x89PNG\r\n\x1a\n" + b"0" * meme_channel.MAX_IMAGE_BYTES,
                                          self.db, self.products, NOON), "too_big")
        stored = list((self.products / ".memes").iterdir())
        self.assertEqual(len(stored), 1)
        with mock.patch.object(meme_channel, "MAX_STORE_BYTES", len(png(1)) + 10):
            self.assertEqual(meme_channel.add(png(2), self.db, self.products, NOON), "store_full")

    def test_posts_one_per_run_spaced_daily_limit_quiet_hours(self):
        for i in range(8):
            meme_channel.add(png(i), self.db, self.products, NOON)
        self.assertEqual(self.run_at(NOON), "no_channel")
        meme_channel.put("channel", "@my_memes", self.db)
        meme_channel.put("per_day", 3, self.db)
        self.assertEqual(self.run_at(NOON), "posted")
        self.assertEqual(self.run_at(NOON + dt.timedelta(minutes=30)), "spacing")
        self.assertEqual(self.run_at(NOON + dt.timedelta(hours=2)), "posted")
        self.assertEqual(self.run_at(NOON + dt.timedelta(hours=4)), "later")       # the third one is for the evening (lead push146)
        self.assertEqual(self.run_at(NOON + dt.timedelta(hours=7)), "posted")
        self.assertEqual(self.run_at(NOON + dt.timedelta(hours=7, minutes=30)), "limit")
        # 23:00 IST is quiet
        self.assertEqual(self.run_at(dt.datetime(2026, 12, 9, 17, 30, tzinfo=dt.timezone.utc)), "quiet")
        self.assertEqual(self.run_at(NOON + dt.timedelta(days=1)), "posted")
        self.assertEqual(len(self.posts), 4)
        self.assertEqual({t for t, _ in self.posts}, {"@my_memes"})
        self.assertEqual(len({data for _, data in self.posts}), 4)        # never the same image twice
        self.assertEqual(self.posts[0][1], png(0))                       # oldest first
        # posted files are deleted; their hashes stay, so re-sending a posted meme is refused
        self.assertEqual(len(list((self.products / ".memes").iterdir())), 4)
        self.assertEqual(meme_channel.add(png(0), self.db, self.products, NOON), "duplicate")

    def test_off_switch_and_failed_send_is_never_sent_twice(self):
        meme_channel.add(png(1), self.db, self.products, NOON)
        meme_channel.add(png(2), self.db, self.products, NOON)
        meme_channel.put("channel", "@my_memes", self.db)
        meme_channel.put("on", False, self.db)
        self.assertEqual(self.run_at(NOON), "off")
        meme_channel.put("on", True, self.db)
        self.assertEqual(meme_channel.run(lambda *a: False, self.db, str(self.products), NOON), "send_failed")
        self.assertEqual(meme_channel.counts(self.db, NOON)["waiting"], 1)      # Y6-D: the lost one may be in the channel already
        self.assertEqual(self.run_at(NOON), "posted")
        self.assertEqual(self.posts[-1][1], png(2))

    def test_kill_switch_stops_posting(self):
        meme_channel.add(png(1), self.db, self.products, NOON)
        meme_channel.put("channel", "@my_memes", self.db)
        with mock.patch("guardrails.is_killed", return_value=True):
            self.assertEqual(self.run_at(NOON), "paused")
        self.assertEqual(self.posts, [])


class TelegramTests(Base):
    """Through the real inbox with fake Telegram calls."""

    def inbox(self, message, now=None):
        sent = []
        files = {"photo-big": png(7), "photo-small": png(8), "doc-img": png(9)}

        def fake_call(token, method, params, opener=None, sleep_fn=None):
            sent.append((method, params.get("text", "")))
            return {"ok": True, "result": {"message_id": len(sent)}}

        def fake_download(token, file_id, max_bytes=None):
            return files.get(file_id), (None if file_id in files else "missing")

        msg = {"message_id": 3, "chat": {"id": SAMPLE_CHAT_ID}, "from": {"id": SAMPLE_CHAT_ID}}
        msg.update(message)
        with mock.patch.object(telegram_inbox, "_call", side_effect=fake_call), \
                mock.patch("media_brain.download_telegram_file", side_effect=fake_download), \
                mock.patch("media_brain.process_photo", return_value=("photo brain", [], 0)) as brain:
            telegram_inbox.process_updates("test-token", str(SAMPLE_CHAT_ID), db_path=self.db,
                                           _worker_update={"update_id": 77, "message": msg})
        return [t for m, t in sent if m == "sendMessage"], brain

    PHOTO = [{"file_id": "photo-small", "file_size": 100, "width": 90},
             {"file_id": "photo-big", "file_size": 900, "width": 800}]

    def test_photo_with_meme_caption_is_saved(self):
        texts, brain = self.inbox({"photo": self.PHOTO, "caption": "/meme"})
        self.assertIn("Meme save chesanu (waiting 1)", texts[0])
        brain.assert_not_called()
        self.assertFalse((self.products / ".memes").exists())           # lead push146: Telegram keeps the picture, the robot only its id
        with meme_channel.connect(self.db) as conn:
            self.assertEqual(conn.execute("SELECT file FROM meme_queue").fetchall(), [("tg:photo-big",)])     # the biggest photo size

    def test_memes_mode_takes_plain_and_forwarded_photos(self):
        texts, brain = self.inbox({"photo": self.PHOTO})
        self.assertNotIn("Meme save", " ".join(texts))                  # mode OFF: photos go to their usual place
        self.assertFalse((self.products / ".memes").exists())
        with mock.patch.object(telegram_inbox, "send_text", return_value=True):
            reply = telegram_inbox.call_plugins("/memes mode on", "t", SAMPLE_CHAT_ID, db_path=self.db)[1]
        self.assertIn("memes mode ON", reply["text"])
        texts, brain = self.inbox({"photo": self.PHOTO, "forward_origin": {"type": "channel"}})
        brain.assert_not_called()
        self.assertIn("Meme save", texts[0])
        texts, _ = self.inbox({"document": {"file_id": "doc-img", "mime_type": "image/png", "file_size": 50}})
        self.assertIn("waiting 2", texts[0])

    def test_channel_limit_status_commands(self):
        with mock.patch.object(telegram_inbox, "send_text", return_value=True):
            call = lambda text: telegram_inbox.call_plugins(text, "t", SAMPLE_CHAT_ID, db_path=self.db)[1]["text"]
            self.assertIn("@name ivvandi", call("/memechannel memes"))
            self.assertIn("@my_memes", call("/memechannel @My_Memes"))
            # P4-D-1: owner target is 1-3 memes a day, so the cap is 3 (was 20); still clamps both ways.
            self.assertIn("ee roju 0/2", call("/memes limit 2"))
            self.assertIn("ee roju 0/5", call("/memes limit 99"))
            self.assertIn("Memes: OFF", call("/memes off"))
            status = call("/memes status")
        self.assertLessEqual(len(status.splitlines()), 5)
        self.assertEqual(meme_channel.channel(self.db), "@my_memes")

    def test_other_chat_cannot_add(self):
        sent = []
        msg = {"message_id": 3, "chat": {"id": int("999" "333")}, "photo": self.PHOTO, "caption": "/meme"}
        with mock.patch.object(telegram_inbox, "_call", side_effect=lambda *a, **k: sent.append(a) or {"ok": True}):
            telegram_inbox.process_updates("test-token", str(SAMPLE_CHAT_ID), db_path=self.db,
                                           _worker_update={"update_id": 78, "message": msg})
        self.assertEqual(sent, [])
        self.assertFalse((self.products / ".memes").exists())

    def test_automatic_run_posts_to_owner_channel(self):
        meme_channel.add(png(3), self.db, self.products, NOON)
        meme_channel.put("channel", "@my_memes", self.db)
        photos = []
        with mock.patch.object(telegram_inbox, "send_photo",
                               side_effect=lambda token, chat, path, caption="": photos.append(chat) or True):
            # the same call _automatic_run makes
            meme_channel.run(lambda target, path, text: telegram_inbox.send_photo("t", target, path, caption=text),
                             self.db, None, NOON)
        self.assertEqual(photos, ["@my_memes"])


if __name__ == "__main__":
    unittest.main()
