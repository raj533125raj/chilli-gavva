"""CUB-1: owner voice notes -> free speech-to-text -> handled exactly like the same typed message.

Providers and Telegram are fake (no network). The reply's first line is "Nenu vinnadi: ...".
"""
from __future__ import annotations

import io
import json
import os
import re
import shutil
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import telegram_inbox
import voice_notes

SAMPLE_CHAT_ID = int("1234" "5678")
FAKE_KEY = "test-" + "groq"
VOICE = {"file_id": "voice-file", "duration": 4, "mime_type": "audio/ogg", "file_size": 20000}


class FakeHTTP:
    """Records requests; answers like Groq / Cloudflare Whisper."""

    def __init__(self, text="status chupinchu", fail=()):
        self.text, self.fail, self.requests = text, set(fail), []

    def __call__(self, req, timeout=None):
        self.requests.append(req)
        if any(name in req.full_url for name in self.fail):
            raise urllib.error.URLError("down")
        if "groq" in req.full_url:
            body = {"text": self.text}
        else:
            body = {"success": True, "result": {"text": self.text}}
        return io.BytesIO(json.dumps(body).encode())


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="cub1_"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.db = str(self.tmp / "robot.db")
        env = {k: "" for k in ("GROQ_API_KEY", "CF_API_TOKEN", "CF_ACCOUNT_ID")}
        env["TELEGRAM_CHAT_ID"] = str(SAMPLE_CHAT_ID)
        patch = mock.patch.dict(os.environ, env)
        patch.start()
        self.addCleanup(patch.stop)
        self.downloads = []

    def download(self, token, file_id, max_bytes=None):
        self.downloads.append((file_id, max_bytes))
        return b"OggS fake audio", None


class TranscribeTests(Base):
    def test_no_key_is_honest(self):
        text, problem = voice_notes.to_text("t", VOICE, db_path=self.db, download=self.download)
        self.assertIsNone(text)
        self.assertIn("key ledu", problem)
        self.assertEqual(self.downloads, [])

    def test_groq_first_with_multipart_whisper(self):
        http = FakeHTTP("Telugu lo cheppina maata")
        with mock.patch.dict(os.environ, {"GROQ_API_KEY": FAKE_KEY, "CF_API_TOKEN": "cf", "CF_ACCOUNT_ID": "acc"}):
            text, problem = voice_notes.to_text("t", VOICE, db_path=self.db, download=self.download, opener=http)
        self.assertEqual((text, problem), ("Telugu lo cheppina maata", None))
        self.assertEqual(len(http.requests), 1)
        req = http.requests[0]
        self.assertIn("api.groq.com/openai/v1/audio/transcriptions", req.full_url)
        self.assertIn(b'name="model"\r\n\r\nwhisper-large-v3', req.data)
        self.assertIn(b"OggS fake audio", req.data)
        self.assertEqual(self.downloads, [("voice-file", voice_notes.MAX_BYTES)])

    def test_cloudflare_when_groq_down(self):
        http = FakeHTTP("list", fail=("groq",))
        with mock.patch.dict(os.environ, {"GROQ_API_KEY": FAKE_KEY, "CF_API_TOKEN": "cf", "CF_ACCOUNT_ID": "acc"}):
            text, _ = voice_notes.to_text("t", VOICE, db_path=self.db, download=self.download, opener=http)
        self.assertEqual(text, "list")
        self.assertIn("/ai/run/@cf/openai/whisper-large-v3-turbo", http.requests[1].full_url)
        self.assertIn('"audio"', http.requests[1].data.decode())

    def test_all_down_is_honest(self):
        http = FakeHTTP(fail=("groq", "cloudflare"))
        with mock.patch.dict(os.environ, {"GROQ_API_KEY": FAKE_KEY, "CF_API_TOKEN": "cf", "CF_ACCOUNT_ID": "acc"}):
            text, problem = voice_notes.to_text("t", VOICE, db_path=self.db, download=self.download, opener=http)
        self.assertIsNone(text)
        self.assertIn("down", problem)

    def test_too_big_never_downloaded(self):
        with mock.patch.dict(os.environ, {"GROQ_API_KEY": FAKE_KEY}):
            text, problem = voice_notes.to_text("t", dict(VOICE, file_size=6 * 1024 * 1024), db_path=self.db,
                                                download=self.download, opener=FakeHTTP())
        self.assertIsNone(text)
        self.assertIn("5 MB", problem)
        self.assertEqual(self.downloads, [])

    def test_switch_off_and_daily_limit(self):
        with mock.patch.dict(os.environ, {"GROQ_API_KEY": FAKE_KEY}):
            voice_notes.set_on(False, self.db)
            self.assertIn("OFF", voice_notes.to_text("t", VOICE, db_path=self.db, download=self.download)[1])
            voice_notes.set_on(True, self.db)
            with mock.patch.object(voice_notes, "MAX_PER_DAY", 1):
                self.assertEqual(voice_notes.to_text("t", VOICE, db_path=self.db, download=self.download,
                                                     opener=FakeHTTP())[0], "status chupinchu")
                self.assertIn("limit", voice_notes.to_text("t", VOICE, db_path=self.db, download=self.download)[1])


