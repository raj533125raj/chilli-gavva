"""Q1-B-1: February products (couples savings goals, wedding budget, 2027 self-care habit tracker) score >= 25/35,
join their niche pools only in season (15 Dec - 7 Feb), and go the normal path on a faked 5 Jan 2027 clock:
topic -> rules writer draft -> pre-check -> council -> owner approval -> build -> truth -> kit -> autolist pick
list, all before 20 Jan. Temporary folders; nothing is listed or posted."""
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
import niche_scores_feb
import niche_topics
import product_council
import product_pipeline
import proven_specs_p1
import sell_ready

NOW = dt.datetime(2027, 1, 5, 9, 0, tzinfo=dt.timezone.utc)
ADVICE = re.compile(r"(?i)(?<!not )financial advice|guarantee|cure|heal|treat(?:s|ment)|diagnos|therapy|anxiety|"
                    r"depress|adhd|weight loss|lose weight")


class Scores(unittest.TestCase):
    def test_three_pass_no_claims(self):
        rows = {r["key"]: r for r in niche_scores_feb.results()}
        self.assertEqual(set(rows), {"couples_savings", "wedding_budget", "selfcare_2027"})
        import workforce
        for row in rows.values():
            self.assertGreaterEqual(row["score_35"], 25, row["idea"])
            self.assertFalse(ADVICE.search(row["topic"]), row["topic"])
            self.assertFalse(workforce.off_limits(row["topic"]))
            self.assertIn("not verified", " ".join(row["reasons"].values()))

    def test_doc_is_current(self):
        self.assertEqual(niche_scores_feb.DOC.read_text(encoding="utf-8"), niche_scores_feb.doc_text())

    def test_season_window_and_ready_date(self):
        utc = dt.timezone.utc
        self.assertTrue(niche_scores_feb.in_season(dt.datetime(2026, 12, 15, tzinfo=utc)))
        self.assertTrue(niche_scores_feb.in_season(NOW))
        self.assertTrue(niche_scores_feb.in_season(dt.datetime(2027, 2, 7, tzinfo=utc)))
        self.assertFalse(niche_scores_feb.in_season(dt.datetime(2027, 2, 8, tzinfo=utc)))
        self.assertFalse(niche_scores_feb.in_season(dt.datetime(2026, 12, 14, tzinfo=utc)))
        self.assertEqual(niche_scores_feb.ready_by(dt.datetime(2026, 12, 20, tzinfo=utc)), dt.date(2027, 1, 20))
        self.assertEqual(niche_scores_feb.ready_by(NOW), dt.date(2027, 1, 20))

    def test_seeded_once_in_season_never_out_of_season(self):
        with tempfile.TemporaryDirectory() as temp:
            db = os.path.join(temp, "robot.db")
            self.assertEqual(niche_scores_feb.seed(db, dt.datetime(2026, 11, 30, tzinfo=dt.timezone.utc)), 0)
            self.assertEqual(niche_scores_feb.seed(db, NOW), 3)
            self.assertEqual(niche_scores_feb.seed(db, NOW), 0)
            conn = niche_topics.connect(db)
            rows = conn.execute("SELECT niche, status FROM niche_topics WHERE source=? ORDER BY niche",
                                (niche_scores_feb.SOURCE,)).fetchall()
            conn.close()
        self.assertEqual(rows, [("niche_budget_sheets", "new"), ("niche_budget_sheets", "new"),
                                ("niche_planners_2027", "new")])

    def test_scout_run_seeds_them(self):
        import niche_scout
        with tempfile.TemporaryDirectory() as temp:
            db = os.path.join(temp, "robot.db")
            niche_scout.run(db, temp, NOW)
            conn = niche_topics.connect(db)
            n = conn.execute("SELECT COUNT(*) FROM niche_topics WHERE source=?", (niche_scores_feb.SOURCE,)).fetchone()[0]
            conn.close()
        self.assertEqual(n, 3)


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
        row = next(r for r in niche_scores_feb.results() if r["key"] == key)
        topic = f"[{agent}] {row['topic']}"
        text, why = draft_writer.write_rules_draft(topic, self.db, self.out, NOW)
        self.assertTrue(text, why)
        self.assertIn(row["idea"].split()[-1], why)
        self.assertNotRegex(text.splitlines()[0], r"(?i)\b(\w+) \1\b")                  # no "Couples Couples"
        self.assertFalse(ADVICE.search(text), text)
        self.assertEqual(product_council.precheck(text, topic, None, self.db), [])
        with mock.patch("guardrails.can_call_llm", return_value=True), \
                mock.patch("product_council._budget_mode", return_value="normal"):
            council = product_council.run_council(None, text, topic, ctx={"llm": lambda *a, **k: None},
                                                  db_path=self.db)
        self.assertEqual(council["verdict"], "PASS", council)
        aid = guardrails.request_approval("public_draft", f"Draft: [{agent}] {row['idea']} (v1, rules)",
                                          council.get("draft_text") or text, db_path=self.db)
        self.assertEqual(guardrails.get_approval(aid, self.db)["status"], "pending")    # waits for the owner
        return aid

    def build(self, aid):
        self.assertTrue(guardrails.decide(aid, True, self.db, reason="owner"))       # the owner's approval
        results = product_pipeline.run_pending(self.db, self.out, llm=lambda *a, **k: None,
                                               notify_fn=lambda _t: True, day=NOW.date().isoformat())
        self.assertEqual([r["status"] for r in results if r["id"] == aid], ["prepared"], results)
        self.assertLess(NOW.date(), niche_scores_feb.ready_by(NOW))                    # ready before 20 Jan
        pack = next(path for pid, _t, path in sell_ready.find_all_ready_packs(self.out) if pid == aid)
        report = sell_ready.evaluate_pack(pack)
        self.assertEqual(report["status"], sell_ready.STATUS_SELLABLE, report["hard_fails"])
        self.assertEqual(report["checks"]["truth_check"]["verdict"], "ready")
        self.assertTrue((Path(pack) / "gumroad-upload" / "product.zip").is_file())  # the kit
        listing = (Path(pack) / "listing.txt").read_text(encoding="utf-8")
        self.assertFalse(sell_ready.check_money_text(listing))
        self.assertFalse(ADVICE.search(listing), listing)
        gumroad_autolist._ensure_profiles(self.out, self.db)
        self.assertEqual([p.aid for p in gumroad_autolist.choices(self.db, self.out, NOW, {"include": {aid}})], [aid])
        return listing

    def test_couples_savings_goals(self):
        listing = self.build(self.draft("couples_savings", "Budget Sheets Agent"))
        self.assertIn("Goal Progress", listing)

    def test_wedding_budget(self):
        listing = self.build(self.draft("wedding_budget", "Budget Sheets Agent"))
        self.assertIn("Vendors", listing)

    def test_selfcare_reaches_owner_approval(self):
        self.draft("selfcare_2027", "2027 Planners Agent")

    @unittest.skipUnless(mockups.available(),
                         "needs poppler pdftoppm: a PDF pack's listing pictures are real pages rendered by pdftoppm, "
                         "and the kit stage stops without them (see docs/Q1-CLOUD-TESTS.md)")
    def test_selfcare_end_to_end(self):
        listing = self.build(self.draft("selfcare_2027", "2027 Planners Agent"))
        self.assertIn("2027", listing)
        self.assertFalse(re.search(r"\b2026\b", listing))


if __name__ == "__main__":
    unittest.main()
