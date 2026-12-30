"""CUL-1: docs/old/BIG-19-LEGACY-TESTS.patch (Codex's review-only proposal) is fully in the four legacy test
files (it was applied with the BIG-20/21 storage work). This guard keeps it that way: every line the
patch adds is in its file, and no line it removes came back. No git needed."""
from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PATCH = ROOT / "docs" / "old" / "BIG-19-LEGACY-TESTS.patch"


def hunks():
    """{file: (added lines, removed lines)} from the unified diff."""
    out, current = {}, None
    for line in PATCH.read_text(encoding="utf-8").splitlines():
        if line.startswith("+++ b/"):
            current = line[6:]
            out[current] = ([], [])
        elif line.startswith(("---", "@@")) or current is None:
            continue
        elif line.startswith("+"):
            out[current][0].append(line[1:])
        elif line.startswith("-"):
            out[current][1].append(line[1:])
    return out


class LegacyPatchApplied(unittest.TestCase):
    def test_four_files(self):
        self.assertEqual(sorted(hunks()), ["tests/test_agent_workflow_db.py", "tests/test_cxfa0_merge.py",
                                           "tests/test_cxfa_migration.py", "tests/test_workflow_scripts_run.py"])

    def test_every_added_line_present_and_removed_line_gone(self):
        for name, (added, removed) in hunks().items():
            lines = (ROOT / name).read_text(encoding="utf-8").splitlines()
            for line in added:
                if line.strip():
                    self.assertIn(line, lines, f"{name}: missing {line!r}")
            for line in removed:
                if line.strip() and line not in added:
                    self.assertNotIn(line, lines, f"{name}: old line back {line!r}")


if __name__ == "__main__":
    unittest.main()
