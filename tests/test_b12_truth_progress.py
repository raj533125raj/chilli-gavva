"""B12-E: 'Listings truth fix: N/19' every evening until every live listing passes; /fixes lists what is left."""
import datetime as dt
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
os.environ.setdefault("CHILLI_TEST", "1")

import guardrails  # noqa: E402
import listing_repairs  # noqa: E402

NOW = dt.datetime(2026, 12, 16, 14, 0, tzinfo=dt.timezone.utc)
CHAT = int("1234" "5678")


def products(n):
    return [{"id": f"p{i}", "name": f"Planner {i}", "published": True} for i in range(n)]


class TruthProgress(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = str(Path(tmp.name) / "robot.db")
        guardrails.connect(self.db).close()
        self.bad = {"p1", "p2", "p3", "p4", "p5"}
        self.nofiles = {"p19"}

        def plan(product, folder, live=()):
            if product["id"] in self.bad:
                return {"name": "True Title"}, ["title must name what is inside: planner"]
            return {}, []
        for target, kwargs in (("listing_repairs.truth_plan", {"side_effect": plan}),
                               ("listing_repairs.audit.local_pack",
                                {"side_effect": lambda p, db, root: None if p["id"] in self.nofiles else Path("/x")})):
            patch = mock.patch(target, **kwargs)
            patch.start()
            self.addCleanup(patch.stop)

    def save(self, now=NOW):
        return listing_repairs.save_truth_progress(products(20), self.db, None, now)

    def test_counts_and_evening_line_until_all_pass(self):
        row = self.save()
        # W6-B-2: denominator = every live listing (20); the one without files is listed, never "passing"
        self.assertEqual((row["passing"], row["total"], row["unknown"]), (14, 20, 1))
        self.assertEqual(listing_repairs.truth_evening_line(self.db, NOW), "Listings truth fix: 14/20 (/fixes)")
        self.bad = {"p1"}
        self.save(NOW + dt.timedelta(days=1))
        self.assertEqual(listing_repairs.truth_evening_line(self.db, NOW + dt.timedelta(days=1)),
                         "Listings truth fix: 18/20 (/fixes)")
        self.bad = set()
        self.nofiles = set()   # the files of p19 arrive
        day3 = NOW + dt.timedelta(days=2)
        self.save(day3)
        self.assertEqual(listing_repairs.truth_evening_line(self.db, day3), "Listings truth fix: 20/20 ✅")
        self.save(day3 + dt.timedelta(days=1))
        self.assertEqual(listing_repairs.truth_evening_line(self.db, day3 + dt.timedelta(days=1)), "")   # said once

    def test_our_own_fix_counts_as_passing(self):
        with mock.patch("listing_repairs.already_ours", side_effect=lambda p, db=None: p["id"] == "p1"):
            row = self.save()
        self.assertEqual(row["passing"], 15)

    def test_fixes_lists_what_is_left(self):
        self.save()
        import telegram_inbox
        import tg_truth
        handled, reply = telegram_inbox.call_plugins("/fixes", "fixture", CHAT, db_path=self.db, now=NOW,
                                                     plugins=[tg_truth])
        text = reply["text"] if isinstance(reply, dict) else reply
        self.assertTrue(handled)
        self.assertIn("Listings truth fix: 14/20", text)
        self.assertIn("- Planner 1:", text)
        self.assertIn("Next: /listed chudandi (robot rojuki 3", text)


if __name__ == "__main__":
    unittest.main()
