"""W6-J: a step that fails twice the same way within 24h gets ONE /todo proposal with 1-2 fix notes.
Nothing is applied: no code, config, retry or secret. Fixtures only; no network."""
import datetime as dt
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "tests"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))
os.environ.setdefault("CHILLI_TEST", "1")

import doctor_proposals as dp  # noqa: E402
import guardrails  # noqa: E402
import owner_todo  # noqa: E402
from test_b11_f_todo import call  # noqa: E402

NOW = dt.datetime(2026, 12, 16, 9, 0, tzinfo=dt.timezone.utc)
FACTS = {"agent": "publisher", "step": "agent cycle", "error_class": "RuntimeError",
         "error_message": "GEMINI_API_KEY_2: EMPTY second Gemini key is missing in the workflow run"}


def facts(**changes):
    return dict(FACTS, **changes)


class NoteLookup(unittest.TestCase):
    def test_real_runbook_gives_the_matching_section_when_recipe_book_has_nothing(self):
        with mock.patch("doctor_recipes.pick", return_value=[]):
            titles = dp.notes(FACTS)
        self.assertIn("Second Gemini key is empty", titles)
        self.assertLessEqual(len(titles), dp.MAX_NOTES)

    def test_recipe_book_picks_come_first_and_the_total_is_capped_at_two(self):
        picks = [{"title": "Recipe A"}, {"title": "Recipe B"}, {"title": "Recipe C"}]
        with mock.patch("doctor_recipes.pick", return_value=picks):
            self.assertEqual(dp.notes(FACTS), ["Recipe A", "Recipe B"])

    def test_unrelated_error_gets_no_runbook_note_rather_than_a_guess(self):
        with mock.patch("doctor_recipes.pick", return_value=[]):
            self.assertEqual(dp.notes({"error_class": "x", "error_message": "zebra kettle umbrella"}), [])

    def test_missing_runbook_is_empty_not_a_crash(self):
        self.assertEqual(dp.runbook_sections(Path("/nonexistent/runbook.md")), [])

    def test_title_match_ranks_above_body_match(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "r.md"
            path.write_text("## Telegram silence\nbody about silence\n## Telegram silence checks\n"
                            "telegram silence telegram silence\n## Gemini key\nunrelated words\n", encoding="utf-8")
            titles = dp.runbook_titles("telegram silence", path)
            self.assertEqual(titles[0], "Telegram silence checks")
            self.assertEqual(len(titles), 2)


class FailureCounting(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = str(Path(tmp.name) / "robot.db")
        guardrails.connect(self.db).close()

    def test_first_failure_is_only_counted(self):
        out = dp.note_failure(FACTS, self.db, NOW)
        self.assertEqual(out, {"count": 1, "proposal_id": None})
        self.assertEqual(dp.open_rows(self.db), [])

    def test_second_same_failure_opens_one_proposal_and_repeats_do_not_duplicate(self):
        dp.note_failure(FACTS, self.db, NOW)
        second = dp.note_failure(FACTS, self.db, NOW + dt.timedelta(hours=1))
        third = dp.note_failure(FACTS, self.db, NOW + dt.timedelta(hours=2))
        self.assertIsNotNone(second["proposal_id"])
        self.assertEqual(second["proposal_id"], third["proposal_id"])
        rows = dp.open_rows(self.db)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["step"], "agent cycle")

    def test_failures_more_than_a_day_apart_do_not_add_up(self):
        dp.note_failure(FACTS, self.db, NOW)
        out = dp.note_failure(FACTS, self.db, NOW + dt.timedelta(hours=25))
        self.assertEqual(out, {"count": 1, "proposal_id": None})
        self.assertEqual(dp.open_rows(self.db), [])

    def test_numbers_do_not_split_the_same_failure(self):
        self.assertEqual(dp.signature("run", "timeout after 30s"), dp.signature("run", "timeout after 31s"))
        dp.note_failure(facts(error_message="timeout after 30s"), self.db, NOW)
        out = dp.note_failure(facts(error_message="timeout after 31s"), self.db, NOW)
        self.assertEqual(out["count"], 2)

    def test_a_different_error_starts_its_own_count(self):
        dp.note_failure(facts(error_message="timeout"), self.db, NOW)
        out = dp.note_failure(facts(error_message="permission denied"), self.db, NOW)
        self.assertEqual(out, {"count": 1, "proposal_id": None})

    def test_missing_step_is_recorded_as_unknown_step(self):
        out = dp.note_failure({"error_message": "boom"}, self.db, NOW)
        self.assertEqual(out["count"], 1)


class TodoRowAndClose(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = str(Path(tmp.name) / "robot.db")
        guardrails.connect(self.db).close()
        dp.note_failure(FACTS, self.db, NOW)
        self.pid = dp.note_failure(FACTS, self.db, NOW)["proposal_id"]

    def test_one_todo_row_with_the_notes_and_a_done_command(self):
        rows = owner_todo._doctor(self.db)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["kind"], "doctor")
        self.assertIn("Second Gemini key is empty", rows[0]["why"])
        self.assertEqual(rows[0]["yes"], f"Todo done notes {self.pid}")

    def test_todo_done_doctor_closes_only_that_proposal_and_says_no_code_changed(self):
        reply = call(f"todo done notes {self.pid}", self.db)["text"]
        self.assertIn("teesesanu", reply)
        self.assertIn("code maarchaledu", reply)
        self.assertEqual(dp.open_rows(self.db), [])
        again = call(f"todo done notes {self.pid}", self.db)["text"]
        self.assertIn("open ga ledu", again)
        self.assertEqual(owner_todo._doctor(self.db), [])

    def test_no_proposal_means_no_todo_row(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = str(Path(tmp) / "empty.db")
            guardrails.connect(db).close()
            self.assertEqual(owner_todo._doctor(db), [])


class DoctorHookIsSafe(unittest.TestCase):
    def test_a_broken_proposal_store_never_breaks_the_doctor_path(self):
        import doctor
        with mock.patch("doctor_proposals.note_failure", side_effect=RuntimeError("db locked")), \
             mock.patch.object(doctor, "is_paused", return_value=True):
            out = doctor.diagnose_and_remedy("publisher", "agent cycle", "boom", db_path=":memory:")
        self.assertEqual(out["category"], "paused")


if __name__ == "__main__":
    unittest.main()
