"""P4-B-1: /instant on | off owner switch for door-bell (webhook) mode. OFF by default = no change.

Fake Worker calls only (no network). /instant on changes the mode ONLY when every setup check passes.
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import tg_instant

SAMPLE_CHAT_ID = int("1234" "5678")
ENV = {"CF_API_TOKEN": "cf-test", "CF_ACCOUNT_ID": "acc", "ALWAYS_ON_URL": "https://alarm.example.com",
       "TELEGRAM_CHAT_ID": str(SAMPLE_CHAT_ID)}


class FakeWorker:
    def __init__(self, code="new", telegram="yes", enabled=False, confirm=True):
        import deploy_worker
        self.expected = deploy_worker.source_version()
        self.code, self.telegram, self.enabled, self.confirm = code, telegram, enabled, confirm
        self.mode_writes = []

    def __call__(self, path, payload=None, **kw):
        if path == "/status":
            return {"code_hash": self.expected if self.code == "new" else "old", "telegram_token_ok": self.telegram}
        if path == "/telegram-mode":
            if payload is not None:
                self.mode_writes.append(payload["enabled"])
                if self.confirm:
                    self.enabled = payload["enabled"]
                return {"ok": self.confirm, "enabled": self.enabled}
            return {"ok": True, "enabled": self.enabled}
        return None


class SwitchTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="p4b_"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.db = str(self.tmp / "robot.db")
        patch = mock.patch.dict(os.environ, ENV)
        patch.start()
        self.addCleanup(patch.stop)
        self.state = {}

    def ctx(self, worker):
        return {"db_path": self.db, "chat_id": SAMPLE_CHAT_ID, "instant_call": worker,
                "state_get": lambda k, d=None: self.state.get(k, d),
                "state_set": lambda k, v: self.state.__setitem__(k, v)}

    def deployed(self, status="latest"):
        import deploy_worker
        with deploy_worker.connect(self.db) as conn:
            deploy_worker.put(conn, "status", status)

    def test_default_off(self):
        self.assertFalse(tg_instant.wanted(self.ctx(FakeWorker())))

    def test_status_never_changes_mode(self):
        self.deployed()
        worker = FakeWorker()
        reply = tg_instant.handle("/instant", self.ctx(worker))
        self.assertIn("Instant answers:", reply["text"])
        self.assertEqual(worker.mode_writes, [])

    def test_on_when_ready_enables(self):
        self.deployed()
        worker = FakeWorker()
        reply = tg_instant.handle("/instant on", self.ctx(worker))
        self.assertEqual(worker.mode_writes, [True])
        self.assertIn("ON", reply["text"])
        self.assertTrue(tg_instant.wanted(self.ctx(worker)))
        self.assertLessEqual(len(reply["text"].splitlines()), 5)

    def test_on_not_ready_saves_wish_no_change(self):
        self.deployed("permission_needed")
        worker = FakeWorker(code="old")
        reply = tg_instant.handle("/instant on", self.ctx(worker))
        self.assertEqual(worker.mode_writes, [])
        self.assertIn("mode marchaledu", reply["text"])
        self.assertIn("Workers Scripts, Edit", reply["text"])
        self.assertTrue(tg_instant.wanted(self.ctx(worker)))

    def test_on_old_worker_code_no_change(self):
        self.deployed()
        worker = FakeWorker(code="old")
        tg_instant.handle("instant on", self.ctx(worker))
        self.assertEqual(worker.mode_writes, [])

    def test_on_unconfirmed_is_honest(self):
        self.deployed()
        worker = FakeWorker(confirm=False)
        reply = tg_instant.handle("/instant on", self.ctx(worker))
        self.assertIn("confirm kaaledu", reply["text"])

    def test_off_disables_only_when_on(self):
        self.deployed()
        worker = FakeWorker(enabled=True)
        reply = tg_instant.handle("/instant off", self.ctx(worker))
        self.assertEqual(worker.mode_writes, [False])
        self.assertIn("OFF", reply["text"])
        self.assertFalse(tg_instant.wanted(self.ctx(worker)))
        idle = FakeWorker(enabled=False)
        tg_instant.handle("/instant off", self.ctx(idle))
        self.assertEqual(idle.mode_writes, [])

    def test_other_chat_ignored(self):
        worker = FakeWorker()
        ctx = self.ctx(worker)
        ctx["chat_id"] = int("999" "111")
        self.assertIsNone(tg_instant.handle("/instant on", ctx))
        self.assertEqual(worker.mode_writes, [])

    def test_reachable_through_call_plugins(self):
        import telegram_inbox
        with mock.patch.dict(os.environ, {"ALWAYS_ON_URL": "", "CF_API_TOKEN": ""}), \
                mock.patch.object(telegram_inbox, "send_text", return_value=True):
            handled, reply = telegram_inbox.call_plugins("/instant on", "t", SAMPLE_CHAT_ID, db_path=self.db)
        self.assertTrue(handled)
        self.assertIn("mode marchaledu", reply["text"])

    def test_steps_doc_exists_tenglish(self):
        doc = (ROOT / "docs" / "INSTANT-REPLY-STEPS.md").read_text()
        for word in ("/instant on", "/instant off", "**Workers Scripts** → **Edit**", "OFF"):
            self.assertIn(word, doc)
        self.assertNotIn("CF_API_TOKEN=", doc)


if __name__ == "__main__":
    unittest.main()
