"""CC-BIG-11 B-1: the sell test line names each pack's own stage ('day 7 review' / 'day 14 result'), never the
whole-test 'day 7/14' counter, and only on the day the decision happens."""
import datetime as dt
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("CHILLI_TEST", "1")

import gumroad_autolist as auto  # noqa: E402
import selltest_auto  # noqa: E402

DAY = dt.datetime(2026, 12, 14, 14, 0, tzinfo=dt.timezone.utc)


class SellTestLine(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = str(Path(tmp.name) / "robot.db")

    def save(self, aid, checkpoint, now, action="Keep", done=()):
        selltest_auto._save(aid, checkpoint, auto.local_day(now), action, "views teliyavu", list(done), "done", self.db)

    def test_per_pack_stage_on_its_day_only(self):
        yesterday = DAY - dt.timedelta(days=1)
        self.save(13, 7, yesterday)
        self.save(12, 14, DAY, "Change", ["title", "cover review"])
        self.save(15, 7, DAY)
        line = selltest_auto.evening_line(self.db, DAY)
        self.assertEqual(line, "Sell test: #12 day 14 result — kotha title pettanu; cover /pics 12 lo; #15 day 7 review — Keep")
        self.assertNotIn("7/14", line)
        self.assertNotIn("#13", line)     # yesterday's decision is not repeated today

    def test_shown_rows_are_closed_after_delivery_and_never_repeat(self):
        self.save(12, 7, DAY)
        seen = set()
        token = selltest_auto.RENDERED.set(seen)
        try:
            self.assertIn("#12 day 7 review — Keep", selltest_auto.evening_line(self.db, DAY))
        finally:
            selltest_auto.RENDERED.reset(token)
        selltest_auto.mark_reported(seen, self.db)
        for n in range(1, 4):
            self.assertEqual(selltest_auto.evening_line(self.db, DAY + dt.timedelta(days=n)), "")

    def test_undelivered_old_row_does_not_come_back_next_day(self):
        self.save(12, 7, DAY)
        self.assertEqual(selltest_auto.evening_line(self.db, DAY + dt.timedelta(days=1)), "")

    def test_drop_and_more_than_three(self):
        for aid in (1, 2, 3, 4):
            self.save(aid, 14, DAY, "Drop", ["unlisted"])
        line = selltest_auto.evening_line(self.db, DAY)
        self.assertIn("#1 day 14 result — Drop (/relist 1)", line)
        self.assertTrue(line.endswith("+1 (/selltest status)"))

    def test_status_lists_recent_decisions_in_five_lines(self):
        self.save(12, 14, DAY, "Change", ["title"])
        self.save(13, 7, DAY - dt.timedelta(days=2))
        text = selltest_auto.status_text(self.db, DAY)
        self.assertIn("#12 day 14 result — kotha title pettanu", text)
        self.assertIn("#13 day 7 review — Keep", text)
        self.assertLessEqual(len(text.splitlines()), 5)
        self.assertEqual(json.loads(json.dumps(text)), text)


if __name__ == "__main__":
    unittest.main()
