"""CNA-2: the Doctor asks the owner only after every automatic fix, with ONE button action, ONCE.

Live 2 Dec: "Doctor: needs owner review after 7 failed heal attempts (Product #8: truth_or_build: Spec could
not be read)" every day. Old stuck items (> 3 days, >= 7 fails) are parked automatically, not shown daily.
"""
import datetime as dt
import os
import sqlite3
import tempfile
import unittest
from unittest import mock

import doctor
import guardrails
import product_pipeline
import promise_check

NOW = dt.datetime(2026, 12, 2, 6, 0, tzinfo=dt.timezone.utc)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = os.path.join(self.tmp.name, "agent_data.db")
        guardrails.connect(self.db).close()
        product_pipeline.connect(self.db).close()
        doctor.connect(self.db).close()

    def approved(self, days_ago=4, fails=0, status="retry", reason="Product #1: truth_or_build: Spec could not be read"):
        stamp = (NOW - dt.timedelta(days=days_ago)).replace(tzinfo=None).isoformat()
        with guardrails.connect(self.db) as conn:
            aid = conn.execute("INSERT INTO approvals (ts, kind, title, payload, review, status, decided_ts) VALUES "
                               "(?, 'public_draft', 'Draft: [Budget Sheets Agent] X', 'PRODUCT NAME: X', '', 'approved', ?)",
                               (stamp, stamp)).lastrowid
        with product_pipeline.connect(self.db) as conn:
            conn.execute("INSERT INTO product_deliveries (approval_id, status, reason, fails) VALUES (?, ?, ?, ?)",
                         (aid, status, reason, fails))
        return aid

    def delivery(self, aid):
        with sqlite3.connect(self.db) as conn:
            return conn.execute("SELECT status, reason, force_fallback FROM product_deliveries WHERE approval_id=?",
                                (aid,)).fetchone()

    def heal_on(self, day):
        when = dt.datetime(2026, 12, day, 9, 0, tzinfo=dt.timezone.utc)
        with mock.patch.object(doctor, "is_healed_today", return_value=False), \
                mock.patch.object(doctor, "_backup_checkable", return_value=False):
            return doctor.heal_stuck_items(db_path=self.db, now_ts=when.timestamp())


class FixLadder(Base):
    def test_three_different_fixes_then_owner_once(self):
        aid = self.approved(days_ago=1)
        self.heal_on(1)                                       # fix 1: retry
        self.assertEqual(self.delivery(aid)[0], "building")
        with product_pipeline.connect(self.db) as conn:     # the build failed again
            conn.execute("UPDATE product_deliveries SET status='retry', lease_until=0 WHERE approval_id=?", (aid,))
        self.heal_on(2)                                       # fix 2: fallback spec
        self.assertEqual(self.delivery(aid)[2], 1)
        self.assertTrue(product_pipeline.forced_fallback(aid, self.db))
        self.heal_on(3)                                       # fix 3: fresh build
        with sqlite3.connect(self.db) as conn:
            remedies = [r[0] for r in conn.execute("SELECT status FROM doctor_cases WHERE step=? ORDER BY id",
                                                   (f"pipeline_stage:{aid}",))]
        self.assertEqual(remedies, ["retry_scheduled", "fallback_spec", "fresh_build"])
        result = self.heal_on(4)                              # every automatic fix tried -> owner
        self.assertEqual(result["needs_owner"], 1)
        status, reason, _ = self.delivery(aid)
        self.assertEqual(status, "needs_owner")
        self.assertIn("robot 3 auto-fixes try chesindi", reason)
        self.assertEqual(reason.count("Next:"), 1)
        self.assertIn(f"Next: /view {aid} lo Reject button", reason)
        # The build queue tries it again; the Doctor does NOT report it again every day.
        with product_pipeline.connect(self.db) as conn:
            conn.execute("UPDATE product_deliveries SET status='retry' WHERE approval_id=?", (aid,))
        again = self.heal_on(5)
        self.assertEqual(again["needs_owner"], 0)
        with sqlite3.connect(self.db) as conn:
            owner_cases = conn.execute("SELECT COUNT(*) FROM doctor_cases WHERE step=? AND status='needs_owner'",
                                       (f"pipeline_stage:{aid}",)).fetchone()[0]
        self.assertEqual(owner_cases, 1)

    def test_forced_fallback_build_skips_the_ai_spec(self):
        import sys
        from pathlib import Path
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
        import factory_rehearsal
        import product_council
        agent, name, buyer, kind, inside, tags = factory_rehearsal.NEW_DRAFTS[0]
        payload = factory_rehearsal._payload(name, buyer, kind, inside, tags)
        with guardrails.connect(self.db) as conn:
            aid = conn.execute("INSERT INTO approvals (ts, kind, title, payload, review, status) VALUES "
                               "('2026-12-01T00:00:00','public_draft',?,?,'Checker: 84/100 | CHECKER: PASS','approved')",
                               (f"Draft: [{agent}] {name}", payload)).lastrowid
        with product_pipeline.connect(self.db) as conn:
            conn.execute("INSERT INTO product_deliveries (approval_id, status, force_fallback) VALUES (?, 'retry', 1)", (aid,))
        prompts = []
        with mock.patch.object(product_pipeline, "_allowed", return_value=True), \
                mock.patch.object(product_council, "review_approved", return_value={"verdict": "PASS"}), \
                mock.patch.object(product_council, "get_council_summary", return_value={"verdict": "PASS"}), \
                mock.patch("product_repair.run_daily", return_value=None), \
                mock.patch("notify.send", return_value=True):
            res = product_pipeline.run_pending(db_path=self.db, out_dir=os.path.join(self.tmp.name, "p"),
                                               llm=lambda p, *a, **k: prompts.append(p) or "", day="2026-12-02",
                                               notify_fn=lambda t: None)
        self.assertEqual(res[0]["status"], "prepared", res)
        self.assertFalse(any("Product Builder" in str(p) for p in prompts))
        self.assertEqual(self.delivery(aid)[2], 0)          # cleared once the pack is made


