"""P4-G-1: Sunday score card — listed / visitors / sales vs last week + biggest blocker; details /more sunday."""
import datetime as dt
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import gumroad_autolist as auto
import message_diet
import weekly_score

SUNDAY = dt.datetime(2026, 12, 20, 13, 0, tzinfo=dt.timezone.utc)    # Sunday 18:30 IST


class Score(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = str(Path(tmp.name) / "robot.db")

    def add_listed(self, days):
        with auto.connect(self.db) as conn:
            for i, day in enumerate(days):
                conn.execute("INSERT OR IGNORE INTO gumroad_success VALUES(?,?)", (day, 100 + i))

    def test_listed_this_week_vs_last_week(self):
        self.add_listed(["2026-12-20", "2026-12-15", "2026-12-14", "2026-12-10", "2026-12-01"])
        f = weekly_score.facts(self.db, SUNDAY)
        self.assertEqual(f["listed"], (3, 1))

    def test_sales_and_unknown_visitors(self):
        rows = [{"id": 1, "day": "2026-12-19", "sales": 2}, {"id": 2, "day": "2026-12-12", "sales": 1},
                {"id": 3, "day": "2026-11-01", "sales": 5}]
        with mock.patch("gumroad_sales.counts", return_value=rows):
            f = weekly_score.facts(self.db, SUNDAY)
            text = weekly_score.line(self.db, SUNDAY)
        self.assertEqual(f["sales"], (2, 1))
        self.assertEqual(f["visitors"], (None, None))
        # Q4-H-1 (owner): "no data" is said plainly ("data ledu", never "?"); numbers keep "(mundu N)"
        self.assertIn("Data ledu: Live, Visitors", text)
        self.assertIn("Sales 2 (mundu 1)", text)
        self.assertLessEqual(len(text), 160)

    def test_visitors_counted_when_real(self):
        from marketing import analytics
        with auto.connect(self.db) as conn:
            analytics.schema(conn)
            conn.execute("INSERT INTO channel_visits VALUES('2026-12-18','pinterest','pinterest_api',12)")
            conn.execute("INSERT INTO channel_visits VALUES('2026-12-11','pinterest','pinterest_api',8)")
        self.assertEqual(weekly_score.facts(self.db, SUNDAY)["visitors"], (12, 8))

    def test_blocker_order(self):
        self.assertEqual(weekly_score.blocker(self.db, SUNDAY, 0)[0], "Autolist OFF")
        auto.put("enabled", True, self.db)
        auto.put("probe", {"ok": True}, self.db)
        with mock.patch("site_health.setup_missing", return_value=True):
            self.assertEqual(weekly_score.blocker(self.db, SUNDAY, 3)[0], "Website off")
        with mock.patch("site_health.setup_missing", return_value=False):
            self.assertEqual(weekly_score.blocker(self.db, SUNDAY, 0)[0], "Ee vaaram listing ledu")
            self.assertEqual(weekly_score.blocker(self.db, SUNDAY, 2)[0], "Buyer Channel ledu")
            auto.put("public_channel", "@calm_templates", self.db)
            self.assertEqual(weekly_score.blocker(self.db, SUNDAY, 2), ("", ""))

    def test_details_for_more_sunday(self):
        text = message_diet.sunday_details(self.db, SUNDAY)
        self.assertIn("Score card 2026-12-14..2026-12-20", text)
        self.assertIn("Pedda blocker: Autolist OFF — /autolist status", text)

    def test_sunday_card_has_score_and_stays_five_lines(self):
        sent = []
        facts = dict(drafts_waiting=0, built=0, council_rejected=0, rule_proposals=0)
        with mock.patch("daily_report.product_path", return_value=facts), \
                mock.patch("gumroad_sales.counts", return_value=[]), \
                mock.patch("council_learning.pass_rate", return_value=None), \
                mock.patch("product_council.precheck_counts", return_value=(0, 0)):
            message_diet.scheduled(lambda t: sent.append(t) or True, self.db, SUNDAY)
        card = "\n".join(sent)
        self.assertIn("Vaaram: Kotha 0 (mundu 0) · Data ledu: Live, Visitors, Sales", card)   # Q4-H-1: real numbers, no data said plainly
        self.assertIn("Blocker: Autolist OFF", card)
        self.assertIn("Robot health", card)
        self.assertLessEqual(len(sent[0].splitlines()), 5)


if __name__ == "__main__":
    unittest.main()
