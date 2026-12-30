"""Y2-B: two of the three real drills of every run (the first and all ten: tests/test_ccf_autofix_drill.py)."""
import unittest

from tests import test_ccf_autofix_drill as drills


@unittest.skipUnless(*drills.drills_can_run())
@unittest.skipIf(drills.RealDrills.ALL, "all ten run in tests/test_ccf_autofix_drill.py")
class TwoRealDrills(drills.RealDrills, unittest.TestCase):
    EVERY_RUN = ("bad_workflow_step", "flaky_test")

    def test_the_drills_ran_and_the_repo_is_untouched(self):
        self.ran_and_untouched()

    test_06_bad_workflow_step = drills.RealDrillTests.test_06_bad_workflow_step
    test_07_flaky_test = drills.RealDrillTests.test_07_flaky_test


if __name__ == "__main__":
    unittest.main()
