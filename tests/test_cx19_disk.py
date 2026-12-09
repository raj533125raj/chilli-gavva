"""Exercise the actual parity entry point with unreachable large history."""
import json
import contextlib
import io
import os
from pathlib import Path
import subprocess
import tempfile
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts/ci_parity.sh'


def entry_namespace():
    source = SCRIPT.read_text().split("<<'PY'\n", 1)[1].rsplit('\nPY', 1)[0]
    namespace = {'__name__': 'parity_entry'}
    # Load the real preparation function without running the CLI.
    exec(source.split('parity.sync_checkout = shallow_checkout')[0], namespace)
    return namespace


PLENTY = type('Usage', (), {'free': 100 * 1024 ** 3})()   # lead fix push129: never depend on the real machine's free disk


class DiskTests(unittest.TestCase):
    def test_shallow_copy_excludes_deleted_big_history_and_overlays_code(self):
        from tools import ci_parity
        with tempfile.TemporaryDirectory() as temp:
            root, work = Path(temp).resolve() / 'source', Path(temp).resolve() / 'work'
            root.mkdir()
            def git(*args):
                return subprocess.check_output(['git', *args], cwd=root, stderr=subprocess.DEVNULL)
            git('init', '-q'); git('config', 'user.name', 'Test'); git('config', 'user.email', 'name@example.com')
            (root / 'old.bin').write_bytes(os.urandom(24 * 1024 * 1024))
            git('add', 'old.bin'); git('commit', '-qm', 'large old history')
            (root / 'old.bin').unlink(); (root / 'code.py').write_text('committed')
            git('add', '-A'); git('commit', '-qm', 'small tip')
            (root / 'code.py').write_text('working overlay')
            original_git = ci_parity.git
            def source_git(*args, cwd=None):
                return original_git(*args, cwd=cwd or root)
            with patch.object(ci_parity, 'ROOT', root), patch.object(ci_parity, 'git', source_git), \
                    patch('shutil.disk_usage', return_value=PLENTY):
                repo = entry_namespace()['shallow_checkout'](work)
                self.assertEqual((repo / 'code.py').read_text(), 'working overlay')
                self.assertEqual(subprocess.check_output(['git', 'rev-list', '--count', 'HEAD'], cwd=repo).strip(), b'1')
                total = sum(p.stat().st_size for p in work.rglob('*') if p.is_file())
                self.assertLess(total, 1024 ** 3)
                self.assertLess(total, 2 * 1024 ** 2)
                print('SHALLOW WORKSPACE: %d bytes; old 24 MiB blob excluded; below 1 GB' % total)
                entry_namespace()['shallow_checkout'](work)
                self.assertEqual(len(list(work.glob('repo'))), 1)

    def test_low_disk_refused_before_any_workspace_is_created(self):
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp) / 'work'
            with patch('shutil.disk_usage', return_value=type('Usage', (), {'free': 14 * 1024 ** 3})()):
                with self.assertRaisesRegex(ValueError, '15 GB'):
                    entry_namespace()['shallow_checkout'](work)
            self.assertFalse(work.exists())

    def test_unowned_workspace_is_never_deleted(self):
        with tempfile.TemporaryDirectory() as temp:
            owner = Path(temp) / 'keep.txt'; owner.write_text('keep')
            with patch('shutil.disk_usage', return_value=PLENTY), self.assertRaisesRegex(ValueError, 'unowned'):
                entry_namespace()['shallow_checkout'](temp)
            self.assertEqual(owner.read_text(), 'keep')

    def test_actual_entry_cleans_only_pass_and_keeps_evidence(self):
        from tools import ci_parity
        source = SCRIPT.read_text().split("<<'PY'\n", 1)[1].rsplit('\nPY', 1)[0]
        for status in (0, 1):
            with self.subTest(status=status), tempfile.TemporaryDirectory() as temp:
                work = Path(temp).resolve() / 'work'; work.mkdir()
                (work / 'source.json').write_text(json.dumps(str(ci_parity.ROOT)))
                (work / 'focused.log').write_text('Ran 1 test OK')
                with patch.object(ci_parity, 'main', return_value=status), \
                        patch.object(ci_parity, 'sync_checkout', ci_parity.sync_checkout), \
                        patch('tempfile.gettempdir', return_value=temp), \
                        patch.object(sys, 'argv', ['entry', '--workspace=' + str(work)]), \
                        contextlib.redirect_stdout(io.StringIO()):
                    with self.assertRaises(SystemExit) as stopped:
                        exec(source, {'__name__': 'parity_cli'})
                self.assertEqual(stopped.exception.code, status)
                self.assertEqual(work.exists(), bool(status))
                if not status:
                    self.assertEqual((work.with_name('work-evidence') / 'focused.log').read_text(), 'Ran 1 test OK')
