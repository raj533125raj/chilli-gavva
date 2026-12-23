"""CUE-1: maker + checker stage gate on every pipeline stage; fix + retry max 3; park; /health pass rates."""
from __future__ import annotations

import datetime as dt
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import guardrails
import stage_gate

NOW = dt.datetime(2026, 12, 9, 10, 0, tzinfo=dt.timezone.utc)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="cue1_"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.db = str(self.tmp / "robot.db")


class GateTests(Base):
    def test_fix_and_retry_then_pass(self):
        tries = []
        out, state, why = stage_gate.gate(
            5, "spec", lambda: "bad spec", lambda spec: (spec == "good spec", [] if spec == "good spec" else ["no pages"]),
            fixer=lambda prev, why: tries.append((prev, why)) or "good spec", db_path=self.db, now=NOW)
        self.assertEqual((out, state, why), ("good spec", "pass", []))
        self.assertEqual(tries, [("bad spec", ["no pages"])])
        self.assertEqual(stage_gate.pass_rates(self.db, NOW), {"spec": (1, 2)})

    def test_three_fails_park_with_reason_and_never_run_again(self):
        made = []
        out, state, why = stage_gate.gate(6, "truth", lambda: made.append(1) or "x", lambda _: (False, ["page count wrong"]),
                                          fixer=lambda prev, why: made.append(1) or "x", db_path=self.db, now=NOW)
        self.assertEqual((out, state), (None, "parked"))
        self.assertEqual(len(made), 3)
        self.assertEqual(stage_gate.parked(6, self.db), ("truth", "page count wrong"))
        out, state, _ = stage_gate.gate(6, "truth", lambda: made.append(1), lambda _: (True, []), db_path=self.db)
        self.assertEqual((out, state, len(made)), (None, "parked", 3))
        stage_gate.unpark(6, self.db)               # Sunday retry: exactly one more try
        self.assertEqual(stage_gate.record(6, "truth", False, "again", self.db), "parked")

    def test_fails_count_across_runs_and_pass_resets(self):
        self.assertEqual(stage_gate.record(7, "build", False, "a", self.db), "retry")
        self.assertEqual(stage_gate.record(7, "build", True, "", self.db), "pass")
        self.assertEqual(stage_gate.record(7, "build", False, "b", self.db), "retry")
        self.assertEqual(stage_gate.record(7, "build", False, "c", self.db), "retry")
        self.assertEqual(stage_gate.record(7, "build", False, "d", self.db), "parked")

    def test_maker_crash_is_a_fail_not_a_crash(self):
        out, state, why = stage_gate.gate(8, "kit", lambda: 1 / 0, lambda _: (True, []), db_path=self.db)
        self.assertEqual((out, state, why), (None, "retry", ["ZeroDivisionError"]))

    def test_aliases_and_health_line(self):
        for stage, ok in (("feasibility", True), ("council", False), ("checker", True), ("truth_or_build", True),
                          ("upload", True), ("list", False), ("list", True)):
            stage_gate.record(9, stage, ok, "r", self.db, NOW)
        line = stage_gate.health_line(self.db, NOW)
        self.assertEqual(line, "Stages 7d: idea 100% · draft 50% · truth 100% · kit 100% · list 50%")
        self.assertEqual(stage_gate.health_line(self.db, NOW + dt.timedelta(days=8)), "")


