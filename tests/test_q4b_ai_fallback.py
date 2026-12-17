"""Q4-B-1: /health on 16 Dec showed "Gemini timeout" and "Groq empty". When one free AI is down the next one is
tried, the research/Draft steps keep working on it, and ONE /health line names the AI that works now.
Fake AIs only (no network)."""
import datetime as dt
import io
import json
import os
import socket
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("CHILLI_TEST", "1")

import guardrails  # noqa: E402
import llm_router  # noqa: E402

KEYS = {"GROQ_API_KEY": "fixture-groq", "GEMINI_API_KEY": "fixture-gemini", "GEMINI_API_KEY_2": "",
        "OPENROUTER_API_KEY": "", "CF_API_TOKEN": "fixture-cf", "CF_ACCOUNT_ID": "fixture-account",
        "FREELLMAPI_KEY": "", "GITHUB_MODELS": "", "GITHUB_TOKEN": ""}


class Reply(io.BytesIO):
    def __init__(self, payload):
        super().__init__(json.dumps(payload).encode())

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class FreeAIDown(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = str(Path(tmp.name) / "robot.db")
        guardrails.connect(self.db).close()
        env = mock.patch.dict(os.environ, KEYS)
        env.start()
        self.addCleanup(env.stop)
        self.calls = []

    def fake(self, cloudflare_up=True):
        """16 Dec: Groq answers empty, Gemini times out; Cloudflare answers (or not)."""
        def urlopen(req, timeout=None):
            url = req.full_url
            name = "groq" if "groq" in url else "gemini" if "googleapis" in url else "cloudflare" if "cloudflare" in url else "other"
            self.calls.append(name)
            if name == "groq":
                return Reply({"choices": [{"message": {"content": ""}}]})
            if name == "cloudflare" and cloudflare_up:
                return Reply({"success": True, "result": {"response": "Research notes from the working AI."}})
            raise socket.timeout("slow")
        return mock.patch("urllib.request.urlopen", side_effect=urlopen)

    def test_next_ai_answers_when_groq_is_empty_and_gemini_times_out(self):
        with self.fake():
            text = llm_router.chat("Write short research notes", db_path=self.db, use_cache=False)
        self.assertEqual(text, "Research notes from the working AI.")
        self.assertIn("groq", self.calls)
        self.assertIn("gemini", self.calls)
        self.assertEqual(self.calls[-1], "cloudflare")

    def test_drafts_never_stop_because_one_ai_is_down(self):
        import workforce
        llm = workforce.default_llm(self.db)
        ctx = {"db_path": self.db, "llm": llm}
        answers = []
        with self.fake(), mock.patch.object(workforce, "off_limits", return_value=""):
            for n in range(3):   # three research tasks in one run: every one gets notes
                result = workforce.step_research({"payload": {"topic": "weekly meal planner %d" % n}}, ctx)
                answers.append(result["mode"])
                self.assertEqual(result["next"][0]["kind"], "draft")
        self.assertEqual(answers, ["llm"] * 3)
        # the timed-out Gemini rests 2 minutes, so later drafts do not wait on it again
        self.assertLessEqual(self.calls.count("gemini"), 3)

    def test_health_names_the_working_ai_in_one_line(self):
        now = dt.datetime.now(dt.timezone.utc)
        with self.fake():
            llm_router.chat("Say hi", db_path=self.db, use_cache=False)
        line = llm_router.fallback_line(self.db, now)
        self.assertEqual(line, "AI: Gemini, Groq down; Cloudflare pani chestondi — Drafts aagavu")
        import tg_health
        with mock.patch("runtime_health.card", return_value="🏥 Health Card\n\n🟢 DB opens\nNext: /logs pampandi."):
            text = tg_health.handle_health("/health", {"db_path": self.db, "now": now})["text"]
        rows = text.splitlines()
        self.assertEqual(sum("pani chestondi" in row for row in rows), 1)
        self.assertTrue(any(row.startswith("AI down ee roju: Gemini:") for row in rows))
        self.assertTrue(rows[-1].startswith("Next:"))

    def test_all_down_says_so_plainly(self):
        now = dt.datetime.now(dt.timezone.utc)
        with self.fake(cloudflare_up=False):
            self.assertIsNone(llm_router.chat("Say hi", db_path=self.db, use_cache=False))
        self.assertIn("inko AI inka javabu ivvaledu", llm_router.fallback_line(self.db, now))
        self.assertEqual(llm_router.working_today(self.db, now), [])

    def test_nothing_down_means_no_extra_line(self):
        self.assertEqual(llm_router.fallback_line(self.db, dt.datetime.now(dt.timezone.utc)), "")


if __name__ == "__main__":
    unittest.main()
