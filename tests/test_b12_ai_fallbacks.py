"""B12-H: AI fallbacks that answer: empty answer -> one retry, timeout -> next provider, all down -> non-AI answer;
/health names only the AI helper that is down today. Fake providers only (no network)."""
import datetime as dt
import io
import json
import os
import socket
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
os.environ.setdefault("CHILLI_TEST", "1")

import guardrails  # noqa: E402
import llm_router  # noqa: E402

KEYS = {"GROQ_API_KEY": "fixture-groq", "GEMINI_API_KEY": "fixture-gemini", "GEMINI_API_KEY_2": "",
        "OPENROUTER_API_KEY": "", "CLOUDFLARE_API_TOKEN": "", "CLOUDFLARE_ACCOUNT_ID": "", "FREELLMAPI_URL": "",
        "GITHUB_MODELS": "", "GITHUB_TOKEN": ""}


class Reply(io.BytesIO):
    def __init__(self, text):
        super().__init__(json.dumps({"choices": [{"message": {"content": text}}]}).encode())

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = str(Path(tmp.name) / "robot.db")
        guardrails.connect(self.db).close()
        env = mock.patch.dict(os.environ, KEYS)
        env.start()
        self.addCleanup(env.stop)
        self.calls = []

    def fake(self, answers):
        """answers: {'groq': [...], 'gemini': [...]}: text, '' (empty) or an exception, used in order."""
        def urlopen(req, timeout=None):
            name = "groq" if "groq" in req.full_url else "gemini" if "googleapis" in req.full_url else "other"
            self.calls.append((name, timeout))
            queue = answers.get(name) or [socket.timeout("slow")]
            item = queue.pop(0) if len(queue) > 1 else queue[0]
            if isinstance(item, BaseException):
                raise item
            return Reply(item)
        return mock.patch("urllib.request.urlopen", side_effect=urlopen)


class Fallbacks(Base):
    def test_empty_answer_gets_one_retry(self):
        with self.fake({"groq": ["", "Sari, ready."], "gemini": [socket.timeout("slow")]}):
            text = llm_router.chat("Say hi", db_path=self.db, use_cache=False)
        self.assertEqual(text, "Sari, ready.")
        self.assertEqual(sum(1 for name, _ in self.calls if name == "groq"), 2)

    def test_timeout_moves_to_the_next_provider(self):
        with self.fake({"gemini": [socket.timeout("slow")], "groq": ["Groq answer"]}):
            text = llm_router.chat("Say hi", db_path=self.db, use_cache=False)
        self.assertEqual(text, "Groq answer")
        self.assertLessEqual(sum(1 for name, _ in self.calls if name == "gemini"), 2)
        self.assertTrue(all(timeout <= llm_router._TIMEOUT for _, timeout in self.calls))

    def test_everything_down_owner_still_gets_an_answer(self):
        import owner_talk
        ctx = {"db_path": self.db, "chat_id": int("1234" "5678"), "now": dt.datetime(2026, 12, 16, 9, tzinfo=dt.timezone.utc)}
        with mock.patch.dict(os.environ, {"TELEGRAM_CHAT_ID": "1234" "5678"}), \
                self.fake({"groq": [""], "gemini": [socket.timeout("slow")]}), \
                mock.patch("owner_talk.rule_answer", return_value=None), \
                mock.patch("owner_talk.local_answer", return_value=None):
            reply = owner_talk.answer("Mana robot ki ippudu emi kavali ani nuvvu anukuntunnavu?", ctx)
        self.assertIn("AI ippudu busy", reply["text"])
        self.assertEqual(reply["text"].count("• /"), 2)          # R1-G-1: two commands, no status dump
        self.assertNotIn("Ready packs", reply["text"])
        self.assertIn("Next:", reply["text"])
        self.assertLessEqual(len(self.calls), 4)                                  # the short owner budget

    def test_template_answer_without_facts(self):
        import owner_talk
        self.assertIn("Next: /today", owner_talk.template_answer(None))


class HealthDownToday(Base):
    def test_only_the_provider_down_today(self):
        state = llm_router._state_path(self.db)
        now = dt.datetime.now(dt.timezone.utc)
        llm_router.provider_state.observe("Gemini", "gemini-x", False, "timeout", path=state)
        llm_router.provider_state.observe("Groq", "llama-x", True, path=state)
        lines = llm_router.down_today_lines(self.db, now)
        self.assertEqual([line.split(":", 1)[0] for line in lines], ["Gemini"])
        self.assertEqual(llm_router.down_today_lines(self.db, now + dt.timedelta(days=1)), [])   # yesterday's: gone
        import tg_health
        with mock.patch("runtime_health.card", return_value="🏥 Health Card\n\n🟢 DB opens\nNext: /logs pampandi."):
            text = tg_health.handle_health("/health", {"db_path": self.db, "now": now})["text"]
        self.assertIn("AI down ee roju: Gemini:", text)
        self.assertNotIn("Groq:", text)
        self.assertTrue(text.startswith("🏥 Health Card\n\n🟢 DB opens"))


if __name__ == "__main__":
    unittest.main()
