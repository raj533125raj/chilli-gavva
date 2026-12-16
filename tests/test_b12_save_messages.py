"""B12-U3: one save incident (failure -> fallback -> recovery) gives the owner at most 2 clear lines."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import cycle_safety  # noqa: E402
from tools import last_green as green  # noqa: E402

OLD_CONFUSING = "Paatha code save avvatledu"


class SaveIncident(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name) / "repo"
        self.repo.mkdir()
        self.work = Path(temp.name) / "snapshot"
        self.safety = Path(temp.name) / "safety.json"
        patcher = patch.object(cycle_safety, "path_for", return_value=self.safety)
        patcher.start()
        self.addCleanup(patcher.stop)
        for args in (("init", "-q"), ("config", "user.name", "Test"), ("config", "user.email", "name@example.com")):
            self.git(*args)
        self.commit("green")
        self.baseline = self.git("rev-parse", "HEAD").strip()
        self.commit("new")
        for name in green.STATE:
            if name.endswith(("-wal", "-shm")):
                continue
            path = self.repo / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("today")
        green.prepare(self.repo, self.work)
        self.sent = []

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.repo, text=True)

    def commit(self, text):
        (self.repo / "app.py").write_text(text)
        self.git("add", "app.py")
        self.git("commit", "-qm", text)

    def record(self, outcome, mode="fallback"):
        cycle_safety.record_save(outcome, mode, path=self.safety, send=self.sent.append)

    def test_failure_fallback_recovery_is_two_lines(self):
        with patch.object(cycle_safety, "send_notice", side_effect=self.sent.append):
            for _ in range(4):                       # saves keep failing during the incident
                self.record("failure")
            # the next run: tests fail, the fallback is used up -> robot runs the current code, silently
            self.assertEqual(green.select(self.repo, self.work, "failure", self.baseline), "current")
            self.assertEqual(green.select(self.repo, self.work, "failure", self.baseline), "current")
            self.record("success", "current")
            self.record("success", "current")
        self.assertEqual(self.sent, ["Save aagindi — paatha code tho nadipistunna, emi poledu", "Save malli OK ✅"])
        self.assertFalse(any(OLD_CONFUSING in text for text in self.sent))
        self.assertEqual(cycle_safety.read(self.safety).get("current_override_reason"), "save failures")

    def test_no_good_old_code_outside_an_incident_says_it_once_plainly(self):
        real = green.git

        def stale(repo, *args):
            if args[:3] == ("show", "-s", "--format=%ct"):
                return b"100000" if args[-1] == "HEAD" else b"1"
            return real(repo, *args)
        with patch.object(green, "git", side_effect=stale), \
                patch.object(cycle_safety, "send_notice", side_effect=self.sent.append):
            for _ in range(3):
                self.assertEqual(green.select(self.repo, self.work, "failure", self.baseline), "current")
        self.assertEqual(len(self.sent), 1)
        self.assertNotIn(OLD_CONFUSING, self.sent[0])
        self.assertIn("kotha code tho nadipistunna", self.sent[0])

    def test_owner_lines_stay_short(self):
        for text in (cycle_safety.SAVE_PAUSED, cycle_safety.SAVE_RECOVERED):
            self.assertLessEqual(len((text + "\nNext: /health chudandi.").splitlines()), 5)
        self.assertNotIn(OLD_CONFUSING, (ROOT / "tools" / "last_green.py").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
