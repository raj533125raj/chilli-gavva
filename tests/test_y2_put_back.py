"""Y2-C-2: putting the code back writes only what differs, and still repairs every kind of damage."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import atomic_state
from tools import last_green


class PutBackTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.source, self.target = Path(folder.name, 'good'), Path(folder.name, 'repo')
        for number in range(5):
            path = self.source / 'part' / f'{number}.py'
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(f'number = {number}\n')
            path.chmod(0o644)
        last_green.copy_path(self.source, self.target)

    def again(self):
        with mock.patch.object(atomic_state, 'write_bytes', side_effect=atomic_state.write_bytes) as write:
            last_green.copy_path(self.source, self.target)
        for path in self.source.rglob('*.py'):
            there = self.target / path.relative_to(self.source)
            self.assertFalse(there.is_symlink())
            self.assertEqual(there.read_bytes(), path.read_bytes())
            self.assertEqual(there.stat().st_mode, path.stat().st_mode)
        return write.call_count

    def test_nothing_changed_writes_nothing(self):
        self.assertEqual(self.again(), 0)

    def test_same_length_change_and_missing_file_are_repaired(self):
        (self.target / 'part/1.py').write_text('number = 9\n')
        (self.target / 'part/2.py').unlink()
        self.assertEqual(self.again(), 2)

    def test_a_link_with_the_same_content_becomes_a_real_file(self):
        path = self.target / 'part/3.py'
        path.unlink()
        path.symlink_to(self.source / 'part/3.py')
        self.assertEqual(self.again(), 1)

    def test_only_the_rights_changed(self):
        os.chmod(self.target / 'part/4.py', 0o755)
        self.assertEqual(self.again(), 0)


if __name__ == '__main__':
    unittest.main()
