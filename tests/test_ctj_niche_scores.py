"""CTJ-1: the two research niches are scored with the existing scout scorer; only >= 25/35 goes to the factory
(a priority topic of the normal niche agent, owner approval unchanged); no medical claims."""
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("CHILLI_TEST", "1")

import niche_scores  # noqa: E402



class Scores(unittest.TestCase):
    def test_existing_scout_scorer_and_35_scale(self):
        rows = {r["key"]: r for r in niche_scores.results()}
        self.assertEqual(rows["family_budget"]["total_score"], 80)
        self.assertEqual(rows["family_budget"]["score_35"], 28)
        self.assertEqual(rows["focus_planner"]["score_35"], 28)
        self.assertTrue(all(r["passed"] for r in rows.values()))

    def test_below_pass_mark_is_not_seeded(self):
        low = dict(niche_scores.CANDIDATES[1], key="low", demand_score=10, competition_score=10, fit_score=10,
                   effort_score=10)
        with mock.patch.object(niche_scores, "CANDIDATES", [low]):
            row = niche_scores.results()[0]
            self.assertEqual(row["score_35"], 14)
            self.assertFalse(row["passed"])
            self.assertEqual(niche_scores.seeds_for("niche_adhd_planners"), [])

    def test_seeds_go_to_their_own_niche_only(self):
        self.assertEqual(len(niche_scores.seeds_for("niche_budget_sheets")), 1)
        self.assertEqual(len(niche_scores.seeds_for("niche_adhd_planners")), 1)
        self.assertEqual(niche_scores.seeds_for("niche_resume_bundle"), [])

    def test_no_medical_claim_in_the_focus_planner(self):
        import title_safety
        topic = niche_scores.seeds_for("niche_adhd_planners")[0]
        self.assertIn("planning tool only", topic)
        self.assertEqual(title_safety.sanitize_claim_text(topic), topic)   # only honest negations
        for word in ("cure", "treat ", "therapy", "diagnos"):
            self.assertNotIn(word, topic.replace("no medical or health claims", ""))

    def test_seed_reaches_the_niche_topic_pool_once(self):
        import niche_topics
        with tempfile.TemporaryDirectory() as tmp:
            db = os.path.join(tmp, "robot.db")
            self.assertEqual(niche_scores.seed(db), 2)
            self.assertEqual(niche_scores.seed(db), 0)          # never twice
            conn = niche_topics.connect(db)
            rows = conn.execute("SELECT niche, status, source FROM niche_topics ORDER BY niche").fetchall()
            conn.close()
        self.assertEqual(rows, [("niche_adhd_planners", "new", "research-score"),
                                ("niche_budget_sheets", "new", "research-score")])

    def test_weekly_scout_run_seeds(self):
        import datetime as dt
        import niche_scout
        import niche_topics
        with tempfile.TemporaryDirectory() as tmp:
            db = os.path.join(tmp, "robot.db")
            monday = dt.datetime(2026, 12, 7, 6, tzinfo=dt.timezone.utc)
            niche_scout.run(db, tmp, monday)
            conn = niche_topics.connect(db)
            count = conn.execute("SELECT COUNT(*) FROM niche_topics WHERE source='research-score'").fetchone()[0]
            conn.close()
        self.assertEqual(count, 2)

    def test_doc_is_current(self):
        self.assertEqual(niche_scores.DOC.read_text(), niche_scores.doc_text())


if __name__ == "__main__":
    unittest.main()
