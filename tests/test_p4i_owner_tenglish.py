"""P4-I-1: every owner reply in the files Cowork P4 owns is spoken Tenglish: no English-only line, no bookish
or wrong word (like 'kontaru'), at most 5 lines. A NEW English-only owner line in these files fails here."""
import ast
import datetime as dt
import glob
import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import owner_lines_check as words

ROOT = Path(__file__).resolve().parent.parent
NOW = dt.datetime(2026, 12, 20, 13, 0, tzinfo=dt.timezone.utc)     # Sunday 18:30 IST
SAMPLE_CHAT_ID = int("1234" "5678")
NOT_MINE = {"tg_truth.py", "tg_todo.py", "tg_site.py"}
P4_FILES = ["telegram_inbox.py", "phone_base.py", "phone_office.py", "phone_crash.py", "phone_drafts.py", "phone_status.py",
            "phone_packs.py", "media_brain.py", "message_diet.py", "public_channel.py", "channel_tips.py",
            "marketing/channels.py", "meme_channel.py", "youtube_upload.py", "aftersale_drafts.py",
            "marketing/captain.py", "voice_command.py", "channel_queue.py", "weekly_score.py", "marketing/hands.py"]
P4_FILES += [Path(p).name for p in sorted(glob.glob(str(ROOT / "tg_*.py")))
             if Path(p).name not in NOT_MINE and not Path(p).name.startswith("tg_pictures")]
WRONG_WORDS = re.compile(r"\bkontaru\b", re.I)     # 'they will buy' is 'konaru'


def check(test, text, max_lines=5):
    test.assertEqual(words.problems(text), [], text)
    test.assertLessEqual(len(str(text).splitlines()), max_lines, text)
    test.assertIsNone(WRONG_WORDS.search(str(text)), text)


class Static(unittest.TestCase):
    def test_owned_sources_have_no_english_only_owner_line(self):
        self.assertEqual(words.scan_sources([ROOT / f for f in P4_FILES]), [])

    def test_no_wrong_or_bookish_words_in_owned_sources(self):
        import owner_words
        for name in P4_FILES:
            source = (ROOT / name).read_text(encoding="utf-8")
            self.assertIsNone(WRONG_WORDS.search(source), name)
            # input aliases the owner may still type (docs/OWNER-WORDS.md) live in lists / tuples / compares;
            # every other string literal can reach the phone and must use the spoken words
            tree = ast.parse(source)
            skip = set()
            for node in ast.walk(tree):
                if isinstance(node, (ast.List, ast.Tuple, ast.Set, ast.Compare)) or (
                        isinstance(node, ast.Call) and getattr(node.func, "attr", "") in ("startswith", "endswith")):
                    skip.update(id(n) for n in ast.walk(node))
            literals = " ".join(n.value for n in ast.walk(tree) if isinstance(n, ast.Constant)
                                and isinstance(n.value, str) and id(n) not in skip)
            self.assertIsNone(owner_words.BANNED.search(literals), name)

    def test_a_new_english_only_line_in_an_owned_file_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "voice_command.py"
            path.write_text("def handle(t, c):\n    return {'text': 'Your voice note was heard and the command ran.\\n"
                            "Next: /voice status'}\n")
            self.assertEqual(len(words.scan_sources([path])), 1)


class MenuPaths(unittest.TestCase):
    def test_local_paths_become_spoken_words(self):
        import tg_menu
        pages = tg_menu.owner_reply_pages("Saved to /Users/someone/files/pack-3/out.pdf ok")
        text = "\n".join(pages if isinstance(pages, list) else [str(pages)])
        self.assertIn("file details", text)
        self.assertNotIn("vivaralu", text)


class Rendered(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = str(Path(tmp.name) / "robot.db")
        patch = mock.patch.dict(os.environ, {"TELEGRAM_CHAT_ID": str(SAMPLE_CHAT_ID), "GROQ_API_KEY": "",
                                             "CF_API_TOKEN": "", "CF_ACCOUNT_ID": "", "GEMINI_API_KEY": "",
                                             "ALWAYS_ON_URL": "", "YOUTUBE_CLIENT_ID": ""})
        patch.start()
        self.addCleanup(patch.stop)

    def plugin(self, text):
        import telegram_inbox
        with mock.patch.object(telegram_inbox, "send_text", return_value=True):
            handled, reply = telegram_inbox.call_plugins(text, "t", SAMPLE_CHAT_ID, db_path=self.db, now=NOW)
        self.assertTrue(handled, text)
        return reply["text"]

    def test_p4_commands_reply_in_tenglish(self):
        for command in ("/voice status", "/instant on", "/instant off", "/channel status", "/channel preview",
                        "/meme stats", "/memes status", "/meme", "/youtube", "/youtube on", "/youtube off",
                        "/support", "/support 3 how do I print this?", "/team hands"):
            with self.subTest(command=command):
                text = self.plugin(command)
                max_lines = 9 if command == "/channel preview" else 5   # preview: header + 3 posts + Next
                # the numbered preview posts are the buyers' English channel text, not owner lines
                owner = "\n".join(l for l in text.splitlines() if not re.match(r"\d+\. ", l))
                self.assertEqual(words.problems(owner), [], text)
                self.assertLessEqual(len(text.splitlines()), max_lines, text)

    def test_p4_owner_lines(self):
        import voice_command
        import weekly_score
        from marketing import hands
        for text in (voice_command._PROBLEM_DOWN, voice_command._PROBLEM_NOKEY, weekly_score.line(self.db, NOW),
                     "\n".join(weekly_score.details(self.db, NOW)), hands.text(self.db)):
            with self.subTest(text=text[:40]):
                check(self, text)

    def test_hands_proposal_text(self):
        from marketing import hands
        with hands.connect(self.db) as conn:
            conn.execute("INSERT INTO marketing_hands(week,cube,action,why,dry_run,state,ts) VALUES(?,?,?,?,?,?,?)",
                         ("2026-12-21", "pinterest", "on", "OFF lo undi kani listed packs ki 4 jobs ready",
                          '{"delta": {"pinterest": 21}}', "proposed", NOW.isoformat()))
        check(self, hands.text(self.db))


if __name__ == "__main__":
    unittest.main()
