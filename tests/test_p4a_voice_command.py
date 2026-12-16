"""P4-A-1: owner voice note -> Media Inbox -> text -> normal command router (owner-only).

Fake audio, fake Telegram, fake Whisper / AI router: no network. The AI router (Gemini audio) is the
fallback when no Whisper key is set or Whisper is down; every heard note is saved in the Media Inbox.
"""
from __future__ import annotations

import io
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import telegram_inbox
import voice_command
import voice_notes

SAMPLE_CHAT_ID = int("1234" "5678")
VOICE = {"file_id": "voice-file", "duration": 3, "mime_type": "audio/ogg", "file_size": 9000}
KEYS = ("GROQ_API_KEY", "CF_API_TOKEN", "CF_ACCOUNT_ID", "GEMINI_API_KEY", "GEMINI_API_KEY_2")


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="p4a_"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.db = str(self.tmp / "robot.db")
        env = {k: "" for k in KEYS}
        env["TELEGRAM_CHAT_ID"] = str(SAMPLE_CHAT_ID)
        patch = mock.patch.dict(os.environ, env)
        patch.start()
        self.addCleanup(patch.stop)
        self.downloads = []
        self.router_calls = []

    def download(self, token, file_id, max_bytes=None):
        self.downloads.append(file_id)
        return b"OggS fake audio", None

    def router(self, said):
        def chat_audio(audio, mime, prompt="", db_path=None):
            self.router_calls.append((audio, mime, prompt))
            return said
        return chat_audio

    def media_rows(self):
        if not Path(self.db).exists():
            return []
        con = sqlite3.connect(self.db)
        try:
            return con.execute("SELECT kind, summary, raw_text FROM media_items").fetchall()
        except sqlite3.OperationalError:
            return []
        finally:
            con.close()

    def run_voice(self, env, said_router="/voice status", groq=None):
        sent = []

        def fake_call(token, method, params, opener=None, sleep_fn=None):
            sent.append((method, params))
            return {"ok": True, "result": {"message_id": len(sent)}}

        msg = {"message_id": 5, "chat": {"id": SAMPLE_CHAT_ID}, "from": {"id": SAMPLE_CHAT_ID}, "voice": dict(VOICE)}
        update = {"update_id": 700, "message": msg}
        calls = {"groq": groq} if groq else {}
        with mock.patch.dict(os.environ, env), mock.patch.object(telegram_inbox, "_call", side_effect=fake_call), \
                mock.patch("media_brain.download_telegram_file", side_effect=self.download), \
                mock.patch("llm_router.chat_audio", side_effect=self.router(said_router)), \
                mock.patch.object(voice_notes, "CALLS", calls):
            telegram_inbox.process_updates("test-token", str(SAMPLE_CHAT_ID), db_path=self.db, _worker_update=update)
        return [p.get("text", "") for m, p in sent if m == "sendMessage"]


class RouterFallbackTests(Base):
    def test_router_used_when_no_whisper_key(self):
        texts = self.run_voice({"GEMINI_API_KEY": "test-" + "gem"})
        self.assertEqual(len(texts), 1)
        self.assertTrue(texts[0].startswith("Nenu vinnadi: /voice status\n"), texts[0])
        self.assertIn("Voice notes: ON", texts[0])
        self.assertEqual(self.downloads, ["voice-file"])
        self.assertIn("ONLY the spoken words", self.router_calls[0][2])
        self.assertEqual(voice_notes.used_today(self.db), 1)

    def test_router_used_when_whisper_down_one_download(self):
        def groq_down(a, n, m, opener=None):
            raise urllib.error.URLError("down")
        texts = self.run_voice({"GROQ_API_KEY": "test-" + "groq", "GEMINI_API_KEY": "test-" + "gem"}, groq=groq_down)
        self.assertTrue(texts[0].startswith("Nenu vinnadi: /voice status"), texts[0])
        self.assertEqual(self.downloads, ["voice-file"])          # bytes shared, not downloaded twice
        self.assertEqual(len(self.router_calls), 1)

    def test_whisper_ok_router_not_called(self):
        texts = self.run_voice({"GROQ_API_KEY": "test-" + "groq", "GEMINI_API_KEY": "test-" + "gem"},
                               groq=lambda a, n, m, opener=None: "/voice status")
        self.assertTrue(texts[0].startswith("Nenu vinnadi: /voice status"))
        self.assertEqual(self.router_calls, [])

    def test_no_keys_at_all_is_honest(self):
        texts = self.run_voice({})
        self.assertEqual(len(texts), 1)
        self.assertIn("key ledu", texts[0])
        self.assertIn("GEMINI_API_KEY", texts[0])
        self.assertEqual(self.downloads, [])
        self.assertEqual(self.media_rows(), [])

    def test_router_empty_or_blocked_is_honest(self):
        for said in ("", None, "blocked_by_guard: x"):
            self.router_calls.clear()
            texts = self.run_voice({"GEMINI_API_KEY": "test-" + "gem"}, said_router=said)
            self.assertEqual(len(texts), 1)
            self.assertIn("down undi", texts[0])
            self.assertNotIn("Nenu vinnadi", texts[0])

    def test_switch_off_never_downloads(self):
        voice_notes.set_on(False, self.db)
        texts = self.run_voice({"GEMINI_API_KEY": "test-" + "gem"})
        self.assertIn("OFF", texts[0])
        self.assertEqual(self.downloads, [])
        self.assertEqual(self.router_calls, [])

    def test_router_text_cleaned(self):
        self.assertEqual(voice_command._clean_router_text('Transcript: "status   chupinchu"\n'), "status chupinchu")


class MediaInboxTests(Base):
    def test_heard_note_saved_in_media_inbox(self):
        self.run_voice({"GEMINI_API_KEY": "test-" + "gem"}, said_router="robot ela undi")
        rows = self.media_rows()
        self.assertEqual(len(rows), 1)
        kind, summary, raw = rows[0]
        self.assertEqual(kind, "voice")
        self.assertIn("robot ela undi", summary)
        self.assertEqual(raw, "robot ela undi")

    def test_other_chat_never_heard(self):
        sent = []
        update = {"update_id": 701, "message": {"message_id": 6, "chat": {"id": int("999" "222")}, "voice": dict(VOICE)}}
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "test-" + "gem"}), \
                mock.patch.object(telegram_inbox, "_call", side_effect=lambda *a, **k: sent.append(a) or {"ok": True}), \
                mock.patch("media_brain.download_telegram_file", side_effect=self.download), \
                mock.patch("llm_router.chat_audio", side_effect=self.router("x")):
            telegram_inbox.process_updates("test-token", str(SAMPLE_CHAT_ID), db_path=self.db, _worker_update=update)
        self.assertEqual(sent, [])
        self.assertEqual(self.downloads, [])
        self.assertEqual(self.router_calls, [])


if __name__ == "__main__":
    unittest.main()
