"""CUI-1: Cowork short scripts (truth-gated) feed the EXISTING short video maker: real cover + rendered pages,
checked hook / on-screen lines / caption, upload stays OFF (youtube switch), /videos shows the last 3."""
import datetime as dt
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import mockups
import short_scripts
import telegram_inbox as inbox
import tg_listed
import youtube_upload
from marketing import team
from tests.test_cxcd_listing import ReadyPacksFixture, CHAT
from tools import short_video

NOW = dt.datetime(2026, 12, 14, 7, tzinfo=dt.timezone.utc)
COWORK = """# G-1 shorts
## Script 1 (about 20 s)
- **Hook line:** "Plan your week on one page."
- **Shot list**
  1. (0-3 s) Title card.
- **On-screen text:** "Write the week" / "Tick what is done" / "Guaranteed to cure stress".
- **Caption:** A printable planner page for the week. Personal use.
- **Hashtags:** #weeklyplanner #printable #Canva #adhdplanner

## Script 2 (about 25 s)
- **Hook line:** "It costs $5 and treats ADHD."
- **On-screen text:** "Cure your ADHD".
- **Caption:** Buy now.
"""


class Gate(unittest.TestCase):
    def test_parse_and_gate(self):
        scripts = short_scripts.parse(COWORK)
        self.assertEqual(len(scripts), 2)
        first = short_scripts.gate(scripts[0])
        self.assertEqual(first["hook"], "Plan your week on one page.")
        self.assertEqual(first["on_screen"], ["Write the week", "Tick what is done"])   # promise line dropped
        self.assertEqual(first["hashtags"], ["#weeklyplanner", "#printable"])             # brand + condition dropped
        self.assertIsNone(short_scripts.gate(scripts[1]))                                  # money + condition

    def test_committed_file_is_clean(self):
        text = short_scripts.DATA.read_text(encoding="utf-8")
        data = json.loads(text)
        self.assertGreaterEqual(len(data), 5)
        self.assertTrue(all(k.startswith("pack-") for k in data))
        self.assertNotRegex(text, r"(?i)[$€£₹]|gumroad\.com|adhd")

    def test_for_link_claim_checks_against_real_files(self):
        with tempfile.TemporaryDirectory() as temp:
            data = Path(temp) / "s.json"
            data.write_text(json.dumps({"pack-9": [{"hook": "Track 40 bills with a bonus video course.",
                                                    "on_screen": ["Log each bill"], "caption": "", "hashtags": []}]}))
            facts = {"formats": ["xlsx"], "buyer_files": ["bills.xlsx"], "sheets": {}, "sheet_count": 1,
                     "pages": {}, "files": ["bills.xlsx"]}
            with patch.object(short_scripts, "DATA", data):
                got = short_scripts.for_link("https://example.gumroad.com/l/pack-9", facts)
                self.assertEqual(got["hook"], "")                     # claim not backed by the files
                self.assertEqual(got["on_screen"], ["Log each bill"])
                self.assertIsNone(short_scripts.for_link("https://example.gumroad.com/l/other", facts))
                self.assertIsNone(short_scripts.for_link("https://example.gumroad.com/l/pack-9", None))


@unittest.skipUnless(mockups.available(), "Pillow and Poppler required")
class Video(ReadyPacksFixture):
    PACKS = ((51, "sheets"),)

    def test_script_words_on_real_pages_and_upload_off(self):
        from marketing import runners
        tg_listed.set_listed(51, "https://example.gumroad.com/l/p51", self.db, NOW)
        pack = runners.pack_dir(51, {"db_path": self.db, "products_dir": str(self.products), "cache": {}})
        script = {"hook": "Plan your week on one page.", "on_screen": ["Write the week", "Tick what is done"],
                  "caption": "A printable planner page for the week.", "hashtags": ["#weeklyplanner"]}
        out = Path(self.products) / "short-cui"
        result = short_video.make(pack, out, env={"PATH": ""}, script=script)
        self.assertTrue(result["cowork"])
        self.assertIn(len(result["frames"]), (4, 5))                     # cover + different real pages + end card
        caption = (out / "caption.txt").read_text()
        self.assertTrue(caption.startswith("A printable planner page for the week."))
        self.assertIn("Write the week; Tick what is done", caption)    # third page keeps the maker's own line
        self.assertIn("#weeklyplanner", caption)
        self.assertFalse(youtube_upload.is_on(self.db))

    def test_videos_sends_the_draft_files(self):
        from marketing import captain
        tg_listed.set_listed(51, "https://example.gumroad.com/l/p51", self.db, NOW)
        ctx = captain.context(self.db, str(self.products), NOW)
        ctx.update(env={"PATH": ""})
        captain.run_day(self.db, str(self.products), NOW, ctx)
        sent = []
        plug = {"chat_id": CHAT, "db_path": self.db, "now": NOW, "products_dir": str(self.products),
                "send_document": lambda path, caption="": sent.append(Path(path).name) or True}
        with patch.dict(os.environ, TELEGRAM_CHAT_ID=CHAT), patch.object(inbox, "build_plugin_ctx", return_value=plug):
            handled, reply = inbox.call_plugins("/videos", "t", CHAT, db_path=self.db, now=NOW)
        self.assertIn("#51", reply["text"])
        self.assertEqual(sent, ["frame-1.png"])                          # no ffmpeg here: the real hook frame


class Videos(unittest.TestCase):
    def call(self, db):
        ctx = {"chat_id": CHAT, "db_path": db, "now": NOW}
        with patch.dict(os.environ, TELEGRAM_CHAT_ID=CHAT), patch.object(inbox, "build_plugin_ctx", return_value=ctx):
            handled, reply = inbox.call_plugins("/videos", "t", CHAT, db_path=db, now=NOW)
        self.assertTrue(handled)
        lines = reply["text"].splitlines()
        self.assertLessEqual(len(lines), 5)
        self.assertTrue(lines[-1].startswith("Next:"))
        return reply["text"]

    def test_last_three_and_upload_off(self):
        with tempfile.TemporaryDirectory() as temp:
            db = str(Path(temp) / "robot.db")
            self.assertIn("inka levu", self.call(db))
            for n, aid in enumerate((51, 52, 53, 54)):
                with team.connect(db) as conn:
                    conn.execute("INSERT INTO marketing_jobs VALUES(?,?,?,?,?,?,?)",
                                 (f"2026-12-1{n}", "short_video", aid, "video", "done",
                                  "video short.mp4 19s" if aid != 53 else "5 frames + caption ready (ffmpeg ledu)",
                                  (NOW + dt.timedelta(days=n)).isoformat()))
            text = self.call(db)
            self.assertIn("upload OFF", text)
            self.assertNotIn("#51", text)                                   # only the last 3
            self.assertIn("#54", text)
            self.assertIn("frames + caption ready", text)


if __name__ == "__main__":
    unittest.main()