class InboxTests(Base):
    """A real voice update through telegram_inbox.process_updates; only HTTP and the download are fake."""

    def run_voice(self, said, fail=(), keys=True, extra=None):
        sent = []

        def fake_call(token, method, params, opener=None, sleep_fn=None):
            sent.append((method, params))
            return {"ok": True, "result": {"message_id": len(sent)}}

        msg = {"message_id": 5, "chat": {"id": SAMPLE_CHAT_ID}, "from": {"id": SAMPLE_CHAT_ID}, "voice": dict(VOICE)}
        msg.update(extra or {})
        update = {"update_id": 900, "message": msg}
        env = {name: "" for name in os.environ if name.endswith("_API_KEY")}      # a real key of this computer is not part of the question
        env.update({"GROQ_API_KEY": FAKE_KEY} if keys else {})
        http = FakeHTTP(said, fail)
        with mock.patch.dict(os.environ, env), mock.patch.object(telegram_inbox, "_call", side_effect=fake_call), \
                mock.patch("media_brain.download_telegram_file", side_effect=self.download), \
                mock.patch.object(voice_notes, "CALLS", {"groq": lambda a, n, m, opener=None:
                                                         voice_notes._groq(a, n, m, opener=http)}):
            handled = telegram_inbox.process_updates("test-token", str(SAMPLE_CHAT_ID), db_path=self.db,
                                                     _worker_update=update)
        return handled, [p.get("text", "") for m, p in sent if m == "sendMessage"]

    def test_voice_command_answered_like_typed_with_heard_line_first(self):
        handled, texts = self.run_voice("/voice status")
        self.assertEqual(handled, 1)
        self.assertEqual(len(texts), 1)
        self.assertTrue(texts[0].startswith("Nenu vinnadi: /voice status\n"), texts[0])
        self.assertIn("Voice notes: ON", texts[0])
        # the same typed text gives the same answer (without the heard line)
        with mock.patch.dict(os.environ, {"GROQ_API_KEY": FAKE_KEY}), \
                mock.patch.object(telegram_inbox, "send_text", return_value=True):
            typed = telegram_inbox.call_plugins("/voice status", "test-token", SAMPLE_CHAT_ID, db_path=self.db)[1]
        self.assertEqual(texts[0].split("\n", 1)[1], typed["text"])
        self.assertIn("Speech-to-text: Groq", typed["text"])

    def run_typed(self, text):
        sent = []

        def fake_call(token, method, params, opener=None, sleep_fn=None):
            sent.append((method, params))
            return {"ok": True, "result": {"message_id": len(sent)}}

        update = {"update_id": 950, "message": {"message_id": 7, "chat": {"id": SAMPLE_CHAT_ID},
                                                "from": {"id": SAMPLE_CHAT_ID}, "text": text}}
        with mock.patch.dict(os.environ, {"GROQ_API_KEY": FAKE_KEY}), \
                mock.patch.object(telegram_inbox, "_call", side_effect=fake_call):
            telegram_inbox.process_updates("test-token", str(SAMPLE_CHAT_ID), db_path=self.db, _worker_update=update)
        return [p.get("text", "") for m, p in sent if m == "sendMessage"]

    def test_voice_talk_same_as_typed(self):
        for said in ("robot ela undi", "/pictures"):
            _, texts = self.run_voice(said)
            typed = self.run_typed(said)
            self.assertEqual(texts[0].splitlines()[0], "Nenu vinnadi: " + said)
            # /status holds the current clock: it can tick between the spoken and the typed call (GitHub, 23 Dec).
            no_clock = lambda rows: [re.sub(r"(?:Last run|Chivari pani): [^·\n]*", "Last run: <time> ", row) for row in rows]
            self.assertEqual(no_clock([texts[0].split("\n", 1)[1]] + texts[1:]), no_clock(typed), said)

    def test_no_key_one_honest_line(self):
        _, texts = self.run_voice("x", keys=False)
        self.assertEqual(len(texts), 1)
        self.assertIn("key ledu", texts[0])
        self.assertNotIn("Nenu vinnadi", texts[0])

    def test_provider_down_one_honest_line(self):
        _, texts = self.run_voice("x", fail=("groq",))
        self.assertEqual(len(texts), 1)
        self.assertIn("down", texts[0])

    def test_other_chat_ignored(self):
        sent = []
        update = {"update_id": 901, "message": {"message_id": 6, "chat": {"id": int("999" "222")}, "voice": dict(VOICE)}}
        with mock.patch.dict(os.environ, {"GROQ_API_KEY": FAKE_KEY}), \
                mock.patch.object(telegram_inbox, "_call", side_effect=lambda *a, **k: sent.append(a) or {"ok": True}), \
                mock.patch("media_brain.download_telegram_file", side_effect=self.download):
            telegram_inbox.process_updates("test-token", str(SAMPLE_CHAT_ID), db_path=self.db, _worker_update=update)
        self.assertEqual(sent, [])
        self.assertEqual(self.downloads, [])

    def test_heard_line_only_once(self):
        with mock.patch("owner_talk.answer", return_value={"text": "ok"}):
            self.run_voice("hello robot")
        self.assertIsNone(voice_notes.take_heard())


class SwitchPluginTests(Base):
    def test_voice_off_on_through_call_plugins(self):
        with mock.patch.object(telegram_inbox, "send_text", return_value=True):
            reply = telegram_inbox.call_plugins("/voice off", "test-token", SAMPLE_CHAT_ID, db_path=self.db)[1]
            self.assertIn("Voice notes: OFF", reply["text"])
            self.assertFalse(voice_notes.is_on(self.db))
            reply = telegram_inbox.call_plugins("/voice on", "test-token", SAMPLE_CHAT_ID, db_path=self.db)[1]
            self.assertIn("Voice notes: ON", reply["text"])
        self.assertTrue(voice_notes.is_on(self.db))


if __name__ == "__main__":
    unittest.main()
