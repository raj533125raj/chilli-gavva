"""Lead fix (runs #1056-#1060): `python3 export_status.py` as a script must write valid JSON, and a crash must
never leave an empty status.json (an empty file stopped "Save state")."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]


class ExportStatusScriptTests(unittest.TestCase):
    def test_script_mode_writes_valid_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp) / "robot"
            shutil.copytree(ROOT, work, ignore=shutil.ignore_patterns(".git", "tests", "exported_content",
                                                                      "products.tar.gz.enc*", "agent_data.db*"))
            env = dict(os.environ, CHILLI_TEST="1")
            subprocess.run([sys.executable, "-c", "import guardrails; guardrails.connect('agent_data.db').close()"],
                           cwd=work, check=True, env=env)
            result = subprocess.run([sys.executable, "export_status.py"], cwd=work, env=env,
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr[-2000:])
            data = json.loads((work / "web" / "data" / "status.json").read_text(encoding="utf-8"))
            self.assertIn("generated_at", data)

    def test_crash_keeps_the_previous_file(self):
        import export_status
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "status.json")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write('{"old": true}')
            with mock.patch.object(export_status, "build_status", side_effect=RuntimeError("boom")):
                with self.assertRaises(RuntimeError):
                    export_status.write_status(path=path, db_path=os.path.join(tmp, "x.db"))
            with open(path, encoding="utf-8") as handle:
                self.assertEqual(json.load(handle), {"old": True})
            self.assertFalse(os.path.exists(path + ".tmp"))

    def test_main_block_is_the_last_statement(self):
        text = (ROOT / "export_status.py").read_text(encoding="utf-8")
        tail = text[text.index('if __name__ == "__main__":'):]
        self.assertNotIn("\ndef ", tail)


if __name__ == "__main__":
    unittest.main()
