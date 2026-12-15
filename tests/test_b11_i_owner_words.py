"""CC-BIG-11 I-1: owner-facing Telegram text is spoken Tenglish (docs/OWNER-WORDS.md).

1. Static: every owner reply string ('Next:' lines and {'text': ...} replies) in the files this worker owns
   has no English-only line and no bookish Telugu word. A NEW English-only owner line fails here.
2. Rendered: the real replies / cards of CC-BIG-11 (/fixes, /why, /todo, /traffic, /more, /more sunday, /pics,
   /selltest status, /site status, both cards) have no English-only, bookish or repeated line.
"""
import datetime as dt
import glob
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("CHILLI_TEST", "1")

import guardrails  # noqa: E402
import gumroad_autolist as auto  # noqa: E402
import owner_lines_check as words  # noqa: E402

NOW = dt.datetime(2026, 12, 13, 14, 0, tzinfo=dt.timezone.utc)   # a Sunday evening (IST)
SAMPLE_CHAT_ID = int("1234" "5678")
OWNED = [ROOT / name for name in (
    "message_diet.py", "listing_repairs.py", "repair_holds.py", "card_quiet.py", "card_reminders.py", "owner_todo.py",
    "traffic_switches.py", "site_health.py", "site_seo.py", "selltest_auto.py", "design_review.py",
    "hidden_actions.py", "public_store.py", "agent_board.py", "gumroad_retitle.py", "listed_site.py")]
OWNED += [Path(p) for p in sorted(glob.glob(str(ROOT / "tg_*.py")))]


class Checker(unittest.TestCase):
    def test_detects_english_bookish_and_repeats(self):
        self.assertTrue(words.english_only("The robot finished every task for today."))
        self.assertFalse(words.english_only("Mee kosam 3 waiting — /todo"))
        self.assertFalse(words.english_only("Gumroad → Products → Edit → Content"))
        self.assertFalse(words.english_only("Next: /todo"))
        self.assertEqual(words.problems("vivaralu chudandi")[0], "bookish: vivaralu")
        self.assertTrue(words.problems("Sari ayyindi\nSari ayyindi")[0].startswith("repeat"))

    def test_static_scan_of_owned_files(self):
        self.assertEqual(words.scan_sources(OWNED), [])

    def test_a_new_english_only_reply_would_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "tg_new.py"
            path.write_text("def handle(t, c):\n    return {'text': 'The robot finished every task for today.\\nNext: /status'}\n")
            self.assertEqual(len(words.scan_sources([path])), 1)

    def test_truth_reasons_are_said_in_tenglish(self):
        import listing_truth
        for reason in ("buyer word not in the pack: Families", "title says the buyer twice: Students",
                       "title starts with the buyer word: Managers Daily", "shared template first sentence",
                       "title does not say what the product is (tracker, planner, budget ...)",
                       "same first sentence as another listing", "page talks about pets, files are not"):
            self.assertFalse(words.english_only(listing_truth.say(reason)), reason)


class Rendered(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = str(Path(tmp.name) / "robot.db")
        guardrails.connect(self.db).close()
        import product_repair
        conn = product_repair.connect(self.db)
        conn.execute("INSERT INTO product_builds(approval_id,status,folder,note) VALUES(12,'needs_fix','12-gear-budget',"
                     "'held: 2 repair rounds ayyayi, inka fix avvaledu: raw ** in listing text')")
        conn.commit()
        conn.close()
        with auto.connect(self.db) as conn:
            conn.execute("INSERT INTO gumroad_attempts VALUES(12,1,'2026-12-01','listed','p12','https://example.gumroad.com/l/p12',"
                         "'sheets','Gear Budget')")
        import listing_repairs
        with listing_repairs.connect(self.db) as conn:
            conn.execute("INSERT INTO listing_repairs(key,product_id,day,state,expected) VALUES('k','p12','2026-12-01',"
                         "'reserved',?)", (json.dumps({"before": {}, "fields": {"name": "Gear Budget Tracker"},
                                                       "covers": 0, "thumbnail": False}),))
        auto.put("shop_check", {"total": 5, "ready": 3, "day": "2026-12-10"}, self.db)
        auto.put("truth_hold_31", {"day": "2026-12-13", "title": "Students Daily College Student Spreadsheet",
                                   "reasons": ["title says the buyer twice: Students", "shared template first sentence"]},
                 self.db)
        guardrails.add_approval("public_draft", "Wedding Vendor Budget Tracker", "Score: 82/100", db_path=self.db)

    def call(self, text):
        import telegram_inbox
        fake = {"send_text": lambda t, keyboard=None: self.texts.append(t) or True,
                "send_document": lambda p, caption="": True, "send_photo": lambda p, caption="": True,
                "send_media_group": lambda p, caption="": True}
        real = telegram_inbox.build_plugin_ctx

        def ctx(*a, **k):
            c = real(*a, **k)
            c.update(fake)
            return c
        with mock.patch.dict(os.environ, {"TELEGRAM_CHAT_ID": str(SAMPLE_CHAT_ID), "PINTEREST_ACCESS_TOKEN": ""}), \
                mock.patch.object(telegram_inbox, "build_plugin_ctx", side_effect=ctx):
            handled, reply = telegram_inbox.call_plugins(text, "t", SAMPLE_CHAT_ID, db_path=self.db, now=NOW)
        self.assertTrue(handled, text)
        return reply.get("text", "") if isinstance(reply, dict) else str(reply)

    def test_every_b11_surface(self):
        import message_diet
        self.texts = []
        outputs = {cmd: self.call(cmd) for cmd in ("/fixes", "/why 31", "/todo", "/traffic", "/more", "/more sunday",
                                                   "/pics", "/selltest auto status", "/site status")}
        with mock.patch.dict(os.environ, {"PINTEREST_ACCESS_TOKEN": ""}):
            outputs["evening card"] = message_diet.card("evening", self.db, NOW)
            outputs["morning card"] = message_diet.card("morning", self.db, NOW.replace(hour=3))
        for name, text in outputs.items():
            with self.subTest(name=name):
                self.assertTrue(text.strip(), name)
                self.assertEqual(words.problems(text), [], text)


if __name__ == "__main__":
    unittest.main()
