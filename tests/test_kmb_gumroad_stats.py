"""KMB: sell-test stats come from Gumroad API/sales ledger, owner override optional."""
import datetime as dt
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import selltest
from tests.test_cxx_selltest import choices, NOW


class KMBGumroadStatsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.db = str(self.root / "test.db")
        self.products = self.root / "products"
        self.products.mkdir()
        with mock.patch.object(selltest, "candidates", return_value=choices()):
            selltest.start(self.db, self.products, NOW)

    def test_sales_from_gumroad_ledger_views_unknown_when_api_has_no_views(self):
        import gumroad_sales
        # fake official sales count row
        with mock.patch.object(gumroad_sales, "counts", return_value=[{"id": 1, "day": "2026-11-23", "sales": 1}]):
            with mock.patch.object(gumroad_sales, "watch", return_value=0):
                with mock.patch.object(selltest, "refresh_auto_stats", wraps=selltest.refresh_auto_stats):
                    # no client/product views
                    res = selltest.refresh_auto_stats(self.db, NOW, client=None)
        rows = selltest.stats(self.db, now=NOW, refresh=False)
        r1 = [r for r in rows if r["id"] == 1 and r["day"] == "2026-11-23"][0]
        self.assertEqual(r1["sales"], 1)
        self.assertTrue(r1.get("views_unknown"))

    def test_manual_override_wins(self):
        with mock.patch.object(selltest, "refresh_auto_stats", return_value={"status": "ok"}):
            selltest.save_stats(1, 120, 2, self.db, NOW)
            rows = selltest.stats(self.db, now=NOW, refresh=False)
        row = [r for r in rows if r["id"] == 1][0]
        self.assertEqual(row["views"], 120)
        self.assertEqual(row["sales"], 2)
        self.assertEqual(row["source"], "manual")

    def test_api_down_does_not_invent_zero_sales(self):
        # no prior auto record, API unavailable, no ledger sales -> no fake row
        with mock.patch("gumroad_sales.watch", side_effect=RuntimeError("down")):
            with mock.patch("gumroad_sales.counts", return_value=[]):
                with mock.patch("gumroad_autolist.configured_token", return_value=""):
                    selltest.refresh_auto_stats(self.db, NOW, client=None)
        rows = selltest.stats(self.db, now=NOW, refresh=False)
        self.assertEqual(rows, [])

    def test_api_product_views_used_when_available(self):
        class FakeClient:
            def get_product(self, pid):
                return {"sales_count": 3, "page_views_count": 120}
        with mock.patch("gumroad_sales.watch", return_value=0):
            with mock.patch("gumroad_sales.counts", return_value=[{"id": 1, "day": "2026-11-23", "sales": 1}]):
                with mock.patch("gumroad_autolist.records", return_value={1: {"aid": 1, "product_id": "p1"}}):
                    selltest.refresh_auto_stats(self.db, NOW, client=FakeClient())
        row = [r for r in selltest.stats(self.db, now=NOW, refresh=False) if r["id"] == 1][0]
        self.assertEqual(row["views"], 120)
        self.assertFalse(row.get("views_unknown"))
        self.assertEqual(row["sales"], 1)  # ledger sales are source of truth per day

    def test_report_block_does_not_ask_manual_entry(self):
        with mock.patch.object(selltest, "refresh_auto_stats", return_value={"status": "ok"}):
            text = selltest.report_block(self.db, NOW, self.products)
        self.assertNotIn("numbers enter cheyaledu", text)
        self.assertIn("override", text.lower())


if __name__ == "__main__":
    unittest.main()
