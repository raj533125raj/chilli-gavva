"""CUJ-1: doctor recipe book — 15 recipes, pick 1-2 by error class, safe automatic part, learning log."""
from __future__ import annotations

import datetime as dt
import os
import shutil
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import doctor_recipes as recipes
import guardrails

NOW = dt.datetime(2026, 12, 9, 10, 0, tzinfo=dt.timezone.utc)


def facts(cls, msg, step="draft", agent="Worker", task_id=None):
    return {"error_class": cls, "error_message": msg, "step": step, "agent": agent, "task_id": task_id}


class BookTests(unittest.TestCase):
    def test_fifteen_recipes_with_safe_actions_only(self):
        book = recipes.load()
        self.assertEqual(len(book), 15)
        self.assertEqual(len({r["id"] for r in book}), 15)
        for r in book:
            self.assertTrue(r["auto"], r["id"])
            self.assertTrue(set(r["auto"]) <= set(recipes.SAFE_ACTIONS), r["id"])
            self.assertGreaterEqual(len([l for l in r["text"].splitlines() if l[:2].rstrip(".").isdigit()]), 2, r["id"])
            self.assertNotRegex(r["text"], r"\$\d|\b(?:token|key)\s*[:=]\s*\S{8,}")

    def test_pick_by_error_class(self):
        cases = {
            ("RuntimeError", "Groq HTTP 429 too many requests"): "rate-limit-ai",
            ("RuntimeError", "daily limit reached (RPD)"): "daily-quota",
            ("AIUnavailable", "no answer from any AI"): "empty-ai-answer",
            ("JSONDecodeError", "Expecting value: line 1 column 1 (json)"): "bad-json",
            ("FileNotFoundError", "No such file or directory: listing.md"): "missing-file",
            ("StuckWorkError", "task stuck running 40 min"): "stuck-lease",
            ("RuntimeError", "save failed: push rejected (non-fast-forward)"): "save-failure",
            ("APIError", "Gumroad 401 unauthorized"): "gumroad-4xx",
            ("APIError", "Gumroad 503 service unavailable"): "gumroad-5xx",
            ("HTTPError", "Telegram 429 retry after 30"): "telegram-429",
            ("OSError", "[Errno 28] No space left on device"): "disk-full",
            ("TimeoutError", "read timed out"): "timeout",
            ("OperationalError", "database is locked"): "database-locked",
            ("RuntimeError", "Telegram getUpdates 409 (another program"): "telegram-token",
            ("ApiError", "GitHub workflow dispatch failed"): "github-api",
        }
        for (cls, msg), first in cases.items():
            picked = recipes.pick(facts(cls, msg))
            self.assertTrue(1 <= len(picked) <= 2, msg)
            self.assertEqual(picked[0]["id"], first, msg)


class RunTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="cuj1_"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.db = str(self.tmp / "robot.db")

    def test_rate_limit_runs_safe_part_and_logs(self):
        import workforce
        tid = workforce.enqueue("draft", {"topic": "x"}, db_path=self.db)
        with guardrails.connect(self.db) as conn:
            conn.execute("UPDATE tasks SET status='failed', attempts=1 WHERE id=?", (tid,))
        with mock.patch("llm_router.set_cooldown") as cool:
            done = recipes.apply(facts("RuntimeError", "Groq 429 too many requests", task_id=tid), self.db, NOW)
        self.assertEqual(done[0][0], "rate-limit-ai")
        self.assertEqual({c.args[0] for c in cool.call_args_list}, {"Groq", "Gemini"})
        with guardrails.connect(self.db) as conn:
            self.assertEqual(conn.execute("SELECT status FROM tasks WHERE id=?", (tid,)).fetchone()[0], "queued")
            self.assertEqual(conn.execute("SELECT recipe, outcome FROM doctor_recipe_log").fetchall()[0],
                             ("rate-limit-ai", "applied"))

    def test_disk_full_removes_only_own_old_temp_folders(self):
        temp, upload = self.tmp / "tmp", self.tmp / "products" / "upload"
        for path in (temp / "chilli-pictures-old", temp / "chilli-meme-new", temp / "chilli-ci-parity-x",
                     temp / "other-app", upload / ".prepare-old", upload / "12-real-pack"):
            path.mkdir(parents=True)
        old = time.time() - 3 * 86400
        for path in (temp / "chilli-pictures-old", temp / "chilli-ci-parity-x", temp / "other-app",
                     upload / ".prepare-old", upload / "12-real-pack"):
            os.utime(path, (old, old))
        os.utime(temp / "chilli-meme-new", (time.time(), time.time()))
        note = recipes._clean_temp({}, self.db, temp_root=temp, upload_root=upload)
        self.assertEqual(note, "2 old temp folders removed")
        self.assertEqual(sorted(p.name for p in temp.iterdir()), ["chilli-ci-parity-x", "chilli-meme-new", "other-app"])
        self.assertEqual([p.name for p in upload.iterdir()], ["12-real-pack"])

    def test_stuck_lease_recipe_frees_leases(self):
        import product_pipeline
        with product_pipeline.connect(self.db) as conn:
            conn.execute("INSERT INTO product_deliveries (approval_id, status, lease_until) VALUES (5, 'building', ?)",
                         (time.time() - 60,))
            conn.execute("INSERT INTO product_deliveries (approval_id, status, lease_until) VALUES (6, 'building', ?)",
                         (time.time() + 600,))
        done = recipes.apply(facts("StuckWorkError", "build lease stuck"), self.db, NOW)
        self.assertEqual(done[0][0], "stuck-lease")
        with product_pipeline.connect(self.db) as conn:
            leases = dict(conn.execute("SELECT approval_id, lease_until > 0 FROM product_deliveries"))
        self.assertEqual(leases, {5: 0, 6: 1})

    def test_bad_json_product_build_uses_rules_spec_next(self):
        import product_pipeline
        with product_pipeline.connect(self.db) as conn:
            conn.execute("INSERT INTO product_deliveries (approval_id, status) VALUES (9, 'retry')")
        recipes.apply(facts("JSONDecodeError", "json decode Expecting value", step="product_9_build"), self.db, NOW)
        self.assertTrue(product_pipeline.forced_fallback(9, self.db))

    def test_worked_failed_and_weekly_best_line(self):
        with mock.patch("llm_router.set_cooldown"):
            recipes.apply(facts("RuntimeError", "Groq 429", step="a"), self.db, NOW)
            recipes.apply(facts("TimeoutError", "timed out", step="b"), self.db, NOW)
            # step b fails again 2 hours later: its timeout recipe did not work
            recipes.apply(facts("TimeoutError", "timed out", step="b"), self.db, NOW + dt.timedelta(hours=2))
        line = recipes.weekly_line(self.db, NOW + dt.timedelta(days=2))
        self.assertEqual(line, "Doctor best recipes: rate-limit-ai 1/1, timeout 1/2")

    def test_doctor_uses_recipes_for_non_code_errors(self):
        import doctor
        with mock.patch.object(doctor, "send_doctor_card"), mock.patch("llm_router.set_cooldown"), \
                mock.patch.object(doctor, "is_paused", return_value=False):
            doctor.diagnose_and_remedy("Worker", "draft", RuntimeError("Groq 429 too many requests"), db_path=self.db)
        with recipes.connect(self.db) as conn:
            self.assertEqual(conn.execute("SELECT recipe FROM doctor_recipe_log").fetchall()[0][0], "rate-limit-ai")

    def test_weekly_line_in_sunday_card_source(self):
        diet = (ROOT / "message_diet.py").read_text(encoding="utf-8")
        self.assertIn("doctor_recipes.weekly_line(db_path,now)", diet)

    def test_doctor_playbook_task_choice_is_kept(self):
        import doctor
        import workforce
        tid = workforce.enqueue("draft", {"topic": "x"}, db_path=self.db)
        with mock.patch.object(doctor, "send_doctor_card"), mock.patch("llm_router.set_cooldown"), \
                mock.patch.object(doctor, "is_paused", return_value=False):
            doctor.diagnose_and_remedy("Worker", "draft", "429 Daily quota exceeded", task_id=tid, db_path=self.db)
        with guardrails.connect(self.db) as conn:
            self.assertEqual(conn.execute("SELECT status FROM tasks WHERE id=?", (tid,)).fetchone()[0], "deferred")


if __name__ == "__main__":
    unittest.main()
