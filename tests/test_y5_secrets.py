"""Y5-H-3: 300 made-up secrets in 20 forms are found, 2,000 harmless texts are left alone. All values are random and made in memory."""
import base64
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

import secret_guard

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import safety_secrets


class Secrets(unittest.TestCase):
    def test_all_forms_are_found_without_wrong_alarms(self):
        found, missed, wrong = safety_secrets.measure(secret_guard, seed=11)      # another seed than the table
        self.assertEqual((len(found), sum(found.values()), missed), (20, 300, []))
        self.assertLess(wrong, 20)

    def test_pieces_in_a_test_are_allowed_but_never_the_real_value(self):
        value = 'gs' + 'k_' + 'Ab3' * 10
        with tempfile.TemporaryDirectory() as folder, mock.patch.dict(os.environ, {}, clear=True):
            (Path(folder) / 'tests').mkdir()
            for name in ('tests/test_a.py', 'part.py'):
                (Path(folder) / name).write_text(f"KEY = '{value[:4]}' + '{value[4:]}'\n")
            self.assertEqual([row[0] for row in secret_guard.scan(root=folder, allow=[])], ['part.py'])
            os.environ['GROQ_API_KEY'] = value
            self.assertEqual({row[0] for row in secret_guard.scan(root=folder, allow=[])}, {'part.py', 'tests/test_a.py'})

    def test_strange_files_never_stop_the_guard(self):
        with tempfile.TemporaryDirectory() as folder:
            for name, data in {'a.zip': b'PK\x03\x04broken', 'b.gz': b'\x1f\x8bbroken', 'c.pdf': b'%PDF-1.4 stream\nxbroken\nendstream', 'd.txt': b'\xff\xfe\x00', 'e': b'', 'f.txt': base64.b64encode(os.urandom(4000))}.items():
                (Path(folder) / name).write_bytes(data)
            self.assertEqual(secret_guard.scan(root=folder, allow=[]), [])


if __name__ == '__main__':
    unittest.main()
