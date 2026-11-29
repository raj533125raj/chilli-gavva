"""Lead fix push124: an empty status.json (old code during a last-green fallback, runs #1065-#1075) must not stop Save."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import sanitize_state  # noqa: E402


class SanitizeStatusRestoreTests(unittest.TestCase):
    def test_empty_status_is_restored_from_the_last_commit(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            run = lambda *a: subprocess.run(["git", *a], cwd=repo, check=True, capture_output=True)
            run("init", "-q"); run("config", "user.email", "t@t"); run("config", "user.name", "t")
            status = repo / "web" / "data" / "status.json"
            status.parent.mkdir(parents=True)
            status.write_text(json.dumps({"generated_at": "x", "ok": 1}), encoding="utf-8")
            run("add", "-A"); run("commit", "-qm", "s")
            status.write_text("", encoding="utf-8")
            old = os.getcwd()
            os.chdir(repo)
            try:
                sanitize_state.sanitize_status("web/data/status.json")
            finally:
                os.chdir(old)
            self.assertEqual(json.loads(status.read_text(encoding="utf-8"))["ok"], 1)

    def test_empty_status_without_history_still_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "status.json"
            path.write_text("", encoding="utf-8")
            old = os.getcwd()
            os.chdir(tmp)
            try:
                with self.assertRaises(ValueError):
                    sanitize_state.sanitize_status(str(path))
            finally:
                os.chdir(old)


if __name__ == "__main__":
    unittest.main()
