"""CUG-1: the BIG-19 evening-only Agent board line is applied in message_diet; /instant status names
exactly what is missing for instant answers (fake Worker calls, no network)."""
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

import message_diet
import tg_instant

SAMPLE_CHAT_ID = int("1234" "5678")
ENV = {"CF_API_TOKEN": "cf-test", "CF_ACCOUNT_ID": "acc", "ALWAYS_ON_URL": "https://alarm.example.com"}


class EveningOnlyTests(unittest.TestCase):
    def test_applied_in_production_source(self):
        source = (ROOT / "message_diet.py").read_text()
        self.assertIn("EVENING_ONLY = 'Agent board: owner choice kavali'", source)
        self.assertEqual(message_diet.EVENING_ONLY, "Agent board: owner choice kavali")
        import agent_board
        self.assertIn("group='Agent board: owner choice kavali'", (ROOT / "agent_board.py").read_text())

    def test_morning_keeps_it_evening_shows_it_once(self):
        tmp = Path(tempfile.mkdtemp(prefix="cug1_"))
        self.addCleanup(shutil.rmtree, tmp, True)
        db = str(tmp / "robot.db")
        morning = dt.datetime(2026, 12, 3, 3, tzinfo=dt.timezone.utc)
        evening = dt.datetime(2026, 12, 3, 14, 30, tzinfo=dt.timezone.utc)
        message_diet.enqueue("Agent board: Pack 4 ki owner choice kavali.\nNext: /view 4", db, morning,
                             group=message_diet.EVENING_ONLY)
        sent = []
        facts = dict(drafts_waiting=0, built=0, council_rejected=0, rule_proposals=0)
        with mock.patch("daily_report.product_path", return_value=facts), \
                mock.patch("gumroad_sales.counts", return_value=[]), \
                mock.patch("council_learning.pass_rate", return_value=None), \
                mock.patch("product_council.precheck_counts", return_value=(0, 0)):
            message_diet.scheduled(lambda t: sent.append(t) or True, db, morning)
            message_diet.scheduled(lambda t: sent.append(t) or True, db, evening)
        self.assertNotIn("Owner choice", sent[0])
        self.assertIn("Owner choice (/todo) 1", sent[1])   # B11-F-1: the card says where to press
        self.assertLessEqual(len(sent[1].splitlines()), 5)
        with message_diet.connect(db) as conn:
            self.assertEqual(conn.execute("SELECT carded FROM message_events").fetchone()[0], 1)


class InstantTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="cug1i_"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.db = str(self.tmp / "robot.db")

    def fake_call(self, code="new", telegram="yes", mode=None):
        import deploy_worker
        expected = deploy_worker.source_version()

        def call(path, payload=None, **kw):
            if path == "/status":
                return {"code_hash": expected if code == "new" else "old", "telegram_token_ok": telegram}
            if path == "/telegram-mode":
                return mode if mode is not None else {"ok": True, "enabled": False}
            return None
        return call

    def status(self, deploy=None, env=ENV, **call):
        if deploy:
            import deploy_worker
            with deploy_worker.connect(self.db) as conn:
                deploy_worker.put(conn, "status", deploy)
        with mock.patch.dict(os.environ, env, clear=False):
            for k in ENV:
                if k not in env:
                    os.environ.pop(k, None)
            return tg_instant.text(tg_instant.facts(self.db, self.fake_call(**call), env))

    def test_permission_missing_named_first(self):
        text = self.status("permission_needed", code="old")
        self.assertIn("Cloudflare thaalam: ledu", text)
        self.assertTrue(text.splitlines()[-1].startswith("Next: Cloudflare lo okka permission kavali: Workers Scripts, Edit"))

    def test_permission_ok_webhook_off(self):
        text = self.status("latest")
        self.assertIn("Cloudflare thaalam: yes; program kothadena: yes", text)
        self.assertIn("Switch: OFF", text)
        self.assertIn("--enable", text.splitlines()[-1])
        self.assertLessEqual(len(text.splitlines()), 5)

    def test_ready(self):
        text = self.status("latest", mode={"ok": True, "enabled": True})
        self.assertTrue(text.startswith("Instant answers: READY"))
        self.assertIn("Switch: ON", text)

    def test_no_token_and_no_worker(self):
        text = self.status(env={})
        self.assertIn("CF_API_TOKEN ledu", text)
        self.assertIn("Next: Cloudflare lo okka permission", text)

    def test_worker_unreachable_is_unknown_not_off(self):
        import deploy_worker
        with deploy_worker.connect(self.db) as conn:
            deploy_worker.put(conn, "status", "latest")
        text = tg_instant.text(tg_instant.facts(self.db, lambda *a, **k: None, ENV))
        self.assertIn("program kothadena: teliyadu", text)
        self.assertIn("Switch: teliyadu", text)

    def test_reachable_through_call_plugins(self):
        import telegram_inbox
        with mock.patch.dict(os.environ, {"TELEGRAM_CHAT_ID": str(SAMPLE_CHAT_ID), "CF_API_TOKEN": "", "ALWAYS_ON_URL": ""}), \
                mock.patch.object(telegram_inbox, "send_text", return_value=True):
            handled, reply = telegram_inbox.call_plugins("/instant status", "t", SAMPLE_CHAT_ID, db_path=self.db)
        self.assertTrue(handled)
        self.assertIn("Instant answers:", reply["text"])


if __name__ == "__main__":
    unittest.main()
