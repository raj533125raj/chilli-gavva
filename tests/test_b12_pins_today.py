"""B12-G: /pins today = one ready pin (image + title + description + utm link) for hand upload; rotates products."""
import datetime as dt
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
os.environ.setdefault("CHILLI_TEST", "1")

import guardrails  # noqa: E402
import tg_listed  # noqa: E402

NOW = dt.datetime(2026, 12, 16, 5, 0, tzinfo=dt.timezone.utc)
CHAT = "1234" "5678"


class PinsToday(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.db = str(root / "robot.db")
        self.products = root / "products"
        for aid in (11, 12, 13):
            with guardrails.connect(self.db) as conn:
                conn.execute("INSERT INTO approvals (id, kind, title, payload, status, ts) VALUES "
                             "(?, 'public_draft', ?, '{}', 'approved', '2026-11-30T00:00:00Z')", (aid, f"Pack {aid}"))
            tg_listed.set_listed(aid, f"https://example.gumroad.com/l/p{aid}", self.db)
            if aid == 13:
                continue                                    # no pins yet: skipped in the rotation
            folder = self.products / "marketing" / f"{aid}-planner" / "pinterest"
            folder.mkdir(parents=True)
            pins = []
            for n in (1, 2):
                (folder / f"pin-{n}.png").write_bytes(b"\x89PNG\r\n\x1a\n")
                pins.append({"file": f"pin-{n}.png", "title": f"Pack {aid} pin {n}", "description": f"Plan it {n}."})
            (folder / "pins.json").write_text(json.dumps({"pins": pins}))
        self.photos = []
        env = mock.patch.dict(os.environ, {"PINTEREST_ACCESS_TOKEN": "", "PINTEREST_BOARD_ID": "",
                                           "TELEGRAM_CHAT_ID": CHAT})
        env.start()
        self.addCleanup(env.stop)

    def ask(self, now):
        import telegram_inbox
        ctx = {"db_path": self.db, "now": now, "products_dir": str(self.products),
               "marketing_dir": str(self.products / "marketing"),
               "send_photo": lambda path, caption="": self.photos.append(Path(path).name),
               "send_text": lambda *a, **k: None}
        with mock.patch.object(telegram_inbox, "build_plugin_ctx", return_value=ctx):
            handled, reply = telegram_inbox.call_plugins("/pins today", "fixture", int(CHAT), db_path=self.db, now=now)
        self.assertTrue(handled)
        return reply["text"]

    def test_one_pin_with_title_description_and_tagged_link(self):
        text = self.ask(NOW)
        self.assertEqual(self.photos, ["pin-1.png"])
        self.assertIn("Title: Pack 11 pin 1", text)
        self.assertIn("Description: Plan it 1.", text)
        link = next(line[6:] for line in text.splitlines() if line.startswith("Link: "))
        self.assertTrue(link.startswith("https://example.gumroad.com/l/p11?"))
        self.assertEqual(parse_qs(urlsplit(link).query)["utm_source"], ["pins"])
        self.assertLessEqual(len(text.splitlines()), 5)

    def test_same_day_same_pin_next_days_rotate_products_and_pins(self):
        seen = [self.ask(NOW).splitlines()[1], self.ask(NOW + dt.timedelta(hours=2)).splitlines()[1]]
        self.assertEqual(seen[0], seen[1])
        for days in (1, 2, 3):
            seen.append(self.ask(NOW + dt.timedelta(days=days)).splitlines()[1])
        self.assertEqual(seen[2:], ["Title: Pack 12 pin 1", "Title: Pack 11 pin 2", "Title: Pack 12 pin 2"])

    def test_with_token_the_auto_path_is_named(self):
        with mock.patch.dict(os.environ, {"PINTEREST_ACCESS_TOKEN": "x", "PINTEREST_BOARD_ID": "y"}):
            text = self.ask(NOW)
        self.assertIn("robot pins auto ga post chestundi", text)
        self.assertEqual(self.photos, [])

    def test_pins_n_still_goes_to_tg_files(self):
        import telegram_inbox
        handled, reply = telegram_inbox.call_plugins("/pins 11", "fixture", int(CHAT), db_path=self.db, now=NOW)
        self.assertTrue(handled)
        self.assertNotIn("Ee roju pin", str(reply))


if __name__ == "__main__":
    unittest.main()
