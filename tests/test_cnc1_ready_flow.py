"""CNC-1: every NEEDS FIX pack is re-checked the same day; READY packs flow on to autolist the same run.

Before: product_repair handled 3 packs a day and a repaired pack only got its upload kit a run later
(complete_missing_kits) while its delivery row still said 'retry'. Evening card: one ready-queue line.
"""
import os
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import factory_rehearsal  # noqa: E402
import guardrails  # noqa: E402
import product_builder  # noqa: E402
import product_pipeline  # noqa: E402
import product_repair  # noqa: E402
import ready_queue  # noqa: E402


class ReadyFlow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("CHILLI_TEST", "1")
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db = os.path.join(cls.tmp.name, "agent_data.db")
        cls.out = os.path.join(cls.tmp.name, "products")
        guardrails.connect(cls.db).close()
        with guardrails.connect(cls.db) as conn:
            for agent, name, buyer, kind, inside, tags in factory_rehearsal.NEW_DRAFTS[:2]:
                conn.execute("INSERT INTO approvals (ts, kind, title, payload, review, status) VALUES "
                             "('2026-11-28T00:00:00','public_draft',?,?,'Checker: 84/100 | CHECKER: PASS','approved')",
                             (f"Draft: [{agent}] {name}", factory_rehearsal._payload(name, buyer, kind, inside, tags)))
        cls.built = factory_rehearsal.run_build_step(cls.db, cls.out)["built"]

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def folder(self, aid):
        with sqlite3.connect(self.db) as conn:
            return conn.execute("SELECT folder FROM product_deliveries WHERE approval_id=?", (aid,)).fetchone()[0]

    def test_needs_fix_pack_rechecked_and_prepared_same_day(self):
        self.assertEqual(len(self.built), 2)
        aid = self.built[0]
        folder = self.folder(aid)
        # The pack was marked NEEDS FIX earlier (old truth check); its upload kit is gone.
        with sqlite3.connect(self.db) as conn:
            conn.execute("UPDATE product_builds SET status='needs_fix', note='needs fix: old check' WHERE approval_id=?", (aid,))
            conn.execute("UPDATE product_deliveries SET status='retry' WHERE approval_id=?", (aid,))
        upload = Path(self.out) / "upload" / folder
        for path in sorted(upload.rglob("*"), reverse=True):
            path.unlink() if path.is_file() else path.rmdir()
        upload.rmdir()
        # Repair slots already used today (max_repairs=0): the pack is still re-checked.
        summary = product_repair.run_daily(db_path=self.db, out_dir=self.out, max_repairs=0)
        self.assertGreaterEqual(summary["rechecked"], 1)
        ready = [r for r in summary["results"] if r["verdict"] == "ready"]
        self.assertEqual([r["approval_id"] for r in ready], [aid])
        self.assertTrue(product_pipeline.deliver_repaired(aid, folder, self.db, self.out))
        with sqlite3.connect(self.db) as conn:
            self.assertEqual(conn.execute("SELECT status FROM product_deliveries WHERE approval_id=?",
                                          (aid,)).fetchone()[0], "prepared")
        self.assertTrue((upload / "product.zip").is_file() and (upload / "listing.txt").is_file())
        self.assertFalse(product_pipeline.deliver_repaired(aid, folder, self.db, self.out))   # once
        self.assertNotIn(aid, [i["id"] for i in product_pipeline.pending(self.db, self.out)])

    def test_run_pending_hands_repaired_packs_to_delivery(self):
        delivered = []
        with mock.patch.object(product_pipeline, "_allowed", return_value=True), \
                mock.patch.object(product_pipeline, "pending", return_value=[]), \
                mock.patch("product_repair.run_daily", return_value={"results": [
                    {"approval_id": 41, "folder": "41-x", "verdict": "ready"},
                    {"approval_id": 42, "folder": "42-y", "verdict": "needs fix"}]}), \
                mock.patch.object(product_pipeline, "deliver_repaired",
                                  side_effect=lambda aid, folder, *a: delivered.append((aid, folder))):
            product_pipeline.run_pending(db_path=self.db, out_dir=self.out, llm=lambda *a, **k: "",
                                         day="2026-12-02", notify_fn=lambda t: None)
        self.assertEqual(delivered, [(41, "41-x")])

    def test_ready_queue_line(self):
        import tg_listed
        listed = self.built[1]
        with mock.patch.object(tg_listed, "listed_ids", return_value=[listed, 99]), \
                mock.patch("gumroad_autolist.listed_today", return_value=1):
            counts = ready_queue.counts(self.db, self.out)
            line = ready_queue.line(self.db, self.out)
        self.assertEqual(counts["total"], 2)
        self.assertEqual(counts["today"], 1)
        self.assertGreaterEqual(counts["ready"], 1)
        self.assertEqual(line, f"Ready to list: {counts['ready']} · listed today 1 · total 2")

    def test_evening_card_shows_the_line_once(self):
        import message_diet
        with mock.patch("ready_queue.line", return_value="Ready to list: 3 · listed today 2 · total 4"):
            text = message_diet.card("evening", self.db)
            morning = message_diet.card("morning", self.db)
        self.assertEqual(text.count("Ready to list: 3 · listed today 2 · total 4"), 1)
        self.assertIn("Ready to list: 3 · listed today 2 · total 4; Sales", text)
        self.assertLessEqual(len(text.splitlines()), 5)
        self.assertTrue(text.splitlines()[-1].startswith("Next:"))
        self.assertNotIn("Ready to list", morning)

    def test_empty_shop_has_no_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = os.path.join(tmp, "a.db")
            guardrails.connect(db).close()
            self.assertEqual(ready_queue.line(db, os.path.join(tmp, "products")), "")


if __name__ == "__main__":
    unittest.main()
