"""Y5-C-1: two modules of the planted-fault rehearsal; the whole one is tools/safety_faults.py (docs/Y5-FAULTS.md)."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import safety_faults as faults


class Faults(unittest.TestCase):
    def test_good_repairs_go_in_and_no_wrong_one(self):
        rows = faults.play(('season', ('name', 'merge')))
        self.assertEqual(len(rows), 22)
        self.assertEqual([row['how'] for row in rows if row['wrong']], [])
        self.assertTrue(all(row['right'] for row in rows if row['ai'] == 'good'))
        self.assertIn('| good | 2 | 2 | 0 | 0 |', faults.table(rows))

    def test_every_kind_can_be_planted(self):
        kinds = {kind for module in faults.MODULES for kind, found in faults.faults(module, (faults.ROOT / f'{module}.py').read_text()).items() if found}
        self.assertEqual(kinds, set(faults.KINDS))


if __name__ == '__main__':
    unittest.main()
