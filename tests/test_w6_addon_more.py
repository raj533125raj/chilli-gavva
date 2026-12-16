"""W6 add-on (lead 16 Dec evening): /more shows one read-only line with the top reason today's Drafts stopped at
the no-AI pre-check. Nothing is written by reading it."""
import datetime as dt
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "tests"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))
os.environ.setdefault("CHILLI_TEST", "1")

import guardrails  # noqa: E402
import message_diet  # noqa: E402
import product_council  # noqa: E402
from tests.test_cnb2_precheck import THIN  # noqa: E402

NOW = dt.datetime.now(dt.timezone.utc)


class PrecheckTopReason(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = os.path.join(tmp.name, "agent_data.db")
        guardrails.connect(self.db).close()

    def rows(self):
        with guardrails.connect(self.db) as conn:
            return conn.execute("SELECT COUNT(*) FROM council_prechecks").fetchone()[0] if conn.execute(
                "SELECT 1 FROM sqlite_master WHERE name='council_prechecks'").fetchone() else 0

    def test_no_stops_means_no_line_and_no_writes(self):
        self.assertIsNone(product_council.precheck_top_reason(self.db, NOW))
        self.assertEqual(self.rows(), 0)

    def test_top_reason_counts_stopped_drafts_and_reading_writes_nothing(self):
        for approval_id in (101, 102, 103):
            product_council.precheck(THIN, "family bills", approval_id, self.db)
        before = self.rows()
        reason, count = product_council.precheck_top_reason(self.db, NOW)
        self.assertEqual(count, 3)
        self.assertTrue(reason)
        self.assertEqual(self.rows(), before)

    def test_more_text_gets_one_pre_check_line(self):
        for approval_id in (201, 202, 203):
            product_council.precheck(THIN, "family bills", approval_id, self.db)
        text = message_diet.details(self.db, NOW)
        lines = [line for line in text.splitlines() if line.startswith("Pre-check lo aagindi:")]
        self.assertEqual(len(lines), 1)
        self.assertIn("3 Draft(s)", lines[0])
        self.assertIn("top reason:", lines[0])


if __name__ == "__main__":
    unittest.main()
