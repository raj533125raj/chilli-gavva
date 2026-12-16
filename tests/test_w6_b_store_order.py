"""W6-B-1: the guarded repair queue checks products the public store page shows first, then the ones only a
direct link reaches (from the once-a-day public check). Without a public check the API order stays."""
import datetime as dt
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
os.environ.setdefault("CHILLI_TEST", "1")

import guardrails  # noqa: E402
import gumroad_autolist as auto  # noqa: E402
import listing_repairs  # noqa: E402
import public_store  # noqa: E402

NOW = dt.datetime(2026, 12, 16, 9, 0, tzinfo=dt.timezone.utc)


def products():
    return [{"id": f"p{n}", "name": f"Pack {n}", "published": True} for n in range(1, 6)]


class StorePageFirst(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = str(Path(tmp.name) / "robot.db")
        guardrails.connect(self.db).close()

    def test_shown_products_first_then_direct_link_ones(self):
        auto.put(public_store.STATE_KEY, {"api": 5, "public": 3, "day": "2026-12-16", "hidden": [
            {"id": "p2", "name": "Pack 2", "reason": "profile lo kanipinchaledu"},
            {"id": "p4", "name": "Pack 4", "reason": "profile lo kanipinchaledu"}]}, self.db)
        order = [p["id"] for p in listing_repairs.store_page_first(products(), self.db)]
        self.assertEqual(order, ["p1", "p3", "p5", "p2", "p4"])

    def test_no_public_check_keeps_api_order(self):
        order = [p["id"] for p in listing_repairs.store_page_first(products(), self.db)]
        self.assertEqual(order, ["p1", "p2", "p3", "p4", "p5"])

    def test_check_with_nothing_hidden_keeps_api_order(self):
        auto.put(public_store.STATE_KEY, {"api": 5, "public": 5, "day": "2026-12-16", "hidden": []}, self.db)
        order = [p["id"] for p in listing_repairs.store_page_first(products(), self.db)]
        self.assertEqual(order, ["p1", "p2", "p3", "p4", "p5"])


if __name__ == "__main__":
    unittest.main()
