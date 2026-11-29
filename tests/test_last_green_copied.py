"""Lead fix push125: the workflow copies tools/last_green.py to $RUNNER_TEMP and runs it there (runs #1079-#1087 died with
ModuleNotFoundError: state_paths). It must start from any folder."""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class LastGreenCopiedTests(unittest.TestCase):
    def run_copy(self, cwd):
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / "last_green.py"
            shutil.copy(ROOT / "tools" / "last_green.py", copy)
            return subprocess.run([sys.executable, str(copy), "--help"], cwd=cwd, capture_output=True, text=True)

    def test_copy_runs_from_the_repo_folder(self):
        result = self.run_copy(ROOT)
        self.assertEqual(result.returncode, 0, result.stderr[-1500:])

    def test_copy_runs_even_without_the_repo_on_the_path(self):
        with tempfile.TemporaryDirectory() as elsewhere:
            result = self.run_copy(elsewhere)
        self.assertEqual(result.returncode, 0, result.stderr[-1500:])


if __name__ == "__main__":
    unittest.main()
