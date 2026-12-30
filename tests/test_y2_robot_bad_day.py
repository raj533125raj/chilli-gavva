"""CCE-4: the bad day of the simulated robot (was in tests/test_cce_robot_day.py)."""
import unittest

from tests import test_cce_robot_day as day


@unittest.skipUnless(day.CAN_RUN, day.WHY)
class ShortBadDayTests(unittest.TestCase):
    """Run 2 starts with half-written state files and a clock that went 3 hours back; run 3 must be clean."""

    @classmethod
    def setUpClass(cls):
        played = day.play(events=True)
        cls.sim, cls.report, cls.unchanged = played["sim"], played["report"], played["before"] == played["after"]
        cls.scenario = cls.report["scenarios"][0]
        cls.texts = cls.scenario["queued_messages"]

    def test_no_crash_and_the_next_run_is_clean(self):
        self.assertEqual(self.report["errors"], [], day._errors_text(self.sim, self.report))
        self.assertEqual(self.report["failed_runs"], 0)
        self.assertEqual(self.scenario["failed_steps"], [])
        self.assertTrue(self.scenario["next_run_clean"])

    def test_one_tenglish_line_for_the_damaged_state(self):
        lines = [t for t in self.texts if "sagam matrame raasi undi" in t]
        self.assertEqual(len(lines), 1, self.texts)
        self.assertIn("status.json", lines[0])

    def test_one_tenglish_line_for_the_clock(self):
        lines = [t for t in self.texts if "clock venakki velindi" in t]
        self.assertEqual(len(lines), 1, self.texts)

    def test_the_robot_kept_working(self):
        self.assertGreaterEqual(self.report["drafts"].get("approved", 0), 2)
        self.assertTrue(any(b["status"] == "built" for b in self.report["builds"]), self.report["builds"])

    def test_repo_folder_untouched(self):
        self.assertTrue(self.unchanged)


if __name__ == "__main__":
    unittest.main()
