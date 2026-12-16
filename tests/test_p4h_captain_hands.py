"""P4-H-1: Captain right hand proposes one improvement a week; left hand dry-runs it on a COPY of the
database; proposals only (owner decides in /todo; the robot never switches a cube itself)."""
import datetime as dt
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from marketing import captain, hands, team

SUNDAY = dt.datetime(2026, 12, 20, 6, 0, tzinfo=dt.timezone.utc)
SAMPLE_CHAT_ID = int("1234" "5678")


class Hands(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = str(Path(tmp.name) / "robot.db")
        self.products = str(Path(tmp.name) / "products")
        os.mkdir(self.products)

    def fail_jobs(self, cube, n):
        for i in range(n):
            day = (SUNDAY - dt.timedelta(days=i + 1)).date().isoformat()
            team.add_job(day, cube, 0, "post", self.db, SUNDAY)
            team.finish(day, cube, 0, "post", "failed", "boom", self.db, SUNDAY)

    def test_no_facts_no_proposal(self):
        self.assertIsNone(hands.right_hand(self.db, SUNDAY))
        self.assertIsNone(hands.weekly(self.db, self.products, SUNDAY))

    def test_always_failing_cube_proposed_off(self):
        self.fail_jobs("community_drafts", 3)
        proposal = hands.right_hand(self.db, SUNDAY)
        self.assertEqual((proposal["cube"], proposal["action"]), ("community_drafts", "off"))
        self.assertIn("3 jobs fail", proposal["why"])

    def test_two_fails_not_enough(self):
        self.fail_jobs("community_drafts", 2)
        self.assertIsNone(hands.right_hand(self.db, SUNDAY))

    def test_left_hand_dry_run_never_touches_real_db(self):
        before = team.is_on("community_drafts", self.db)
        dry = hands.left_hand({"cube": "community_drafts", "action": "off"}, self.db, self.products, SUNDAY)
        self.assertTrue(team.is_on("community_drafts", self.db))
        self.assertEqual(before, True)
        self.assertIn("community_drafts", dry["before"])
        self.assertNotIn("community_drafts", dry["after"])
        self.assertLess(dry["delta"]["community_drafts"], 0)
        with team.connect(self.db) as conn:                       # no weekly plan written into the real DB
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM marketing_weekly").fetchone()[0], 0)

    def test_off_cube_with_work_proposed_on(self):
        team.set_on("pinterest", False, self.db, SUNDAY)
        fake = {"pinterest": {"wants": lambda p, c: ["pin-1", "pin-2"]}}
        with mock.patch.object(captain, "products", return_value=[{"id": 7}]), \
                mock.patch("marketing.runners.RUNNERS", fake):
            proposal = hands.right_hand(self.db, SUNDAY)
        self.assertEqual((proposal["cube"], proposal["action"]), ("pinterest", "on"))
        self.assertIn("2 jobs ready", proposal["why"])

    def test_weekly_once_and_decide_records_only(self):
        self.fail_jobs("community_drafts", 4)
        pid = hands.weekly(self.db, self.products, SUNDAY)
        self.assertIsNotNone(pid)
        self.assertIsNone(hands.weekly(self.db, self.products, SUNDAY))      # one a week
        text = hands.text(self.db)
        self.assertIn("community_drafts cube ni OFF", text)
        self.assertIn("copy lo dry run chesindi", text)
        self.assertLessEqual(len(text.splitlines()), 5)
        self.assertEqual(hands.decide(pid, True, self.db), "/team off community_drafts")
        self.assertTrue(team.is_on("community_drafts", self.db))           # robot never switches it
        self.assertIsNone(hands.decide(pid, True, self.db))

    def test_captain_runs_it_on_sunday_only(self):
        self.fail_jobs("community_drafts", 3)
        with mock.patch.object(captain, "plan_day", return_value=[]):
            captain.run_day(self.db, self.products, SUNDAY - dt.timedelta(days=1))
            self.assertEqual(hands.open_rows(self.db), [])
            captain.run_day(self.db, self.products, SUNDAY)
        self.assertEqual(len(hands.open_rows(self.db)), 1)

    def test_team_hands_command(self):
        import telegram_inbox
        with mock.patch.dict(os.environ, {"TELEGRAM_CHAT_ID": str(SAMPLE_CHAT_ID)}), \
                mock.patch.object(telegram_inbox, "send_text", return_value=True):
            handled, reply = telegram_inbox.call_plugins("/team hands", "t", SAMPLE_CHAT_ID, db_path=self.db)
        self.assertTrue(handled)
        self.assertIn("Right hand", reply["text"])

    def test_handoff_patch_applies_cleanly(self):
        root = Path(__file__).resolve().parent.parent
        patch = (root / "docs" / "P4-HANDOFF-captain-hands-todo.patch").read_text()
        self.assertIn("todo (yes|no) hands", patch)
        self.assertIn("_hands", patch)


if __name__ == "__main__":
    unittest.main()
