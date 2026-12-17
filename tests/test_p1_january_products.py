"""P1-C-1: the January products go draft -> pre-check -> council -> owner approval -> build -> truth -> kit ->
the guarded autolist's own pick list, on a faked clock before 26 Dec. Nothing is listed: the test stops at
gumroad_autolist.choices (no client, no token, /autolist switch untouched). Temporary folders only."""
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
import product_council
import product_pipeline
import proven_specs_p1
import sell_ready

NOW = dt.datetime(2026, 12, 20, 9, 0, tzinfo=dt.timezone.utc)      # before 26 Dec


class JanuaryProducts(unittest.TestCase):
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

    def spec(self, job):
        return next(s for s in draft_writer.PROVEN if s["job"] == job)

    def ship(self, job, agent):
        text = draft_writer.compose(self.spec(job), self.spec(job)["angles"][0])
        topic = f"[{agent}] {job}"
        self.assertEqual(product_council.precheck(text, topic, None, self.db), [])
        with mock.patch("guardrails.can_call_llm", return_value=True), \
                mock.patch("product_council._budget_mode", return_value="normal"):
            council = product_council.run_council(None, text, topic, ctx={"llm": lambda *a, **k: None},
                                                  db_path=self.db)
        self.assertEqual(council["verdict"], "PASS", council)
        aid = guardrails.request_approval("public_draft", f"Draft: {topic} (v1, rules)", text, db_path=self.db)
        self.assertTrue(guardrails.decide(aid, True, self.db, reason="owner"))       # the owner's approval
        results = product_pipeline.run_pending(self.db, self.out, llm=lambda *a, **k: None,
                                               notify_fn=lambda _t: True, day=NOW.date().isoformat())
        self.assertEqual([r["status"] for r in results if r["id"] == aid], ["prepared"], results)
        with product_pipeline.connect(self.db) as conn:
            status = conn.execute("SELECT status FROM product_deliveries WHERE approval_id=?", (aid,)).fetchone()[0]
        self.assertEqual(status, "ready")                                             # encrypted, private
        pack = next(path for pid, _t, path in sell_ready.find_all_ready_packs(self.out) if pid == aid)
        report = sell_ready.evaluate_pack(pack)
        self.assertEqual(report["status"], sell_ready.STATUS_SELLABLE, report["hard_fails"])
        self.assertEqual(report["checks"]["truth_check"]["verdict"], "ready")
        self.assertTrue((Path(pack) / "gumroad-upload" / "product.zip").is_file())   # the kit
        listing = (Path(pack) / "listing.txt").read_text(encoding="utf-8")
        self.assertFalse(sell_ready.check_money_text(listing))
        gumroad_autolist._ensure_profiles(self.out, self.db)
        picks = gumroad_autolist.choices(self.db, self.out, NOW, {"include": {aid}})
        self.assertEqual([p.aid for p in picks], [aid])                               # guarded autolist can pick it
        return pack, listing

    def test_family_monthly_budget_2027(self):
        _pack, listing = self.ship("2027 Family Monthly Budget", "Budget Sheets Agent")
        self.assertIn("2027", listing)
        self.assertNotRegex(listing, r"\b2026\b")

    def test_debt_payoff(self):
        _pack, listing = self.ship("Debt Payoff Tracker", "Budget Sheets Agent")
        self.assertIn("Debt List", listing)

    def test_freelancer_set_aside(self):
        _pack, listing = self.ship("Payment Set-Aside Tracker", "Freelancer Trackers Agent")
        self.assertIn("Payments Received", listing)
        self.assertNotRegex(listing.lower(), r"tax advice(?! )|we calculate your tax")

    def test_job_application_tracker(self):
        _pack, listing = self.ship("Job Application Tracker", "Resume Bundle Agent")
        self.assertIn("Interview Notes", listing)
        self.assertNotRegex(listing.lower(), r"get (?:the )?job|guarantee")

    @unittest.skipUnless(mockups.available(),
                     "needs poppler pdftoppm: a PDF pack's listing pictures are real pages rendered by pdftoppm, and the kit stage stops without them (cloud CI installs poppler-utils; see docs/Q1-CLOUD-TESTS.md)")
    def test_new_year_2027_planner(self):
        pack, listing = self.ship("2027 Goals And Monthly Routine", "2027 Planners Agent")
        self.assertIn("2027", listing)
        self.assertFalse(re.search(r"\b2026\b", listing))


if __name__ == "__main__":
    unittest.main()
