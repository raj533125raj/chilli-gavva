"""W6-A-2: products hidden by the Gumroad profile layout cannot be fixed by the official API, so /todo gets ONE
row with the clicks (not one row per product); unpublished products keep their own enable row; /hidden shows the
real reason per product."""
import datetime as dt
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "tests"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))
os.environ.setdefault("CHILLI_TEST", "1")

import guardrails  # noqa: E402
import gumroad_autolist as auto  # noqa: E402
import owner_todo  # noqa: E402
import public_store  # noqa: E402
from test_b11_f_todo import call  # noqa: E402

NOW = dt.datetime(2026, 12, 16, 9, 0, tzinfo=dt.timezone.utc)
PROFILE = "profile lo kanipinchaledu (section settings check cheyandi)"
UNPUB = "unpublished (API lo published kaadu)"


class ProfileLayoutRows(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = str(Path(tmp.name) / "robot.db")
        guardrails.connect(self.db).close()

    def save(self, hidden, api=9):
        auto.put(public_store.STATE_KEY, {"api": api, "public": api - len(hidden), "day": "2026-12-16",
                                          "hidden": hidden}, self.db)

    def test_seven_profile_products_make_one_profile_row(self):
        self.save([{"id": f"p{n}", "name": f"Pack {n}", "reason": PROFILE} for n in range(7)])
        rows = [i for i in owner_todo._all(self.db, NOW) if i["kind"] in ("profile", "hidden")]
        self.assertEqual([i["kind"] for i in rows], ["profile"])
        self.assertIn("7 product Sections lo add", rows[0]["what"])
        self.assertEqual(rows[0]["yes"], "Todo done profile sections")
        self.assertEqual(rows[0]["no"], "/hidden")

    def test_unpublished_products_keep_their_own_rows(self):
        self.save([{"id": "p1", "name": "Old Pack", "reason": UNPUB},
                   {"id": "p2", "name": "Other Pack", "reason": PROFILE}])
        rows = [i for i in owner_todo._all(self.db, NOW) if i["kind"] in ("profile", "hidden")]
        self.assertEqual(sorted(i["kind"] for i in rows), ["hidden", "profile"])
        hidden = next(i for i in rows if i["kind"] == "hidden")
        self.assertEqual(hidden["key"], "p1")
        self.assertIn("Store lo chupinchu", hidden["yes"])

    def test_no_hidden_products_means_no_profile_row(self):
        self.save([], api=25)
        self.assertEqual([i for i in owner_todo._all(self.db, NOW) if i["kind"] == "profile"], [])

    def test_done_profile_row_stays_out(self):
        self.save([{"id": "p1", "name": "Pack", "reason": PROFILE}])
        # lead 21 Dec: X26-A-2 — /setup owns the profile step, so /todo counts never show it (before or after done).
        self.assertNotIn("profile", owner_todo.counts(self.db, NOW).get("owner", {}))
        call("Todo done profile sections", self.db, NOW)
        self.assertNotIn("profile", owner_todo.counts(self.db, NOW).get("owner", {}))


class HiddenShowsRealReason(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = str(Path(tmp.name) / "robot.db")
        guardrails.connect(self.db).close()

    def test_hidden_text_names_each_product_and_reason(self):
        auto.put(public_store.STATE_KEY, {"api": 3, "public": 1, "day": "2026-12-16", "hidden": [
            {"id": "a", "name": "Garden Planner", "reason": PROFILE},
            {"id": "b", "name": "Pet Tracker", "reason": UNPUB}]}, self.db)
        text = public_store.hidden_text(self.db)
        self.assertIn("Garden Planner: " + PROFILE, text)
        self.assertIn("Pet Tracker: " + UNPUB, text)


if __name__ == "__main__":
    unittest.main()
