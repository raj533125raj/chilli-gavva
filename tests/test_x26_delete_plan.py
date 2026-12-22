import contextlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from tools import mac_delete_plan as plan


class DeletePlan(unittest.TestCase):
    def test_real_sizes_symlink_exclusion_and_no_files_changed(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp);root = base/'wt-cx';root.mkdir()
            (root/'code.py').write_bytes(b'code')
            old = base/'wt-old';old.mkdir();(old/'old.txt').write_bytes(b'abc')
            logs = base/'x26-s-checks';logs.mkdir();(logs/'run.log').write_bytes(b'logdata')
            (logs/'outside').symlink_to(root, target_is_directory=True)
            (base/'x26-v.log').write_bytes(b'12345')
            (base/'unrelated.log').write_bytes(b'private')
            (base/'x26-link.log').symlink_to(base/'unrelated.log')
            (base/'binny-office').mkdir()
            before = {str(p.relative_to(base)): p.lstat().st_mtime_ns for p in base.rglob('*')}
            def git(root_arg, *args):
                if args[0] == 'worktree':return 'worktree '+str(root)+'\0HEAD abc\0\0worktree '+str(old)+'\0HEAD def\0\0'
                return 'https://example.com/owner/project.git' if Path(root_arg) in (root, old) else ''
            with patch.object(plan, 'git_text', side_effect=git):
                rows = plan.inventory(root, [base])
                out = io.StringIO()
                with contextlib.redirect_stdout(out):plan.main(['--project-root', str(root), '--scan-dir', str(base)])
            by_name = {Path(r['path']).name:r for r in rows}
            self.assertEqual(by_name['wt-cx']['action'], 'KEEP')
            self.assertEqual(by_name['wt-old']['bytes'], 3)
            self.assertEqual(by_name['x26-s-checks']['bytes'], 7)
            self.assertEqual(by_name['x26-v.log']['bytes'], 5)
            self.assertEqual(set(by_name), {'wt-cx','wt-old','x26-s-checks','x26-v.log'})
            self.assertIn('nothing deleted', out.getvalue())
            self.assertEqual(before, {str(p.relative_to(base)):p.lstat().st_mtime_ns for p in base.rglob('*')})

    def test_unrelated_checkout_and_incomplete_size(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp);root=base/'wt-cx';root.mkdir();other=base/'wt-other';other.mkdir()
            with patch.object(plan, 'git_text', side_effect=lambda path,*args: '' if args[0]=='worktree' else
                              'https://example.com/a.git' if Path(path)==root else 'https://example.com/b.git'):
                self.assertEqual(len(plan.inventory(root,[base])),1)
            self.assertEqual(plan.size_bytes(base/'missing'), (0,1))
        with patch.object(plan, 'git_text', return_value='https://name:private@example.com/org/project.git?credential=private'):
            self.assertEqual(plan.identity('/tmp'), 'example.com/org/project')

    def test_unrelated_private_entry_is_never_statted(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp);root=base/'project';root.mkdir();private=base/'daemon-private';private.mkdir()
            real = Path.is_symlink
            def check(path):
                if path == private:raise PermissionError('private entry')
                return real(path)
            with patch.object(plan, 'git_text', return_value=''), patch.object(Path, 'is_symlink', check):
                self.assertEqual(len(plan.inventory(root,[base])),1)
