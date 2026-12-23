"""push138: one clock tick must not send the robot back to old code.

A failed test file runs once more, alone. A real break fails again and still stops the run; a test that passes the
second time is named (FLAKY line, summary, report), never hidden."""
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import run_failure
from tools import ci_parity, run_tests_chunked as runner

OK = "..\n----\nRan 2 tests in 0.1s\n\nOK\n"


def bad(module, method="test_clock"):
    return (f"F.\n====\nFAIL: {method} (tests.{module}.Case.{method})\n----\nAssertionError: '10:47:56' != '10:47:57'\n"
            "\nRan 2 tests in 0.1s\n\nFAILED (failures=1)\n")


class Rerun(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="push138-")
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)
        self.calls = []

    def run_files(self, plan, **kwargs):
        """plan: {module: [first result, second result]}; a result is (returncode, output) or an exception."""
        for module in plan:
            (self.dir / (module + ".py")).write_text("")
        turns = {module: list(results) for module, results in plan.items()}

        def fake(cmd, **_options):
            module = cmd[-1].split(".")[-1]
            self.calls.append(module)
            result = turns[module].pop(0)
            if isinstance(result, Exception):
                raise result
            return SimpleNamespace(returncode=result[0], stdout=result[1])

        lines, report = [], self.dir / "report.json"
        rc = runner.run_all_chunked(tests_dir=self.dir, runner=fake, log_func=lines.append, report=report,
                                    **{"retry": True, **kwargs})
        return rc, "\n".join(lines), json.loads(report.read_text())

    def test_a_clock_tick_passes_the_second_time_and_is_named(self):
        rc, text, report = self.run_files({"test_a": [(1, bad("test_a")), (0, OK)], "test_b": [(0, OK)]})
        self.assertEqual(rc, 0)
        self.assertEqual(self.calls, ["test_a", "test_b", "test_a"])
        self.assertIn("\nFLAKY test_clock (tests.test_a.Case.test_clock)\n", text)
        self.assertIn("Flaky tests (1)", text)
        self.assertIn("RESULT: PASSED", text)
        self.assertIn("Total tests run: 4 | Failures: 0 | Errors: 0", text)
        self.assertTrue(report["passed"])
        self.assertEqual(report["flaky"], ["test_clock (tests.test_a.Case.test_clock)"])
        self.assertEqual(report["chunks"][0]["flaky"], report["flaky"])
        self.assertNotIn("flaky", report["chunks"][1])

    def test_a_real_break_fails_twice_and_stops_the_run(self):
        rc, text, report = self.run_files({"test_a": [(1, bad("test_a")), (1, bad("test_a"))], "test_b": [(0, OK)]})
        self.assertEqual(rc, 1)
        self.assertEqual(self.calls, ["test_a", "test_b", "test_a"])
        self.assertIn("RESULT: FAILED", text)
        self.assertNotIn("FLAKY", text)
        self.assertFalse(report["passed"])
        self.assertEqual(text.splitlines()[-1], "FAIL: test_clock (tests.test_a.Case.test_clock)")

    def test_one_flaky_and_one_broken_file_still_stops(self):
        rc, text, report = self.run_files({"test_a": [(1, bad("test_a")), (0, OK)],
                                           "test_b": [(1, bad("test_b")), (1, bad("test_b"))]})
        self.assertEqual(rc, 1)
        self.assertEqual(report["flaky"], ["test_clock (tests.test_a.Case.test_clock)"])
        self.assertIn("Failing tests (1)", text)

    def test_four_broken_files_are_a_real_break_and_never_run_again(self):
        plan = {name: [(1, bad(name)), (0, OK)] for name in ("test_a", "test_b", "test_c", "test_d")}
        rc, _text, report = self.run_files(plan)
        self.assertEqual(rc, 1)
        self.assertEqual(len(self.calls), 4)
        self.assertEqual(report["flaky"], [])

    def test_a_file_stopped_at_its_time_limit_is_not_run_again(self):
        rc, _text, _report = self.run_files({"test_a": [subprocess.TimeoutExpired(["x"], 1), (0, OK)]})
        self.assertEqual((rc, self.calls), (1, ["test_a"]))

    def test_a_slow_file_is_not_run_again(self):
        with mock.patch.object(runner, "MAX_RETRY_SECONDS", -1):
            rc, _text, _report = self.run_files({"test_a": [(1, bad("test_a")), (0, OK)]})
        self.assertEqual((rc, self.calls), (1, ["test_a"]))

    def test_an_empty_second_run_does_not_count_as_a_pass(self):
        rc, _text, _report = self.run_files({"test_a": [(1, bad("test_a")), (0, "Ran 0 tests in 0.0s\n\nOK\n")]})
        self.assertEqual(rc, 1)

    def test_a_fail_line_in_an_ok_file_still_stops_the_run(self):
        odd = "FAIL: test_x (tests.test_a.Case.test_x)\n" + OK
        rc, _text, _report = self.run_files({"test_a": [(0, odd), (0, odd)]})
        self.assertEqual(rc, 1)

    def test_fake_runners_keep_the_old_one_try_behaviour(self):
        rc, _text, _report = self.run_files({"test_a": [(1, bad("test_a")), (0, OK)]}, retry=None)
        self.assertEqual((rc, self.calls), (1, ["test_a"]))


class GreenRunShowsFlakyNames(unittest.TestCase):
    def step(self, *lines, step="tests"):
        with tempfile.TemporaryDirectory(prefix="push138-") as temp:
            shown = io.StringIO()
            with contextlib.redirect_stdout(shown):
                rc = run_failure.run_step(step, [sys.executable, "-c", "print(" + repr("\n".join(lines)) + ")"],
                                          Path(temp) / "failure.txt")
        return rc, shown.getvalue().splitlines()

    def test_only_strict_flaky_lines_are_shown(self):
        good = "FLAKY test_clock (tests.test_a.Case.test_clock)"
        rc, lines = self.step(good, "FLAKY ::set-output name=x::y", "FLAKY test_x (tests.a) extra", "other text")
        self.assertEqual(rc, 0)
        self.assertEqual(lines, [good, "Run tests first: done"])

    def test_a_whole_file_name_is_shown_too(self):
        _rc, lines = self.step("FLAKY tests.test_big16_sell_day.LiveSellingDay")
        self.assertEqual(lines[0], "FLAKY tests.test_big16_sell_day.LiveSellingDay")

    def test_other_steps_stay_silent(self):
        _rc, lines = self.step("FLAKY test_clock (tests.test_a.Case.test_clock)", step="cycle")
        self.assertEqual(lines, ["Run one agent cycle: done"])


class SameEnvironmentAsGitHub(unittest.TestCase):
    def test_the_lead_check_looks_like_a_github_machine(self):
        import public_export
        with tempfile.TemporaryDirectory(prefix="push138-") as temp:
            env = ci_parity.clean_env(temp, Path(temp) / "bin/python3")
        with mock.patch.dict(os.environ, env, clear=True):
            self.assertTrue(public_export.get_public_cloud_heartbeat().get("last_run_end"))


if __name__ == "__main__":
    unittest.main()
