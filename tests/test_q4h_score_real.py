"""Q4-H-1: the weekly score card uses REAL numbers: live listings from the last store check (Gumroad API count
+ store page count), new robot listings, counted visitors and real sales; when there is no data it says
"data ledu" plainly (never '?', never a made-up 0)."""
import datetime as dt
import os
import tempfile
import unittest
from pathlib import Path

import gumroad_autolist as auto
import message_diet
import public_store
import weekly_score

SUNDAY = dt.datetime(2026, 12, 20, 14, 0, tzinfo=dt.timezone.utc)


class RealScore(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = str(Path(tmp.name) / "robot.db")

    def sales_table(self, rows):
        with auto.connect(self.db) as conn:
            conn.execute("CREATE TABLE IF NOT EXISTS gumroad_sales (sale_id TEXT PRIMARY KEY, aid INTEGER NOT NULL, "
                         "ts TEXT NOT NULL, day TEXT NOT NULL, ledger_id INTEGER NOT NULL, active INTEGER NOT NULL, "
                         "notified INTEGER NOT NULL DEFAULT 0)")
            for i, (aid, day) in enumerate(rows):
                conn.execute("INSERT INTO gumroad_sales VALUES(?,?,?,?,?,1,1)", (f"s{i}", aid, day + "T10:00:00", day, i))

    def test_no_data_is_said_plainly(self):
        text = weekly_score.line(self.db, SUNDAY)
        self.assertIn("Data ledu: Live, Visitors, Sales", text)
        self.assertIn("Kotha 0 (mundu 0)", text)
        self.assertNotIn("?", text)
        details = "\n".join(weekly_score.details(self.db, SUNDAY))
        self.assertIn("Live products: data ledu", details)
        self.assertIn("Sales data ledu", details)
        self.assertNotIn("?", details)

    def test_live_numbers_from_the_store_check(self):
        auto.put(public_store.STATE_KEY, {"day": "2026-12-16", "api": 25, "public": 9}, self.db)
        self.assertEqual(weekly_score.facts(self.db, SUNDAY)["live"], (25, 9))
        text = weekly_score.line(self.db, SUNDAY)
        self.assertIn("Live 25 (store 9)", text)
        self.assertIn("Gumroad lo live 25, store page lo 9", "\n".join(weekly_score.details(self.db, SUNDAY)))

    def test_zero_sales_is_a_real_zero_once_sales_were_read(self):
        self.sales_table([])
        self.assertEqual(weekly_score.facts(self.db, SUNDAY)["sales"], (0, 0))
        self.assertIn("Sales 0 (mundu 0)", weekly_score.line(self.db, SUNDAY))

    def test_real_sales_and_new_listings_by_week(self):
        self.sales_table([(31, "2026-12-19"), (35, "2026-12-14"), (31, "2026-12-12"), (31, "2026-11-30")])
        with auto.connect(self.db) as conn:
            for i, day in enumerate(("2026-12-18", "2026-12-08")):
                conn.execute("INSERT OR IGNORE INTO gumroad_success VALUES(?,?)", (day, 200 + i))
        f = weekly_score.facts(self.db, SUNDAY)
        self.assertEqual(f["sales"], (2, 1))
        self.assertEqual(f["listed"], (1, 1))
        text = weekly_score.line(self.db, SUNDAY)
        self.assertIn("Kotha 1 (mundu 1)", text)
        self.assertIn("Sales 2 (mundu 1)", text)
        self.assertLessEqual(len(text), 160)

    def test_sunday_card_shows_the_score(self):
        auto.put(public_store.STATE_KEY, {"day": "2026-12-16", "api": 25, "public": 9}, self.db)
        self.sales_table([])
        sent = []
        message_diet.scheduled(lambda t: sent.append(t) or True, self.db, SUNDAY)
        self.assertIn("Vaaram: Live 25 (store 9) · Kotha 0 (mundu 0) · Sales 0 (mundu 0) · Data ledu: Visitors", sent[0])
        self.assertLessEqual(len(sent[0].splitlines()), 5)

    def test_longest_line_fits_the_card(self):
        auto.put(public_store.STATE_KEY, {"day": "2026-12-16", "api": 125, "public": 109}, self.db)
        self.sales_table([(31, "2026-12-19")])
        from unittest import mock
        with mock.patch.object(weekly_score, "visitors", side_effect=[1234, 5678, 1234, 5678]), \
                mock.patch.object(weekly_score, "blocker", return_value=("Store lo konni products kanipinchavu", "/hidden")):
            text = weekly_score.line(self.db, SUNDAY)
        self.assertTrue(text.endswith("Blocker: Store lo konni products kanipinchavu"), text)
        self.assertLessEqual(len(text), message_diet.LINE_MAX)


if __name__ == "__main__":
    unittest.main()
