"""COC-1: fixed season calendar, priority 2-6 weeks before, niche ideas, Captain order, Sunday card line."""
import datetime as dt
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import season

D = dt.date


class SeasonCalendar(unittest.TestCase):
    def keys(self, day):
        return [s["key"] for s in season.active(day)]

    def test_every_month_of_the_year(self):
        # the 15th of each month of 2027 -> seasons in their priority window
        expected = {
            1: ["new-year", "tax"], 2: [], 3: [], 4: [], 5: [], 6: ["school"], 7: ["school"], 8: ["school"],
            9: ["holiday"], 10: ["holiday"], 11: ["holiday", "new-year"], 12: ["new-year", "tax"],
        }
        for month, keys in expected.items():
            with self.subTest(month=month):
                self.assertEqual(sorted(self.keys(D(2027, month, 15))), sorted(keys))

    def test_two_to_six_weeks_before(self):
        start = D(2027, 12, 1)
        self.assertNotIn("new-year", self.keys(start - dt.timedelta(days=43)))
        self.assertIn("new-year", self.keys(start - dt.timedelta(days=42)))   # 6 weeks before
        self.assertIn("new-year", self.keys(start - dt.timedelta(days=14)))   # 2 weeks before
        self.assertIn("school", self.keys(D(2027, 5, 20)))
        self.assertNotIn("school", self.keys(D(2027, 5, 19)))
        self.assertIn("holiday", self.keys(D(2027, 11, 16)))
        self.assertNotIn("holiday", self.keys(D(2027, 11, 17)))     # last 2 weeks: too late to push

    def test_crosses_new_year(self):
        self.assertEqual(season.dates(season.SEASONS[0], D(2027, 1, 10)), (D(2026, 12, 1), D(2027, 1, 31)))
        self.assertEqual(season.dates(season.SEASONS[0], D(2027, 1, 20)), (D(2027, 12, 1), D(2028, 1, 31)))

    def test_card_line(self):
        self.assertEqual(season.line(D(2026, 12, 20)), "Season: new-year planners (next 4 weeks)")
        self.assertEqual(season.line(D(2027, 3, 15)), "")
        self.assertTrue(season.line(D(2027, 7, 1)).startswith("Season: back-to-school and teacher planners (next "))
        self.assertNotRegex(season.line(D(2026, 12, 20)), r"[$]|\d+\.\d\d")

    def test_steady_niches_are_never_dropped(self):
        self.assertIn("niche_freelancer_trackers", season.STEADY["niches"])
        self.assertIn("niche_adhd_planners", season.STEADY["niches"])
        self.assertTrue(season.niche_priority("niche_freelancer_trackers", D(2027, 1, 10)))   # tax season
        self.assertFalse(season.niche_priority("niche_resume_bundle", D(2027, 1, 10)))

    def test_in_season_words(self):
        self.assertTrue(season.in_season("Holiday Gift Budget Spreadsheet", D(2027, 10, 1)))
        self.assertFalse(season.in_season("Holiday Gift Budget Spreadsheet", D(2027, 3, 15)))
        self.assertTrue(season.in_season("Teacher Lesson Planner", D(2027, 7, 1)))


class SeasonIdeasFirst(unittest.TestCase):
    def test_in_season_idea_picked_first_on_the_niche_night(self):
        import niche_topics
        import recipe_runner
        root = Path(__file__).resolve().parent.parent
        recipe = recipe_runner._load_yaml(str(root / "recipes" / "niche_budget_sheets.yaml"))
        with tempfile.TemporaryDirectory() as d:
            now = dt.datetime(2027, 10, 5, tzinfo=dt.timezone.utc)
            topics = [t["payload"]["topic"] for t in niche_topics.fresh_tasks(recipe, str(Path(d) / "t.db"), None, now)]
            self.assertIn("holiday gift budget", topics[0])
            self.assertTrue(topics[0].startswith("[Budget Sheets Agent]"))
        with tempfile.TemporaryDirectory() as d:
            quiet = dt.datetime(2027, 3, 15, tzinfo=dt.timezone.utc)
            topics = [t["payload"]["topic"] for t in niche_topics.fresh_tasks(recipe, str(Path(d) / "t.db"), None, quiet)]
            self.assertFalse(any("holiday" in t or "new-year" in t for t in topics))


class CaptainOrder(unittest.TestCase):
    def test_in_season_pack_first_among_equal_sales(self):
        from marketing import captain
        old = "2026-01-01T00:00:00Z"
        items = [{"id": 1, "title": "Resume Template Pack", "listed_ts": "2026-02-01T00:00:00Z"},
                 {"id": 2, "title": "Holiday Gift Budget Spreadsheet", "listed_ts": old},
                 {"id": 3, "title": "Freelance Invoice Tracker", "listed_ts": "2026-03-01T00:00:00Z"}]
        now = dt.datetime(2027, 10, 5, tzinfo=dt.timezone.utc)
        with patch("tg_listed.all_listed", return_value=items), patch("gumroad_sales.counts", return_value=[]):
            self.assertEqual([p["id"] for p in captain.products(None, now)][0], 2)
            quiet = dt.datetime(2027, 3, 15, tzinfo=dt.timezone.utc)
            self.assertEqual([p["id"] for p in captain.products(None, quiet)], [3, 1, 2])
        with patch("tg_listed.all_listed", return_value=items), \
                patch("gumroad_sales.counts", return_value=[{"id": 1, "sales": 2}]):
            self.assertEqual([p["id"] for p in captain.products(None, now)][0], 1)   # sales still win


if __name__ == "__main__":
    unittest.main()
