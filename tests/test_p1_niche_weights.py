"""P1-H-1: weekly small weight on niche scores from real views/sales/utm; capped; no data keeps weights."""
import datetime as dt
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import guardrails
import niche_scores
import niche_weights as nw

MON = dt.datetime(2027, 1, 11, 9, 0, tzinfo=dt.timezone.utc)      # ISO week 2027-W02


def week(n):
    return MON + dt.timedelta(days=7 * n)


class Weights(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db = str(Path(temp.name) / "robot.db")
        self.budget = guardrails.request_approval("public_draft", "Draft: [Budget Sheets Agent] Family Budget", "x",
                                                  db_path=self.db)
        self.focus = guardrails.request_approval("public_draft", "Draft: [ADHD Planners Agent] Focus Planner", "x",
                                                 db_path=self.db)
        with sqlite3.connect(self.db) as conn:
            conn.execute("CREATE TABLE IF NOT EXISTS sell_test_stats (approval_id INTEGER NOT NULL, day TEXT NOT NULL, "
                         "views INTEGER NOT NULL CHECK(views>=0), sales INTEGER NOT NULL CHECK(sales>=0 AND sales<=views), "
                         "PRIMARY KEY(approval_id,day))")

    def stat(self, aid, when, views, sales):
        with sqlite3.connect(self.db) as conn:
            conn.execute("INSERT OR REPLACE INTO sell_test_stats VALUES(?,?,?,?)",
                         (aid, when.date().isoformat(), views, sales))

    def tagged_sale(self, aid, when, sale_id, source="pins", real=1):
        import gumroad_sales
        with sqlite3.connect(self.db) as conn:
            gumroad_sales.schema(conn)
            conn.execute("INSERT INTO gumroad_sales VALUES(?,?,?,?,?,?,0)",
                         (sale_id, aid, when.isoformat(), when.date().isoformat(), 1, 1))
            conn.execute("INSERT INTO sale_sources VALUES(?,?,?,?,?,0)", (sale_id, 1, source, "utm_source", real))

    def test_no_data_keeps_weights(self):
        self.assertEqual(nw.update(self.db, MON), {})
        self.assertEqual(nw.update(self.db, week(1)), {})
        rows = niche_scores.results(nw.weights(self.db))
        self.assertEqual([r["score_35"] for r in rows], [r["score_35"] for r in niche_scores.results()])
        self.assertEqual({r["weight"] for r in rows}, {1.0})

    def test_sales_up_views_without_sales_down_small_steps(self):
        self.stat(self.budget, MON - dt.timedelta(days=1), 40, 2)
        self.stat(self.focus, MON - dt.timedelta(days=2), 45, 0)
        got = nw.update(self.db, MON)
        self.assertEqual(got, {"niche_budget_sheets": 1.02, "niche_adhd_planners": 0.98})

    def test_capped_after_many_weeks(self):
        for n in range(15):
            self.stat(self.budget, week(n) - dt.timedelta(days=1), 50, 1)
            self.stat(self.focus, week(n) - dt.timedelta(days=1), 50, 0)
            got = nw.update(self.db, week(n))
        self.assertEqual(got["niche_budget_sheets"], nw.HIGH)
        self.assertEqual(got["niche_adhd_planners"], nw.LOW)
        for row in niche_scores.results(got):
            self.assertLessEqual(abs(row["score_35"] - row["score_35_raw"]), 3)

    def test_once_per_week(self):
        self.stat(self.budget, MON - dt.timedelta(days=1), 40, 1)
        nw.update(self.db, MON)
        again = nw.update(self.db, MON + dt.timedelta(days=3))
        self.assertEqual(again["niche_budget_sheets"], 1.02)

    def test_old_numbers_outside_the_week_ignored(self):
        self.stat(self.budget, MON - dt.timedelta(days=20), 40, 3)
        self.assertEqual(nw.update(self.db, MON), {})

    def test_few_views_or_unknown_is_no_data(self):
        self.stat(self.focus, MON - dt.timedelta(days=1), 10, 0)
        self.assertEqual(nw.update(self.db, MON), {})
        self.assertEqual(nw.step_for({"views": 10, "sales": 0, "tagged": 0})[0], 0.0)

    def test_tagged_sale_counts_and_untagged_does_not(self):
        self.tagged_sale(self.focus, MON - dt.timedelta(days=1), "s1")
        self.tagged_sale(self.budget, MON - dt.timedelta(days=1), "s2", source="direct")
        ev = nw.evidence(self.db, MON)
        self.assertEqual(ev["niche_adhd_planners"]["tagged"], 1)
        self.assertEqual(ev.get("niche_budget_sheets", {}).get("tagged", 0), 0)

    def test_weight_can_tip_pass_line_only_slightly(self):
        low = dict(niche_scores.CANDIDATES[0], key="edge", demand_score=18, competition_score=16, fit_score=19,
                   effort_score=19)                       # total 72 -> 25/35 exactly
        raw = niche_scores.score(low)
        self.assertEqual(raw["score_35"], 25)
        down = niche_scores.score(low, {"niche_budget_sheets": 0.5})   # out-of-range weight is clamped
        self.assertEqual(down["weight"], nw.LOW)
        self.assertGreaterEqual(down["score_35"], 22)
        self.assertLessEqual(niche_scores.score(low, {"niche_budget_sheets": 9})["score_35"], 28)

    def test_seed_uses_weights_and_still_runs_without_numbers(self):
        self.assertGreaterEqual(niche_scores.seed(self.db, MON), 1)


if __name__ == "__main__":
    unittest.main()
