"""CVG-1: three vertical Pin designs (A/B/C) per approved live pack from the new covers + previews, saved as
ready files that pass pin_ready's checker; posted only through pinterest_api.run (token + board + Autolist)
with one Pin per pack per day and the shared 5-a-day cap. Fake Pinterest client, temp folders only."""
from __future__ import annotations

import test_cache  # a pack another test already built is only copied
import datetime as dt
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

import gumroad_autolist as auto
import pin_designs
import pin_ready

try:
    import mockups
    from PIL import Image
    READY = mockups.available()
except Exception:
    READY = False

DAY1 = dt.datetime(2026, 12, 9, 15, 0, tzinfo=dt.timezone.utc)
DAY2 = dt.datetime(2026, 12, 10, 15, 0, tzinfo=dt.timezone.utc)
URL = "https://example.gumroad.com/l/calm"
_ROOT = None
_PACK = None


def setUpModule():
    global _ROOT
    _ROOT = tempfile.mkdtemp(prefix="cvg1_")


def tearDownModule():
    global _PACK
    shutil.rmtree(_ROOT, ignore_errors=True)
    _PACK = None                  # the cached pack lived in _ROOT


def premium_pack():
    """A real-like built pack with its premium covers + previews (CVB/CVC), made once."""
    global _PACK
    if _PACK is None:
        import premium_covers
        import product_builder as pb
        import sell_previews
        import test_mockups as fixture
        out = os.path.join(_ROOT, "built")
        os.makedirs(out)
        niche = "ADHD Planners Agent"
        spec, reason = pb.parse_spec(fixture._reply("adhd", fixture.REPLIES[niche]), niche)
        assert reason is None, reason
        _PACK = Path(out) / test_cache.build_product(spec, 12, out)
        premium_covers.write_set(str(_PACK))
        sell_previews.write(str(_PACK))
    return _PACK


class FakePins:
    def __init__(self):
        self.posted = []

    def create_pin(self, title, description, link, image):
        self.posted.append((title, Path(image).name, link))
        return f"pin{len(self.posted)}"


@unittest.skipUnless(READY, "Pillow + pdftoppm needed")
class PinTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(dir=_ROOT))
        self.pack = self.tmp / "12-adhd"
        shutil.copytree(premium_pack(), self.pack)
        self.db = str(self.tmp / "robot.db")

    def test_three_checked_pins_with_ab_titles(self):
        data = pin_designs.write(self.pack, "Calm ADHD Daily Planner", URL, DAY1)
        self.assertEqual(data["check"], {"ok": True, "problems": []})
        out = self.pack / "premium" / "pins"
        self.assertEqual(sorted(p.name for p in out.glob("*.png")), list(pin_designs.FILES))
        for pin in data["pins"]:
            with Image.open(out / pin["file"]) as im:
                self.assertEqual(im.size, (1000, 1500))
            self.assertEqual(len(pin["titles"]), 2)
            self.assertNotEqual(pin["titles"][0], pin["titles"][1])
            self.assertEqual(pin["link"], URL)
            self.assertEqual(pin_ready.check_ready_pin(pin, out / pin["file"]), [])
        text = json.dumps(data) + (out / "PINS.txt").read_text(encoding="utf-8")
        self.assertNotIn("$", text)
        self.assertIn("Your copy comes blank", text)                     # the example pin says so
        self.assertFalse(list(out.glob(".*")))                             # no work files left
        self.assertTrue((self.pack / "cover.png").is_file())               # the live cover is untouched

    def _live(self, state):
        import design_review
        with auto.connect(self.db) as conn:
            conn.execute("INSERT INTO gumroad_attempts VALUES (12,1,'2026-12-01','listed','p12',?,'planner',"
                         "'Calm ADHD Daily Planner')", (URL,))
        with design_review.connect(self.db) as conn:
            conn.execute("INSERT INTO design_reviews (aid, product_id, url, digest, folder, state, created) "
                         "VALUES (12,'p12',?,'d1',?,?,?)", (URL, str(self.pack), state, DAY1.isoformat()))
        auto.put("enabled", True, self.db)
        auto.put("probe", {"ok": True}, self.db)

    def test_not_approved_makes_and_posts_nothing(self):
        self._live("pending")
        self.assertEqual(pin_designs.prepare(self.db, DAY1), [])
        client = FakePins()
        self.assertEqual(pin_designs.post_ready(self.db, client, DAY1), [])
        self.assertEqual(client.posted, [])

    def test_approved_pack_one_pin_a_day_a_then_b(self):
        self._live("approved")
        self.assertEqual(pin_designs.prepare(self.db, DAY1), [(12, True)])
        client = FakePins()
        self.assertEqual(pin_designs.post_ready(self.db, client, DAY1), ["pin1"])
        self.assertEqual(pin_designs.post_ready(self.db, client, DAY1), [])           # one per pack per day
        pin_designs.post_ready(self.db, client, DAY2)
        self.assertEqual([p[1] for p in client.posted], ["pin-A.png", "pin-B.png"])
        self.assertTrue(all(link == URL for *_, link in client.posted))
        with auto.connect(self.db) as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM pinterest_daily").fetchone()[0], 2)

    def test_daily_cap_and_kill_switch(self):
        self._live("applied")
        pin_designs.prepare(self.db, DAY1)
        with auto.connect(self.db) as conn:
            conn.execute("CREATE TABLE IF NOT EXISTS pinterest_daily (day TEXT, asset_key TEXT, PRIMARY KEY(day,asset_key))")
            for i in range(5):
                conn.execute("INSERT INTO pinterest_daily VALUES (?,?)", (auto.local_day(DAY1), f"other{i}"))
        client = FakePins()
        self.assertEqual(pin_designs.post_ready(self.db, client, DAY1), [])           # 5 a day already
        with mock.patch.object(auto.guardrails, "automation_allowed", return_value=False):
            self.assertEqual(pin_designs.post_ready(self.db, client, DAY2), [])       # kill switch / paused
        self.assertEqual(client.posted, [])

    def test_only_through_pinterest_run_with_token(self):
        import pinterest_api
        self._live("approved")
        pin_designs.prepare(self.db, DAY1)
        client = FakePins()
        self.assertEqual(pinterest_api.run(self.db, str(self.tmp), DAY1, env={}, client=client), [])
        self.assertEqual(client.posted, [])                                           # no token: nothing
        with mock.patch("post_planner.refresh_ready_plan"), \
                mock.patch("post_planner.load_plan", return_value=[]):
            got = pinterest_api.run(self.db, str(self.tmp), DAY1, client=client, send=lambda *a, **k: None,
                                    env={"PINTEREST_ACCESS_TOKEN": "token-" + "fake", "PINTEREST_BOARD_ID": "b1"})
        self.assertEqual(got, ["pin1"])


if __name__ == "__main__":
    unittest.main()
