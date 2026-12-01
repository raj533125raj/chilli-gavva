import datetime as dt
import unittest
import tempfile
from pathlib import Path

import aftersale_drafts
import guardrails


class AfterSaleDraftTests(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.addCleanup(self.td.cleanup)
        self.db = Path(self.td.name) / "agent_data.db"
        now = dt.datetime(2026, 12, 1, tzinfo=dt.timezone.utc)
        guardrails.add_approval("public_draft", "Test pack", "body", {"approval_id": 11}, self.db)

    def test_sale_creates_thank_you_draft(self):
        res = aftersale_drafts.on_sale("s1", 11, "2026-12-01T00:00:00Z", self.db)
        self.assertTrue(res["created"])
        drafts = aftersale_drafts.list_drafts(self.db)
        self.assertTrue(any("thank you" in d["title"].lower() for d in drafts))

    def test_review_request_after_7_days(self):
        aftersale_drafts.on_sale("s2", 11, "2026-11-20T00:00:00Z", self.db)
        created = aftersale_drafts.due_review_drafts(self.db, now=dt.datetime(2026, 11, 28, tzinfo=dt.timezone.utc))
        self.assertEqual(len(created), 1)
        drafts = aftersale_drafts.list_drafts(self.db)
        self.assertTrue(any("review request" in d["title"].lower() for d in drafts))

    def test_low_rating_creates_fix_task(self):
        created = aftersale_drafts.review_tasks([
            {"id": "r1", "rating": 2, "product_id": "p1", "sale_id": "s1", "message": "missing page", "approval_id": 11},
            {"id": "r2", "rating": 5, "product_id": "p1", "sale_id": "s2", "message": "great"},
        ], self.db)
        self.assertEqual(len(created), 1)
        drafts = aftersale_drafts.list_drafts(self.db)
        self.assertTrue(any("low rating" in d["title"].lower() for d in drafts))

    def test_weekly_summary(self):
        conn = guardrails.connect(self.db)
        conn.execute("CREATE TABLE IF NOT EXISTS gumroad_sales (sale_id TEXT PRIMARY KEY, aid INTEGER, ts TEXT, day TEXT, ledger_id INTEGER, active INTEGER, notified INTEGER)")
        conn.execute("INSERT INTO gumroad_sales VALUES('x',11,'2026-11-30T00:00:00+00:00','2026-11-30',1,1,1)")
        conn.commit(); conn.close()
        aftersale_drafts.review_tasks([{"id":"r3","rating":1,"product_id":"p1","sale_id":"x","approval_id":11}], self.db)
        text = aftersale_drafts.weekly_summary(self.db, now=dt.datetime(2026, 12, 1, tzinfo=dt.timezone.utc))
        self.assertIn("Buyers:", text)
        self.assertIn("questions:", text)


if __name__ == "__main__":
    unittest.main()
