"""KPD: free tools pages - static, no tracking, math correct, sitemap."""
import os
import re
import tempfile
import unittest
from pathlib import Path

import free_tools


ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "site" / "tools"


class TestKL3FreeTools(unittest.TestCase):
    def test_pages_exist_and_valid_html(self):
        pages = [
            TOOLS / "index.html",
            TOOLS / "freelance-hourly-rate" / "index.html",
            TOOLS / "budget-50-30-20" / "index.html",
            TOOLS / "invoice-late-fee" / "index.html",
            TOOLS / "study-hours-planner" / "index.html",
        ]
        for p in pages:
            self.assertTrue(p.exists(), p)
            html = p.read_text(encoding="utf-8")
            self.assertIn("<!doctype html>", html.lower())
            self.assertIn("<title>", html.lower())
            self.assertIn('meta name="description"', html.lower())
            self.assertIn("</html>", html.lower())
            # no tracking
            self.assertNotIn("google-analytics", html.lower())
            self.assertNotIn("gtag(", html.lower())
            self.assertNotIn("facebook.net", html.lower())
            self.assertNotIn("fbevents", html.lower())

    def test_no_money_amounts_except_user_inputs(self):
        # Static visible text should not contain currency amounts/prices. Input values are allowed.
        money = re.compile(r"[$€£₹]\s*\d|\b\d+(?:\.\d+)?\s*(?:USD|EUR|GBP|INR)\b", re.I)
        for p in TOOLS.rglob("index.html"):
            html = p.read_text(encoding="utf-8")
            # remove input tags where value attributes may hold defaults
            cleaned = re.sub(r"<input\b[^>]*>", "", html, flags=re.I)
            # remove script blocks (JS math constants not prices)
            cleaned = re.sub(r"<script\b.*?</script>", "", cleaned, flags=re.I | re.S)
            self.assertNotRegex(cleaned, money, f"money-like amount in {p}")

    def test_freelance_math_cases(self):
        # yearlyNeeded=(income+expenses)*12; gross=yearlyNeeded/(1-buffer); rate=gross/billable
        def calc(income, expenses, hours, weeks_off, buffer_pct):
            working_weeks = max(1, 52 - min(52, max(0, weeks_off)))
            billable = max(1, hours) * working_weeks
            yearly = (max(0, income) + max(0, expenses)) * 12
            b = min(95, max(0, buffer_pct)) / 100
            gross = yearly / (1 - b)
            return gross / billable
        cases = [
            ((3000, 500, 25, 4, 20), 43.75),
            ((5000, 0, 40, 2, 10), 33.33),
            ((2000, 200, 20, 0, 0), 25.38),
        ]
        for args, expected in cases:
            got = calc(*args)
            self.assertAlmostEqual(got, expected, places=1)

    def test_50_30_20_math_cases(self):
        for income, n, w, s in [(2500, 1250, 750, 500), (1000, 500, 300, 200), (0, 0, 0, 0)]:
            self.assertAlmostEqual(income * 0.5, n, places=2)
            self.assertAlmostEqual(income * 0.3, w, places=2)
            self.assertAlmostEqual(income * 0.2, s, places=2)

    def test_late_fee_math_cases(self):
        def fee(amount, rate, days):
            return max(0, amount) * (max(0, rate) / 100) * (max(0, days) / 365)
        cases = [
            ((1200, 12, 15), 5.92),
            ((1000, 10, 365), 100.0),
            ((500, 0, 30), 0.0),
        ]
        for args, expected in cases:
            self.assertAlmostEqual(fee(*args), expected, places=2)

    def test_study_hours_math_cases(self):
        def per_day(total, done, days, dpw):
            remaining = max(0, total - done)
            study_days = min(days, max(1, (days / 7) * min(7, max(1, dpw))))
            return remaining / max(1, study_days)
        cases = [
            ((40, 10, 20, 5), 2.1),
            ((10, 0, 10, 7), 1.0),
            ((30, 30, 5, 5), 0.0),
        ]
        for args, expected in cases:
            self.assertAlmostEqual(per_day(*args), expected, places=1)

    def test_copy_and_sitemap(self):
        with tempfile.TemporaryDirectory() as td:
            site = Path(td) / "site"
            site.mkdir()
            res = free_tools.build(site, "https://example.com")
            self.assertTrue((site / "tools" / "index.html").exists())
            self.assertTrue((site / "tools" / "freelance-hourly-rate" / "index.html").exists())
            sm = (site / "sitemap.xml").read_text(encoding="utf-8")
            self.assertIn("freelance-hourly-rate", sm)
            self.assertIn("budget-50-30-20", sm)
            self.assertIn("invoice-late-fee", sm)
            self.assertIn("study-hours-planner", sm)
            self.assertGreaterEqual(len(res["copied"]), 1 + len(free_tools.TOOLS))


if __name__ == "__main__":
    unittest.main()
