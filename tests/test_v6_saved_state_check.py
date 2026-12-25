"""V6: the look at old saved states finds a missing part, a wrong check sum and a cut file."""
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from tools import saved_state_check as check

WHOLE = b'Salted__' + b'x' * 56


class SavedStates(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.git('init', '-q')

    def git(self, *args, day='2026-11-30'):
        stamp = f'{day}T12:00:00+0000'
        subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@x', *args], cwd=self.root, check=True, capture_output=True,
                       env={'PATH': '/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin', 'HOME': str(self.root), 'GIT_AUTHOR_DATE': stamp, 'GIT_COMMITTER_DATE': stamp})

    def save(self, files, day='2026-11-30'):
        for name, data in files.items():
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            (self.root / name).write_bytes(data)
        self.git('add', '-A')
        self.git('commit', '-q', '-m', 'save', day=day)
        return check.git('rev-parse', 'HEAD', root=self.root).decode().strip()

    def parts(self, first=WHOLE, second=b'y' * 32, mark=None, paper=None):
        mark = mark or hashlib.sha256(WHOLE + b'y' * 32).hexdigest()
        return {check.DATABASE: WHOLE, check.PRODUCTS + '.parts/part-000': first, check.PRODUCTS + '.parts/part-001': second,
                check.PRODUCTS + '.parts/SHA256': mark.encode() + b'\n', check.VERSION: json.dumps(paper or {'sha256': mark}).encode()}

    def test_last_save_of_each_month(self):
        self.save({check.DATABASE: WHOLE}, '2026-10-02')
        self.save({check.DATABASE: WHOLE + b'z' * 16}, '2026-10-30')
        self.save({check.DATABASE: WHOLE + b'q' * 16}, '2026-11-01')
        self.assertEqual([row[:2] for row in check.saves(root=self.root)], [('2026-10', '2026-10-30'), ('2026-11', '2026-11-01')])

    def test_whole_parts_are_good_and_a_changed_or_lost_part_is_not(self):
        self.assertIs(check.look(self.save(self.parts()), self.root)['products'][0], True)
        self.assertIs(check.look(self.save(self.parts(second=b'y' * 31 + b'z')), self.root)['products'][0], False)
        files = self.parts()
        self.save(files)
        (self.root / (check.PRODUCTS + '.parts/part-001')).unlink()
        self.assertIs(check.look(self.save({check.DATABASE: WHOLE + b'n' * 16}), self.root)['products'][0], False)

    def test_a_cut_or_open_database_is_bad(self):
        self.assertEqual(check.look(self.save({check.DATABASE: WHOLE[:-3]}), self.root)['database'], (False, 'is cut off'))
        self.assertIs(check.look(self.save({check.DATABASE: b'SQLite format 3' + b'x' * 49}), self.root)['database'][0], False)

    def test_products_in_a_release_are_named_not_called_good(self):
        commit = self.save({check.DATABASE: WHOLE, check.VERSION: json.dumps({'asset': 'products-1.tar.gz.enc', 'sha256': 'a'}).encode()})
        good, words = check.look(commit, self.root)['products']
        self.assertIsNone(good)
        self.assertIn('products-1', words)


if __name__ == '__main__':
    unittest.main()
