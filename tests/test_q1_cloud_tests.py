"""Q1-A-1: the poppler test list finds skipped and silent gates (read-only scan; temp folder only)."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import q1_cloud_tests


class CloudTests(unittest.TestCase):
    def test_skip_and_silent_kinds(self):
        with tempfile.TemporaryDirectory() as tmp:
            decorator = "@" + "unittest.skipUnless(mockups.available(), 'needs poppler')"
            Path(tmp, "test_x_a.py").write_text("\n".join(["import mockups", "", decorator, "def test(): pass", ""]))
            Path(tmp, "test_x_b.py").write_text(
                "kinds = {'sheets'} | ({'planner'} if mockups.available() else set())\n")
            Path(tmp, "test_y_c.py").write_text("x = 1\n")
            rows = q1_cloud_tests.scan(tmp, prefix="test_x_")
        self.assertEqual([(r["file"], r["kind"]) for r in rows], [("test_x_a.py", "skip"), ("test_x_b.py", "silent")])
        text = q1_cloud_tests.report(rows, here=False)
        self.assertIn("poppler on this machine: no", text)
        self.assertIn("1 silent", text)

    def test_real_p1_list_names_the_buffer_test_as_silent(self):
        rows = q1_cloud_tests.scan(prefix="test_p1_")
        self.assertIn(("test_p1_pack_stops.py", "silent"), {(r["file"], r["kind"]) for r in rows})
        self.assertTrue(all(r["kind"] in ("skip", "silent") for r in rows))

    def test_every_p1_skip_reason_names_poppler_and_the_doc(self):
        for name in ("test_p1_january_products.py", "test_p1_january_types.py", "test_p1_planner_quality.py",
                     "test_p1_pack_stops.py"):
            text = (ROOT / "tests" / name).read_text(encoding="utf-8")
            self.assertIn("docs/Q1-CLOUD-TESTS.md", text, name)

    def test_doc_lists_every_p1_gate_file(self):
        doc = (ROOT / "docs" / "Q1-CLOUD-TESTS.md").read_text(encoding="utf-8")
        for row in q1_cloud_tests.scan(prefix="test_p1_"):
            self.assertIn(row["file"], doc)


if __name__ == "__main__":
    unittest.main()