class PipelineTests(Base):
    """The real product_pipeline.run_pending with its heavy builders faked."""

    def setUp(self):
        super().setUp()
        self.out = self.tmp / "products"
        self.out.mkdir()
        with guardrails.connect(self.db) as conn:
            conn.execute("INSERT INTO approvals (id, kind, title, payload, status, review, ts, decided_ts) VALUES "
                         "(41, 'public_draft', 'Draft: Budget Sheets for Freelancers (xlsx)', ?, 'approved', 'Score: 90 PASS', "
                         "'2026-12-08T00:00:00Z', '2026-12-08T00:00:00Z')",
                         ("Title: Budget Sheets for Freelancers\nFormat: xlsx\n[Budget Sheets Agent]",))

    def run_once(self, result, day):
        import product_pipeline
        patches = [
            mock.patch.object(product_pipeline, "_allowed", return_value=True),
            mock.patch.object(product_pipeline, "buildable", return_value=True),
            mock.patch("product_builder.niche_for_draft", return_value="Budget Sheets Agent"),
            mock.patch("draft_titles.fix_titles", side_effect=lambda payload, strict=False: (payload, False, [])),
            mock.patch("product_council.get_council_summary", return_value={"verdict": "PASS"}),
            mock.patch("checker.review_passes", return_value=True),
            mock.patch("workforce.review_text", return_value=(0, [])),
            mock.patch("launch_pack.build_launch_pack", return_value=result),
            mock.patch.object(product_pipeline, "prepare_upload", return_value=None),
            mock.patch.object(product_pipeline, "_inventory", return_value=([], "")),
            mock.patch("product_repair.run_daily", return_value={"results": []}),
            mock.patch("gumroad_handoff.build_missing", return_value=None),
            mock.patch.object(product_pipeline, "notify_ready", return_value=None),
            mock.patch("doctor.record_case", return_value=None),
            mock.patch("doctor.collect_facts", return_value={}),
        ]
        for p in patches:
            p.start()
        try:
            return product_pipeline.run_pending(self.db, str(self.out), llm=lambda *a, **k: "", day=day)
        finally:
            for p in patches:
                p.stop()

    def test_truth_fails_three_times_then_parked_and_queue_goes_on(self):
        bad = {"status": "needs_fix", "folder": "41-budget", "reasons": ["Truth check: sheet count wrong"]}
        statuses = [self.run_once(bad, day)[0]["status"] for day in ("2026-12-08", "2026-12-09", "2026-12-10")]
        self.assertEqual(statuses, ["retry", "retry", "parked"])
        import product_pipeline
        self.assertEqual(product_pipeline.parked_ids(self.db), [41])
        self.assertEqual(stage_gate.parked(41, self.db)[0], "truth")
        self.assertEqual(self.run_once(bad, "2026-12-11"), [])          # parked: skipped, nothing blocks
        rates = stage_gate.pass_rates(self.db, dt.datetime(2026, 12, 11, tzinfo=dt.timezone.utc))
        self.assertEqual(rates["truth"], (0, 3))
        self.assertEqual(rates["build"], (3, 3))
        self.assertEqual(rates["idea"], (3, 3))

    def test_ready_pack_passes_every_stage_to_kit(self):
        res = self.run_once({"status": "ready", "folder": "41-budget"}, "2026-12-08")
        self.assertEqual(res[0]["status"], "prepared")
        rates = stage_gate.pass_rates(self.db, dt.datetime(2026, 12, 9, tzinfo=dt.timezone.utc))
        self.assertEqual(rates, {"idea": (1, 1), "draft": (1, 1), "spec": (1, 1), "build": (1, 1),
                                 "truth": (1, 1), "kit": (1, 1)})

    def test_a_thin_spreadsheet_is_held_before_the_kit(self):
        (self.out / "41-budget").mkdir()
        with mock.patch("depth_gate.check", return_value=(False, ["4 tabs, needs 6"])):
            rows = [self.run_once({"status": "ready", "folder": "41-budget"}, day)[0]
                    for day in ("2026-12-08", "2026-12-09", "2026-12-10")]
        self.assertEqual([row["status"] for row in rows], ["retry", "retry", "parked"])
        self.assertEqual(stage_gate.parked(41, self.db), ("kit", "Depth: 4 tabs, needs 6"))

    def test_health_card_shows_stage_rates(self):
        stage_gate.record(41, "idea", True, "", self.db)
        import tg_health
        with mock.patch("runtime_health.card", return_value="Robot: OK\nNext: /logs"), \
                mock.patch("llm_router.provider_status", return_value=[]), \
                mock.patch("llm_router.provider_reason_lines", return_value=[]), \
                mock.patch("llm_router.provider_state.snapshots", return_value=[]):
            reply = tg_health.handle_health("/health", {"db_path": self.db})
        self.assertEqual(reply["text"].splitlines(), ["Robot: OK", "Stages 7d: idea 100%", "Next: /logs"])


if __name__ == "__main__":
    unittest.main()
