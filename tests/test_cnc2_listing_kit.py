"""CNC-2: every new listing gets its site page, 3 pin files, a channel post and a short-video file.

Cause found by tools/listing_kit_rehearsal.py: the Captain planned each day ONCE; a pack listed after that
plan (autolist runs later in the day) got no launch jobs until the next owner day.
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import listing_kit_rehearsal  # noqa: E402
import test_cache


def setUpModule():
    unittest.enterModuleContext(test_cache.small_site())     # the website is built here, its free pages are not the question


class ThreeDayRehearsal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("CHILLI_TEST", "1")
        cls.tmp = tempfile.TemporaryDirectory()
        cls.result = listing_kit_rehearsal.rehearse(cls.tmp.name)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_every_listing_gets_the_full_kit(self):
        for aid, kit in self.result["kits"].items():
            self.assertTrue(kit["pack"], aid)
            self.assertTrue(kit["site_page"], aid)
            self.assertEqual(kit["pins"], ["pin-1.png", "pin-2.png", "pin-3.png"], aid)
            self.assertGreaterEqual(kit["channel_post"], 1, aid)
            self.assertTrue(kit["short_video"], aid)
        self.assertTrue(listing_kit_rehearsal.ok(self.result))

    def test_late_listing_gets_jobs_on_its_own_day(self):
        self.assertEqual(self.result["first_day_jobs"], {61: True, 62: True, 63: True})

    def test_daily_limits_still_hold(self):
        import collections
        from marketing import team
        db = os.path.join(self.tmp.name, "robot.db")
        per_day = collections.Counter((row["day"], row["cube"]) for row in team.jobs(None, db) if row["cube"] != "captain")
        for (day, cube), count in per_day.items():
            self.assertLessEqual(count, team.limit(cube) if cube != "pinterest" else 5, (day, cube))

    def test_evening_card_stays_short(self):
        card = self.result["card"]
        self.assertLessEqual(len(card.splitlines()), 6)
        self.assertEqual(card.count("Next:"), 1)


if __name__ == "__main__":
    unittest.main()
