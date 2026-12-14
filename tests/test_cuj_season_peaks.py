"""CUJ-1: Jan-Mar peaks (new-year budget, debt, job search, freelancer records) in the existing season watcher:
4 weeks before each peak the matching live products go first on the shop front, in the Pin queue and in the
Captain's (channel) job order. Order only: no discounts, no urgency words. Faked clock."""
import datetime as dt
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import season  # noqa: E402
import shop_front  # noqa: E402

DEC15, JAN2, JAN20, MAR1 = (dt.date(2026, 12, 15), dt.date(2027, 1, 2), dt.date(2027, 1, 20), dt.date(2027, 3, 1))
MODELS = [{"title": t, "format": f, "url": "/" + f + "/"} for t, f in (
    ("Weekly Focus Planner", "planner"), ("Freelance Invoice Tracker", "freelance"),
    ("Pet Expense Sheet", "pet"), ("Monthly Budget Planner", "budget"), ("Debt Payoff Tracker", "debt"),
    ("Resume and Cover Letter Kit", "resume"))]


def keys(day):
    return [p["key"] for p in season.active_peaks(day)]


class Peaks(unittest.TestCase):
    def test_windows_on_the_four_clocks(self):
        self.assertEqual(keys(DEC15), ["new-year-budget", "debt", "job-search"])          # 3-4 weeks before Jan
        self.assertEqual(keys(JAN2), ["new-year-budget", "debt", "job-search", "freelancer-records"])
        self.assertEqual(keys(JAN20), ["new-year-budget", "debt", "job-search", "freelancer-records"])
        self.assertEqual(keys(MAR1), ["freelancer-records"])                                # tax season to 15 Apr
        self.assertEqual(keys(dt.date(2026, 11, 20)), [])
        self.assertEqual(keys(dt.date(2027, 4, 16)), [])

    def test_order_only_peak_products_first(self):
        title = lambda m: m["title"]
        dec = [m["title"] for m in season.peak_first(MODELS, title, DEC15)]
        self.assertEqual(dec[:3], ["Monthly Budget Planner", "Debt Payoff Tracker", "Resume and Cover Letter Kit"])
        self.assertEqual(dec[3:], ["Weekly Focus Planner", "Freelance Invoice Tracker", "Pet Expense Sheet"])
        mar = [m["title"] for m in season.peak_first(MODELS, title, MAR1)]
        self.assertEqual(mar[0], "Freelance Invoice Tracker")                             # "expense" matches too
        self.assertEqual(mar[1], "Pet Expense Sheet")
        self.assertEqual([m["title"] for m in season.peak_first(MODELS, title, dt.date(2026, 6, 1))],
                         [m["title"] for m in MODELS])                                     # no peak: unchanged


class ShopFront(unittest.TestCase):
    def body(self, day):
        cards = lambda items: "<cards>" + "|".join(m["title"] for m in items) + "</cards>"
        return shop_front.home_body(MODELS, cards, db_path=os.devnull + "x", today=day)

    def test_season_picks_at_top_without_urgency_or_discount(self):
        for day in (DEC15, JAN2, JAN20, MAR1):
            html = self.body(day)
            self.assertLess(html.index("Season picks"), html.index("Budget</h2>"))
            self.assertNotRegex(html.lower(), r"%|\boff\b|discount|\bsale\b|hurry|last chance|ends|only \d|limited|\$")
        self.assertIn("Season picks: new-year budgets, debt payoff, job search", self.body(DEC15))
        self.assertIn("Season picks: freelancer records</h2><cards>Freelance Invoice Tracker|Pet Expense Sheet",
                      self.body(MAR1))
        self.assertNotIn("Season picks", self.body(dt.date(2026, 6, 1)))


class Pins(unittest.TestCase):
    def test_pin_queue_gives_peak_packs_the_slots_first(self):
        import tempfile
        from unittest import mock
        import gumroad_autolist as auto
        import pin_designs
        records = {1: {"title": "Weekly Focus Planner"}, 2: {"title": "Resume and Cover Letter Kit"},
                   3: {"title": "Debt Payoff Tracker"}}
        approved = [(1, "u1", None), (2, "u2", None), (3, "u3", None)]
        for day, expect in ((dt.datetime(2026, 12, 15, 12, tzinfo=dt.timezone.utc), [3, 2, 1]),
                            (dt.datetime(2026, 6, 1, 12, tzinfo=dt.timezone.utc), [1, 2, 3])):
            seen = []
            with tempfile.TemporaryDirectory() as temp, \
                    mock.patch.object(pin_designs, "_approved", return_value=approved), \
                    mock.patch.object(auto, "records", return_value=records), \
                    mock.patch.object(auto, "enabled", return_value=True), \
                    mock.patch.object(auto.guardrails, "automation_allowed", return_value=True), \
                    mock.patch.object(pin_designs, "_hidden", side_effect=lambda aid, db=None: seen.append(aid) or True):
                self.assertEqual(pin_designs.post_ready(os.path.join(temp, "r.db"), None, day), [])
            self.assertEqual(seen, expect)

if __name__ == "__main__":
    unittest.main()
