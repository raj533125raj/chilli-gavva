import unittest
from pathlib import Path
import tempfile

import price_advice
import guardrails


class PriceAdviceTests(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.addCleanup(self.td.cleanup)
        self.root = Path(self.td.name)
        self.db = self.root / "agent_data.db"
        self.products = self.root / "products"
        self.products.mkdir()
        # minimal snapshot source: product_counts reads real-products; fake via monkeypatch by creating upload pack structure is heavy.
        # Instead test compute/save with direct pack shape by patching _pack.
        self._orig = price_advice._pack

    def tearDown(self):
        price_advice._pack = self._orig

    def test_compute_band_and_launch_uses_lowest_when_owner_not_set(self):
        price_advice._pack = lambda aid, db_path=None, products_dir=None: {
            "id": 1, "format": "dated_planner", "niche": "2027 Planners Agent", "pages": 30, "files": 6, "folder": "1-pack"
        }
        advice = price_advice.save(1, self.db, self.products)
        self.assertEqual(advice["low_usd"], 5)
        self.assertEqual(advice["high_usd"], 10)
        price, source = price_advice.launch_price(1, self.db, self.products)
        self.assertEqual(source, "advice-low")
        self.assertEqual(price, 5)

    def test_owner_price_wins(self):
        price_advice._pack = lambda aid, db_path=None, products_dir=None: {
            "id": 2, "format": "planner", "niche": "ADHD Planners Agent", "pages": 10, "files": 3, "folder": "2-pack"
        }
        price_advice.save(2, self.db, self.products)
        price_advice.set_owner_price(2, 7, self.db)
        price, source = price_advice.launch_price(2, self.db, self.products)
        self.assertEqual((price, source), (7, "owner"))

    def test_format_owner_is_private_text(self):
        price_advice._pack = lambda aid, db_path=None, products_dir=None: {
            "id": 3, "format": "sheets", "niche": "Budget Sheets Agent", "pages": 0, "files": 4, "folder": "3-pack"
        }
        text = price_advice.format_owner(3, self.db, self.products)
        self.assertIn("private", text.lower())
        self.assertNotIn("http://", text)
        self.assertNotIn("https://", text)


if __name__ == "__main__":
    unittest.main()
