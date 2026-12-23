"""T1-K-1 and T1-L-1: five January drafts pass every gate as deep workbooks, and the same product always gives the same ZIP."""
import datetime as dt
import hashlib
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import depth_gate
import draft_uniqueness
import draft_writer
import product_builder as pb
import product_council
import proven_specs_t1
from tools import depth_report

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p2_live25  # noqa: E402  (test data next to this file)

NOW = dt.datetime(2027, 1, 5, 9, 0, tzinfo=dt.timezone.utc)
JOBS = [spec["job"] for spec in proven_specs_t1.specs(draft_writer._sheet)]


def texts(jobs=None):
    out = []
    for spec in draft_writer.PROVEN:
        for angle in spec["angles"]:
            text = draft_writer.compose(spec, angle)
            out.append((spec["job"], text[0] if isinstance(text, tuple) else text))
    return [row for row in out if jobs is None or row[0] in jobs]


class January(unittest.TestCase):
    def test_five_new_jobs_are_ready_for_the_writer(self):
        have = [spec["job"] for spec in draft_writer.PROVEN]
        self.assertEqual(len(JOBS), 5)
        for job in JOBS:
            self.assertEqual(have.count(job), 1, job)

    def test_checker_and_council_pass_every_buyer_angle(self):
        with tempfile.TemporaryDirectory() as temp, mock.patch.dict(os.environ, {"DB_KEY": "fixture-key"}), \
                mock.patch("guardrails.is_killed", return_value=False), \
                mock.patch("product_council._budget_mode", return_value="normal"), \
                mock.patch("guardrails.can_call_llm", return_value=True):
            db = os.path.join(temp, "robot.db")
            for job, text in texts(JOBS):
                with self.subTest(job):
                    topic = f"[Budget Sheets Agent] {job}"
                    self.assertEqual(product_council.precheck(text, topic, None, db), [])
                    council = product_council.run_council(None, text, topic, ctx={"llm": lambda *a, **k: None}, db_path=db)
                    self.assertEqual(council["verdict"], "PASS", council)

    def test_different_from_every_other_draft_and_live_pack(self):
        mine = {job: text for job, text in reversed(texts(JOBS))}
        others = [(job, text) for job, text in texts() if job not in JOBS]
        others += [(row[2], f"PRODUCT NAME: {row[2]}\nBUYER: {row[3]}\n") for row in p2_live25.ALL]
        for job, text in mine.items():
            for other, words in others + [row for row in mine.items() if row[0] != job]:
                (title, idea), (old_title, old_idea) = map(draft_uniqueness.identity, (text, words))
                self.assertLess(draft_uniqueness.overlap(title, old_title), 0.8, (job, other))
                self.assertLess(draft_uniqueness.overlap(idea, old_idea), 0.8, (job, other))

    def test_depth_gate_size_and_the_same_zip_twice(self):
        for job, text in {job: text for job, text in reversed(texts(JOBS))}.items():
            with self.subTest(job), tempfile.TemporaryDirectory() as one, tempfile.TemporaryDirectory() as two:
                spec, why = pb.fallback_spec("Budget Sheets Agent", text)
                self.assertTrue(spec, why)
                first, second = (depth_report.build_zip(dict(spec), 1, folder) for folder in (one, two))
                self.assertEqual(depth_gate.check(first.parent), (True, []))
                self.assertLess(first.stat().st_size, 1_500_000)
                self.assertEqual(*(hashlib.sha256(z.read_bytes()).hexdigest() for z in (first, second)))


if __name__ == "__main__":
    unittest.main()
