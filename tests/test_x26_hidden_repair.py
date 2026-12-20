"""Hidden repair reuses the real relist gate, only for fresh robot-owned receipts."""
import datetime as dt
import hashlib
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch
import guardrails
import gumroad_autolist as auto
import hidden_repair
import public_store

NOW = dt.datetime(2026, 12, 20, 7, tzinfo=dt.timezone.utc)


class Repair(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = str(Path(tmp.name)/'robot.db')
        guardrails.connect(self.db).close()
        self.path = Path(tmp.name)/'product.zip'
        self.path.write_bytes(b'gated pack fixture')
        with auto.connect(self.db) as conn:
            conn.execute("INSERT INTO gumroad_attempts VALUES(51,1,'2026-12-19','listed','p51','https://example.gumroad.com/l/pack51','paid','Planner')")
        auto.put('enabled', True, self.db)
        auto.put('probe', {'ok': True}, self.db)
        auto.put('upload_digest_51', hashlib.sha256(self.path.read_bytes()).hexdigest(), self.db)
        auto.put(public_store.STATE_KEY, {'day': auto.local_day(NOW), 'hidden': [
            {'id': 'p51', 'reason': 'unpublished (API)', 'aid': 51},
            {'id': 'foreign', 'reason': 'unpublished'}, {'id': 'p52', 'reason': 'profile layout'}]}, self.db)
        self.client = Mock()
        self.client.get_product.return_value = {'id': 'p51', 'published': False}
        self.pack = SimpleNamespace(aid=51, zip_path=self.path, sample_parent=None, bundle_members=[])

    def run_repair(self):
        with patch('gumroad_autolist.choices', return_value=[self.pack]), patch('gumroad_autolist.final_buyer_check'), patch('gumroad_autolist.refresh_pages'), patch('tg_listed.set_listed', return_value={'ok': True}), patch('selltest.start_listed'):
            return hidden_repair.run(self.db, now=NOW, client=self.client)

    def test_guarded_enable_and_undo_remain_existing_flow(self):
        out = self.run_repair()
        self.assertEqual(len(out), 1)
        self.assertIn('/unlist 51', out[0][1])
        self.client.enable.assert_called_once_with('p51')
        with auto.connect(self.db) as conn:
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM gumroad_daily').fetchone()[0], 1)
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM gumroad_notices').fetchone()[0], 1)

    def test_off_pause_stale_intentionally_disabled_and_cap_never_enable(self):
        auto.put('enabled', False, self.db)
        self.assertEqual(self.run_repair(), [])
        auto.put('enabled', True, self.db)
        with patch('guardrails.automation_allowed', return_value=False):
            self.assertEqual(self.run_repair(), [])
        with auto.connect(self.db) as conn:
            conn.executemany('INSERT INTO gumroad_daily VALUES(?,?)', [(auto.local_day(NOW), a) for a in (1, 2)])
        self.run_repair()
        self.client.enable.assert_not_called()
        with auto.connect(self.db) as conn:
            conn.execute("UPDATE gumroad_attempts SET state='disabled'")
        self.assertEqual(self.run_repair(), [])

    def test_failed_readiness_does_not_disable_still_listed_product(self):
        with patch('gumroad_autolist.choices', return_value=[]):
            hidden_repair.run(self.db, now=NOW, client=self.client)
        self.client.enable.assert_not_called()
        self.client.disable.assert_not_called()
        self.assertEqual(auto.records(self.db)[51]['state'], 'listed')
