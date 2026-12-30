"""Q4-G-1: voice round 2 — 5 more spoken phrases (status, todo, pics, sales, help) run the EXISTING commands;
words no command and no reply understands -> ONE clear line naming the 5 phrases. Fake Telegram + fake AI."""
import os
import re
import unittest
from unittest import mock

import telegram_inbox
import voice_command
from tests.test_p4a_voice_command import Base

GEM = {"GEMINI_API_KEY": "test-" + "gem"}


class Phrases(unittest.TestCase):
    def test_each_phrase_maps_to_an_existing_command(self):
        cases = {"robot ela undi": "/status", "Status chupinchu.": "/status", "naa pani enti": "/todo",
                 "Naa kosam emi undi?": "/todo", "photos chupinchu": "/pics", "pics chupinchu please": "/pics",
                 "sales enni": "/sales", "Ammakalu enni?": "/sales", "help kavali": "/help",
                 "Robot, commands chupinchu": "/help"}
        for said, command in cases.items():
            self.assertEqual(voice_command.voice_to_command(said), command, said)
        from pathlib import Path
        root = Path(voice_command.__file__).resolve().parent
        sources = "\n".join(path.read_text() for path in [root / "telegram_inbox.py", *root.glob("phone_*.py"), *root.glob("tg_*.py")])
        for command, _phrases in voice_command.VOICE_COMMANDS:
            self.assertRegex(sources, r"""['"]""" + command + r"""['" ]""", command)   # an EXISTING command

    def test_a_long_sentence_is_not_a_command(self):
        self.assertEqual(voice_command.voice_to_command("status of the pet sheet listing please tell me"), "")
        self.assertEqual(voice_command.voice_to_command(""), "")


class VoiceRound2(Base):
    def body(self, texts):
        # /status holds the current clock: it can tick between the spoken and the typed call, so leave it out.
        return [re.sub(r"(?:Last run|Chivari pani): [^·\n]*", "Last run: <time> ", t.split("\n", 1)[1]
                       if t.startswith("Nenu vinnadi:") and "\n" in t else t) for t in texts]

    def test_spoken_status_runs_the_status_command(self):
        spoken = self.run_voice(GEM, said_router="Robot ela undi?")
        typed = self.run_voice(GEM, said_router="/status")
        self.assertTrue(spoken[0].startswith("Nenu vinnadi: Robot ela undi?"), spoken[0])
        self.assertEqual(self.body(spoken), self.body(typed))            # the same reply as the typed command

    def test_each_spoken_phrase_gives_the_typed_reply(self):
        for said, command in (("naa pani enti", "/todo"), ("sales enni", "/sales"), ("help kavali", "/help"),
                              ("photos chupinchu", "/pics")):
            with self.subTest(said=said):
                self.assertEqual(self.body(self.run_voice(GEM, said_router=said)),
                                 self.body(self.run_voice(GEM, said_router=command)))

    def test_spoken_help_and_todo(self):
        texts = self.run_voice(GEM, said_router="help kavali")
        self.assertTrue(texts[0].startswith("Nenu vinnadi: help kavali"))
        self.assertIn("/", texts[0])
        texts = self.run_voice(GEM, said_router="naa pani enti")
        self.assertTrue(texts[0].startswith("Nenu vinnadi: naa pani enti"))

    def test_unknown_words_get_one_clear_line(self):
        with mock.patch.dict(os.environ, GEM), mock.patch.object(voice_command, "voice_to_command", return_value=""), \
                mock.patch.object(telegram_inbox, "process_updates", return_value=0):
            sent = []
            msg = {"message_id": 5, "chat": {"id": 1}, "from": {"id": 1}, "voice": {"file_id": "f", "duration": 2}}
            voice_command.handle("t", "1", {"update_id": 1, "message": msg}, msg, db_path=self.db,
                                 send=lambda token, chat, text: sent.append(text),
                                 chat_audio=lambda *a, **k: "blue sky dancing", download=self.download)
        self.assertEqual(len(sent), 1)
        self.assertIn('Vinnanu: "blue sky dancing"', sent[0])
        self.assertIn("'status', 'todo', 'pics', 'sales' leda 'help'", sent[0])
        self.assertLessEqual(len(sent[0].splitlines()), 2)


if __name__ == "__main__":
    unittest.main()
