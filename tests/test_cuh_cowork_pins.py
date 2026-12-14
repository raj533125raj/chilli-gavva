"""CUH-1: Cowork pin texts (truth-gated) merged with the CVG-1 A/B/C Pin designs in the existing pin queue:
claim-checked against the pack's real files, Pin checks pass, 5/day cap unchanged, posting only through
post_ready (token + board + Autolist), hidden products held. Fake Pinterest client, temp folders only."""
from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import gumroad_autolist as auto
import pin_designs
import pin_ready
from tests.test_cvg1_pin_designs import DAY1, FakePins, READY, premium_pack, setUpModule, tearDownModule  # noqa: F401
from tools import import_cowork_pins as importer

URL = "https://example.gumroad.com/l/pack-77"
COWORK = """# E-1 Pinterest pack
## 5 pin titles (≤100 chars)
1. Simple Daily Focus Planner Pages to Print
2. Plan Your Day on One Printable Page
3. Guaranteed Results Planner for Busy Days
4. Weekly Review Pages for a Calm Week
5. Print and Plan: Daily Pages for Adults

## 5 pin descriptions (≤500 chars each)
1. Printable daily pages for planning one day at a time. Print the pages you need.
2. A planner with 40 pages and a bonus video course for every buyer.
3. It costs $5 and helps with ADHD.
"""


class Import(unittest.TestCase):
    def test_gate_drops_promises_money_and_conditions(self):
        kept, report = importer.gate(importer.parse(COWORK))
        self.assertNotIn("Guaranteed Results Planner for Busy Days", kept["titles"])
        self.assertEqual(len(kept["titles"]), 4)
        self.assertEqual(len(kept["descriptions"]), 2)
        self.assertTrue(any("$5" in line or "money" in line or "condition" in line for line in report))

    def test_committed_file_has_no_store_name_or_money(self):
        text = pin_designs.COWORK_FILE.read_text(encoding="utf-8")
        data = json.loads(text)
        self.assertGreaterEqual(len(data), 10)
        self.assertTrue(all(k.startswith("pack-") for k in data))
        self.assertNotRegex(text, r"[$€£₹]|gumroad\.com")


@unittest.skipUnless(READY, "Pillow + pdftoppm needed")
class Merge(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.pack = self.tmp / "12-planner"
        shutil.copytree(premium_pack(), self.pack)
        import zipfile
        with zipfile.ZipFile(self.pack / "product.zip", "w") as archive:   # the live upload folder's buyer ZIP
            for name in ("test-A4.pdf", "test-Letter.pdf", "README.md", "LICENSE.txt"):
                archive.write(self.pack / name, name)
        self.db = str(self.tmp / "robot.db")
        kept, _ = importer.gate(importer.parse(COWORK))
        cowork_file = self.tmp / "pin_texts.json"
        cowork_file.write_text(json.dumps({"pack-77": kept}))
        patcher = mock.patch.object(pin_designs, "COWORK_FILE", cowork_file)
        patcher.start()
        self.addCleanup(patcher.stop)

    def live(self):
        import design_review
        with auto.connect(self.db) as conn:
            conn.execute("INSERT INTO gumroad_attempts VALUES (12,1,'2026-12-01','listed','p12',?,'planner',"
                         "'Calm Daily Planner')", (URL,))
        with design_review.connect(self.db) as conn:
            conn.execute("INSERT INTO design_reviews (aid, product_id, url, digest, folder, state, created) "
                         "VALUES (12,'p12',?,'d1',?,'approved',?)", (URL, str(self.pack), DAY1.isoformat()))
        auto.put("enabled", True, self.db)
        auto.put("probe", {"ok": True}, self.db)

    def test_claim_check_against_real_files(self):
        texts = pin_designs.cowork_texts(URL, pin_designs._facts(self.pack))
        self.assertIn("Printable daily pages for planning one day at a time. Print the pages you need.",
                      texts["descriptions"])
        self.assertFalse(any("bonus video course" in d for d in texts["descriptions"]))   # not in the files
        self.assertEqual(pin_designs.cowork_texts("https://example.gumroad.com/l/other", {}), {})

    def test_pins_use_checked_words_and_pass_the_pin_check(self):
        self.live()
        self.assertEqual(pin_designs.prepare(self.db, DAY1), [(12, True)])
        out = self.pack / "premium" / "pins"
        data = json.loads((out / "pins.json").read_text())
        self.assertTrue(data["cowork"])
        cover = data["pins"][0]
        self.assertEqual(cover["titles"][0], "Simple Daily Focus Planner Pages to Print")
        self.assertTrue(cover["description"].startswith("Printable daily pages"))
        for pin in data["pins"]:
            self.assertEqual(pin_ready.check_ready_pin(pin, out / pin["file"]), [])
        self.assertIn("Your copy comes blank", data["pins"][2]["description"])   # example Pin keeps its words
        client = FakePins()
        self.assertEqual(pin_designs.post_ready(self.db, client, DAY1), ["pin1"])
        self.assertEqual(client.posted[0][0], "Simple Daily Focus Planner Pages to Print")

    def test_hidden_product_is_held(self):
        self.live()
        pin_designs.prepare(self.db, DAY1)
        auto.put("public_store_check", {"day": "2026-12-09", "api": 1, "public": 0,
                                        "hidden": [{"id": "p12", "name": "x", "reason": "section"}]}, self.db)
        client = FakePins()
        self.assertEqual(pin_designs.post_ready(self.db, client, DAY1), [])
        self.assertEqual(client.posted, [])

    def test_cap_of_five_still_applies(self):
        self.live()
        pin_designs.prepare(self.db, DAY1)
        with auto.connect(self.db) as conn:
            conn.execute("CREATE TABLE IF NOT EXISTS pinterest_daily (day TEXT, asset_key TEXT, PRIMARY KEY(day,asset_key))")
            for n in range(5):
                conn.execute("INSERT INTO pinterest_daily VALUES(?,?)", (auto.local_day(DAY1), f"other:{n}"))
        self.assertEqual(pin_designs.post_ready(self.db, FakePins(), DAY1), [])


if __name__ == "__main__":
    unittest.main()
