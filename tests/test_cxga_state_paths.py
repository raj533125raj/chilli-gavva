"""Audit all repository scans/copies, including the original day-after callers."""
import ast
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import state_paths
import secret_guard
from tools import ci_parity, robot_day_sim, last_green
import autofix

ROOT = Path(__file__).resolve().parents[1]
# Repository-wide enumerators/copy boundaries. Product-only walkers (builders,
# image tools, marketing packs, public-site output) never enumerate the repo.
CALLERS = {
    'secret_guard.py': '_opaque_state',
    'tools/ci_parity.py': 'private_state',
    'tools/robot_day_sim.py': 'tracked_files',
    'tools/autofix_drill.py': 'setup',
    'tools/last_green.py': 'protected',
    'improver.py': 'verify_proposal',
    'autofix.py': 'protected_path',
    'tools/ci_test_plan.py': 'state_only',
}


class PrivatePaths(unittest.TestCase):
    def test_all_forms_and_atomic_siblings(self):
        private = ('agent_data.db', 'agent_data.db-wal', 'agent_data.db.enc',
                   'products.tar.gz.enc', 'products.tar.gz.enc.joining',
                   'products.tar.gz.enc.parts', 'products.tar.gz.enc.parts/part-000',
                   'products.version', 'products.version.state-tmp',
                   'web/data/status.json', 'web/data/status.json.tmp', '.scheduler_locks', '.scheduler_locks/x')
        for name in private:
            for candidate in (name, './' + name, '/tmp/clone/' + name, name.replace('/', '\\')):
                self.assertTrue(state_paths.is_private_state(candidate), candidate)
                self.assertTrue(ci_parity.private_state(candidate), candidate)
                self.assertTrue(last_green.protected(candidate), candidate)
        for name in ('state_paths.py', 'docs/notes.md', 'products/cover.png', 'web/data/public.json'):
            self.assertFalse(state_paths.is_private_state(name), name)

    def test_every_repository_boundary_uses_the_shared_helper(self):
        self.assertEqual(len(CALLERS), 8)
        for filename, function in CALLERS.items():
            tree = ast.parse((ROOT / filename).read_text())
            fn = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == function)
            self.assertTrue(any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                                and n.func.id == 'is_private_state' for n in ast.walk(fn)), filename)

    def test_pointer_and_parts_never_reach_scan_file(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for name in ('products.tar.gz.enc.parts/part-000', 'products.version.state-tmp', 'code.py'):
                p = root / name;p.parent.mkdir(parents=True, exist_ok=True);p.write_text('clean')
            with patch.object(secret_guard, 'scan_file', return_value=[]) as scan:
                self.assertEqual(secret_guard.scan(root=temp), [])
                self.assertEqual([Path(c.args[0]).name for c in scan.call_args_list], ['code.py'])
            self.assertEqual(robot_day_sim.tracked_files(root), ['code.py'])

    def test_plaintext_state_still_gets_secret_checked_before_save(self):
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp) / 'web/data/status.json';p.parent.mkdir(parents=True)
            p.write_text('gsk_' + 'z' * 24)
            self.assertTrue(secret_guard.scan(['web/data/status.json'], root=temp, allow=[]))

    def test_private_state_cannot_be_automatically_edited(self):
        for name in ('state_paths.py','tools/after_save_rehearsal.py','products.version', 'products.tar.gz.enc.parts/part-000', 'agent_data.db-wal'):
            self.assertTrue(autofix.protected_path(name))
