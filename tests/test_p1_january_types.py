"""P1-I-1: two more January product types (2027 habit tracker, sinking funds savings tracker) score >= 25/35 and go
the normal path: niche topic pool -> rules writer draft -> pre-check -> council -> owner approval -> build -> truth ->
kit -> the guarded autolist's pick list. Faked clock; temporary folders; nothing is listed."""
import datetime as dt
import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import draft_writer
import guardrails
import gumroad_autolist
import mockups
import niche_scores_jan
import niche_topics
import product_council
import product_pipeline
import proven_specs_p1
import sell_ready

NOW = dt.datetime(2026, 12, 20, 9, 0, tzinfo=dt.timezone.utc)


class Scores(unittest.TestCase):
    def test_both_pass_and_no_food(self):
        rows = {r["key"]: r for r in niche_scores_jan.results()}
        self.assertEqual(set(rows), {"habit_2027", "sinking_funds"})
        for row in rows.values():
            self.assertGreaterEqual(row["score_35"], 25)
            self.assertNotRegex(row["topic"].lower(), r"meal|grocer|food|recipe")
        import workforce
        self.assertTrue(all(not workforce.off_limits(r["topic"]) for r in rows.values()))

    def test_doc_is_current(self):
        self.assertEqual(niche_scores_jan.DOC.read_text(encoding="utf-8"), niche_scores_jan.doc_text())

    def test_seeded_once_into_the_right_pools(self):
        with tempfile.TemporaryDirectory() as temp:
            db = os.path.join(temp, "robot.db")
            self.assertEqual(niche_scores_jan.seed(db, NOW), 2)
            self.assertEqual(niche_scores_jan.seed(db, NOW), 0)
            conn = niche_topics.connect(db)
            rows = conn.execute("SELECT niche, status FROM niche_topics WHERE source=? ORDER BY niche",
                                (niche_scores_jan.SOURCE,)).fetchall()
            conn.close()
        self.assertEqual(rows, [("niche_budget_sheets", "new"), ("niche_planners_2027", "new")])

    def test_weekly_scout_run_seeds_them(self):
        import niche_scout
        with tempfile.TemporaryDirectory() as temp:
            db = os.path.join(temp, "robot.db")
            niche_scout.run(db, temp, NOW)
            conn = niche_topics.connect(db)
            n = conn.execute("SELECT COUNT(*) FROM niche_topics WHERE source=?", (niche_scores_jan.SOURCE,)).fetchone()[0]
            conn.close()
        self.assertEqual(n, 2)


class NormalPath(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db = os.path.join(temp.name, "robot.db")
        self.out = os.path.join(temp.name, "products")
        os.makedirs(self.out)
        for patch in (mock.patch.dict(os.environ, {"DB_KEY": "fixture-key"}),
                      mock.patch("guardrails.is_killed", return_value=False),
                      mock.patch("rest_window.in_rest_window", return_value=False),
                      mock.patch("guardrails.can_call_llm", return_value=False)):
            patch.start()
            self.addCleanup(patch.stop)
        proven_specs_p1.install(draft_writer)
        self.addCleanup(proven_specs_p1.uninstall, draft_writer)

    def draft(self, key, agent):
        row = next(r for r in niche_scores_jan.results() if r["key"] == key)
        topic = f"[{agent}] {row['topic']}"
        text, why = draft_writer.write_rules_draft(topic, self.db, self.out, NOW)
        self.assertTrue(text, why)
        self.assertEqual(product_council.precheck(text, topic, None, self.db), [])
        with mock.patch("guardrails.can_call_llm", return_value=True), \
                mock.patch("product_council._budget_mode", return_value="normal"):
            council = product_council.run_council(None, text, topic, ctx={"llm": lambda *a, **k: None},
                                                  db_path=self.db)
        self.assertEqual(council["verdict"], "PASS", council)
        aid = guardrails.request_approval("public_draft", f"Draft: [{agent}] {row['idea']} (v1, rules)",
                                          council.get("draft_text") or text, db_path=self.db)
        self.assertEqual(guardrails.get_approval(aid, self.db)["status"], "pending")    # waits for the owner
        return aid, why

    def build(self, aid):
        self.assertTrue(guardrails.decide(aid, True, self.db, reason="owner"))
        results = product_pipeline.run_pending(self.db, self.out, llm=lambda *a, **k: None,
                                               notify_fn=lambda _t: True, day=NOW.date().isoformat())
        self.assertEqual([r["status"] for r in results if r["id"] == aid], ["prepared"], results)
        pack = next(path for pid, _t, path in sell_ready.find_all_ready_packs(self.out) if pid == aid)
        report = sell_ready.evaluate_pack(pack)
        self.assertEqual(report["status"], sell_ready.STATUS_SELLABLE, report["hard_fails"])
        self.assertEqual(report["checks"]["truth_check"]["verdict"], "ready")
        self.assertTrue((Path(pack) / "gumroad-upload" / "product.zip").is_file())
        listing = (Path(pack) / "listing.txt").read_text(encoding="utf-8")
        self.assertFalse(sell_ready.check_money_text(listing))
        gumroad_autolist._ensure_profiles(self.out, self.db)
        self.assertEqual([p.aid for p in gumroad_autolist.choices(self.db, self.out, NOW, {"include": {aid}})], [aid])
        return listing

    def test_sinking_funds_end_to_end(self):
        aid, why = self.draft("sinking_funds", "Budget Sheets Agent")
        self.assertIn("Sinking Funds Savings Tracker", why)
        listing = self.build(aid)
        self.assertNotRegex(listing.lower(), r"financial advice(?! )|guarantee")

    def test_habit_tracker_reaches_owner_approval(self):
        _aid, why = self.draft("habit_2027", "2027 Planners Agent")
        self.assertIn("2027 Habit Tracker", why)

    @unittest.skipUnless(mockups.available(),
                     "needs poppler pdftoppm: a PDF pack's listing pictures are real pages rendered by pdftoppm, and the kit stage stops without them (cloud CI installs poppler-utils; see docs/Q1-CLOUD-TESTS.md)")
    def test_habit_tracker_end_to_end(self):
        aid, _why = self.draft("habit_2027", "2027 Planners Agent")
        listing = self.build(aid)
        self.assertIn("2027", listing)
        self.assertFalse(re.search(r"\b2026\b", listing))


if __name__ == "__main__":
    unittest.main()