class Parking(Base):
    def test_old_often_failed_items_are_parked_new_ones_are_not(self):
        old = self.approved(days_ago=4, fails=7)
        young = self.approved(days_ago=1, fails=9)
        few = self.approved(days_ago=10, fails=3)
        self.assertEqual(product_pipeline.park_old_stuck(self.db, NOW), [old])
        self.assertEqual(self.delivery(old)[0], "parked")
        self.assertTrue(self.delivery(old)[1].startswith("Parked: "))
        ids = [i["id"] for i in product_pipeline.pending(self.db)]
        self.assertNotIn(old, ids)
        self.assertEqual(set(ids), {young, few})
        self.assertIn(old, [i["id"] for i in product_pipeline.pending(self.db, include_parked=True)])
        self.assertEqual(product_pipeline.park_old_stuck(self.db, NOW), [])    # once

    def test_doctor_and_daily_promise_skip_parked_items(self):
        old = self.approved(days_ago=4, fails=7)
        product_pipeline.park_old_stuck(self.db, NOW)
        with mock.patch.object(doctor, "_backup_checkable", return_value=False):
            items = doctor.detect_all_stuck_items(self.db, NOW.timestamp())
        self.assertFalse([i for i in items if i["item_key"] == f"pipeline_stage:{old}"])
        problems = dict(promise_check.check(self.db, self.tmp.name, NOW))
        self.assertNotIn("build", problems)

    def test_promise_line_names_one_action(self):
        aid = self.approved(days_ago=4, fails=1, reason="Product #2: build: Stage failed (ValueError)")
        text = dict(promise_check.check(self.db, self.tmp.name, NOW))["build"]
        self.assertEqual(text.count("Next:"), 1)
        self.assertIn(f"Next: /view {aid}", text)
        owner = doctor.owner_line("pipeline_stage", aid, "Spec could not be read", 3)
        with product_pipeline.connect(self.db) as conn:
            conn.execute("UPDATE product_deliveries SET status='needs_owner', reason=? WHERE approval_id=?", (owner, aid))
        text = dict(promise_check.check(self.db, self.tmp.name, NOW))["build"]
        self.assertEqual(text.count("Next:"), 1)
        self.assertIn("Reject button", text)
        self.assertLessEqual(len(text.splitlines()), 5)


if __name__ == "__main__":
    unittest.main()
