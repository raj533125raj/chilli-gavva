"""Post-save parts and pointers stay outside text scans and robot sandboxes."""
from pathlib import Path
import tempfile
import unittest
from tools import ci_parity, robot_day_sim
import secret_guard


class StateIsolation(unittest.TestCase):
    def test_parts_and_pointer_variants_are_private(self):
        for name in ('products.tar.gz.enc.parts/part-000', 'products.version',
                     'products.version.tmp', '.scheduler_locks/run', 'web/data/status.json'):
            self.assertTrue(ci_parity.private_state(name), name)

    def test_scan_skips_ciphertext_and_pointer_but_checks_plain_database(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'products.tar.gz.enc.parts').mkdir()
            for name in ('products.tar.gz.enc.parts/part-000', 'products.version.tmp'):
                (root / name).write_text('gsk_' + 'z' * 24)
            self.assertEqual(secret_guard.scan(root=temp, allow=[]), [])
            (root / 'plain.txt').write_text('gsk_' + 'z' * 24)
            self.assertTrue(secret_guard.scan(root=temp, allow=[]))

    def test_fallback_file_walk_excludes_every_post_save_file(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for name in ('products.tar.gz.enc.parts/part-000', 'products.version',
                         'products.version.tmp', 'web/data/status.json', '.scheduler_locks/run', 'code.py'):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text('data')
            self.assertEqual(robot_day_sim.tracked_files(root), ['code.py'])
