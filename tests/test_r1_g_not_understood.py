"""R1-PATH-G: a command from a newer update says so; any other unknown text gets the 2 closest commands, never a status dump."""
import datetime as dt
import hashlib
import json
import os
import re
import tempfile
import unittest
import urllib.request
from pathlib import Path
from unittest import mock

import guardrails
import newer_code
import owner_talk
import telegram_inbox
import tg_menu

CHAT = str(int("1234" "5678"))
NOW = dt.datetime(2026, 12, 22, 6, tzinfo=dt.timezone.utc)
REPO = "example/robot"
NEW = "COMMANDS = [{'cmd': '/brandnew', 'words': ['brandnew']}]\nraise SystemExit('never executed')\n"


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.db = str(self.root / "robot.db")
        guardrails.connect(self.db).close()
        self.enterContext(mock.patch.dict(os.environ, {"TELEGRAM_CHAT_ID": CHAT, "GITHUB_REPOSITORY": REPO}))
        self.urls = []

    def github(self, files, code=200):
        """Fake GitHub: the newest main holds these root files."""
        def fetch(url):
            self.urls.append(url)
            if "/git/trees/" in url:
                return code, json.dumps({"tree": [
                    {"path": name, "sha": hashlib.sha1(b"blob %d\0" % len(body.encode()) + body.encode()).hexdigest()}
                    for name, body in files.items()]})
            return 200, files[url.rsplit("/", 1)[1]]
        return fetch


class NewerCode(Base):
    def test_only_changed_plugin_files_are_read_and_never_run(self):
        (self.root / "tg_same.py").write_text("COMMANDS = [{'cmd': '/same'}]\n", encoding="utf-8")
        fetch = self.github({"tg_same.py": "COMMANDS = [{'cmd': '/same'}]\n", "tg_new.py": NEW, "secret.py": "x = 1\n"})
        self.assertTrue(newer_code.has("/brandnew 3", self.db, NOW, fetch, self.root))
        self.assertEqual([u.rsplit("/", 1)[1] for u in self.urls], ["main", "tg_new.py"])
        self.assertFalse(newer_code.has("/nosuch", self.db, NOW, fetch, self.root))
        self.assertEqual(len(self.urls), 2)     # one look per 10 minutes
        newer_code.has("/nosuch", self.db, NOW + dt.timedelta(minutes=11), fetch, self.root)
        self.assertEqual(len(self.urls), 4)

    def test_any_github_problem_means_not_known(self):
        def broken(url):
            raise OSError("no network")
        self.assertFalse(newer_code.has("/brandnew", self.db, NOW, broken, self.root))
        later = NOW + dt.timedelta(hours=1)
        self.assertFalse(newer_code.has("/brandnew", self.db, later, self.github({"tg_new.py": NEW}, code=403), self.root))
        self.assertFalse(newer_code.has("plain words", self.db, later, broken, self.root))

    def test_github_token_goes_only_to_the_github_api(self):
        seen = []

        def urlopen(request, timeout=None):
            seen.append((request.full_url, request.get_header("Authorization")))
            raise OSError("stop")
        with mock.patch.dict(os.environ, {"GITHUB_TOKEN": "fixture"}), mock.patch.object(urllib.request, "urlopen", urlopen):
            for url in ("https://api.github.com/x", "https://raw.githubusercontent.com/x"):
                with self.assertRaises(OSError):
                    newer_code._get(url)
        self.assertEqual(seen, [("https://api.github.com/x", "Bearer fixture"), ("https://raw.githubusercontent.com/x", None)])

    def test_tests_never_use_the_network(self):
        with mock.patch.dict(os.environ, {"CHILLI_TEST": "1"}), mock.patch.object(newer_code, "_get", side_effect=AssertionError):
            self.assertFalse(newer_code.has("/brandnew", self.db, NOW))


class Replies(Base):
    def ask(self, text):
        sent = []
        with mock.patch.object(telegram_inbox, "send_text", side_effect=lambda tok, chat, body, *a, **k: sent.append(body) or True):
            handled, reply = telegram_inbox.call_plugins(text, "unused", int(CHAT), db_path=self.db, now=NOW)
        self.assertTrue(handled)
        body = "\n".join(sent + ([reply["text"]] if reply.get("text") else []))
        self.assertLessEqual(len(body.splitlines()), 5, body)
        self.assertEqual(len(re.findall(r"(?m)^Next:", body)), 1, body)
        return body

    def test_command_from_the_newest_code(self):
        with mock.patch.object(newer_code, "has", side_effect=lambda text, *a, **k: text.startswith("/brandnew")):
            self.assertIn("Ee command kotha update lo undi; konchem sepu aagi malli pampandi", self.ask("/brandnew"))
            self.assertNotIn("kotha update", self.ask("/qwertyzx"))

    def test_known_command_never_asks_github(self):
        with mock.patch.object(newer_code, "has", side_effect=AssertionError):
            self.assertNotIn("kotha update", self.ask("/todo"))

    def test_unknown_texts_get_two_commands_and_no_status_numbers(self):
        with mock.patch("llm_router.chat", return_value=None):
            for text in ("/qwertyzx", "zxqv blorp", "naaku trafic gurinchi cheppu mari"):
                with self.subTest(text=text):
                    body = self.ask(text)
                    self.assertEqual(len(re.findall(r"(?m)^• /", body)), 2, body)
                    self.assertNotRegex(body, r"Ready packs \d|listed \d|needs fix")
            self.assertIn("• /traffic", self.ask("naaku trafic gurinchi cheppu mari"))

    def test_closest_commands_are_really_the_closest(self):
        self.assertEqual(tg_menu.closest_commands("selltst")[0][0], "/selltest")
        self.assertIn("/traffic", owner_talk.template_answer("trafic ela undi"))


if __name__ == "__main__":
    unittest.main()
