"""KPB: weekly security watch - licences, workflow permissions, secrets, platform rules."""
import os
import tempfile
import unittest
from pathlib import Path

import security_watch


class TestKL3SecurityWatch(unittest.TestCase):
    def _make_root(self, td):
        root = Path(td)
        (root / "fonts").mkdir()
        (root / "fonts" / "Inter-Regular.ttf").write_bytes(b"font")
        (root / "fonts" / "Inter-LICENSE.txt").write_text("OFL", encoding="utf-8")
        (root / ".github" / "workflows").mkdir(parents=True)
        (root / ".github" / "workflows" / "ok.yml").write_text(
            "name: ok\npermissions:\n  contents: read\njobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo hi\n",
            encoding="utf-8",
        )
        (root / "gumroad_autolist.py").write_text("if count >= 2: break\n", encoding="utf-8")
        (root / "pinterest_api.py").write_text("if count >= 5: break\n# no DMs\n", encoding="utf-8")
        return root

    def test_clean_report(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._make_root(td)
            report = security_watch.build_report(root)
            self.assertTrue(report["ok"])
            self.assertEqual(report["issues"], [])
            self.assertEqual(security_watch.owner_line(report), "")

    def test_flags_missing_font_license(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._make_root(td)
            (root / "fonts" / "Other.ttf").write_bytes(b"x")
            report = security_watch.build_report(root)
            self.assertFalse(report["ok"])
            self.assertTrue(any("font licence missing" in i for i in report["issues"]))

    def test_flags_workflow_write_all(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._make_root(td)
            (root / ".github" / "workflows" / "bad.yml").write_text(
                "name: bad\npermissions: write-all\njobs: {}\n", encoding="utf-8"
            )
            report = security_watch.build_report(root)
            self.assertTrue(any("write-all" in i for i in report["issues"]))

    def test_platform_rules_from_code(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._make_root(td)
            (root / "gumroad_autolist.py").write_text("count >= 3\n", encoding="utf-8")
            report = security_watch.build_report(root)
            self.assertTrue(any("gumroad max 2/day" in i for i in report["issues"]))

    def test_weekly_runs_once_and_logs(self):
        import datetime
        with tempfile.TemporaryDirectory() as td:
            root = self._make_root(td)
            db = os.path.join(td, "test.db")
            sunday = datetime.datetime(2026, 12, 6, 9, 0, tzinfo=datetime.timezone.utc)  # Sunday
            r1 = security_watch.run_weekly(db_path=db, now=sunday, root=root)
            self.assertTrue(r1["ran"])
            r2 = security_watch.run_weekly(db_path=db, now=sunday, root=root)
            self.assertFalse(r2["ran"])
            self.assertEqual(r1["week"], r2["week"])

    def test_owner_line_only_when_issue(self):
        report = {"ok": False, "issues": ["font licence missing: x.ttf"]}
        line = security_watch.owner_line(report)
        self.assertIn("Security watch", line)
        self.assertIn("1 issue", line)


if __name__ == "__main__":
    unittest.main()
