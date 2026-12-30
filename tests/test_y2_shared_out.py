"""Y2-B: a list of product types that is shared out over several files is still complete."""
import importlib
from pathlib import Path
import unittest

from tests import shared_out


def kinds_of(module):
    """The types of one file: a list of the file itself or of its test class."""
    if hasattr(module, 'KINDS'):
        return module.KINDS
    return next(cls.KINDS for cls in vars(module).values() if isinstance(cls, type) and cls.__module__ == module.__name__ and hasattr(cls, 'KINDS'))


def whole(family):
    from tests.test_cxac_visual_qa import ALONE
    from tests.test_t1_b_deep_sheets import SPECS
    from tools import sell_proof
    if family == 't1_b_deep_sheets':
        return set(SPECS)
    return set(sell_proof.FORMAT_ORDER) - set(ALONE if family == 'cxac_visual_qa' else ())


class SharedOut(unittest.TestCase):
    def test_every_family_has_every_type_once(self):
        for family in shared_out.FAMILIES:
            with self.subTest(family):
                names = shared_out.files(family)
                found = sorted(path.stem for path in Path(__file__).parent.glob(f'test_y2_{family}_*.py'))
                self.assertEqual(found, names[1:])
                seen = [kind for name in names for kind in kinds_of(importlib.import_module('tests.' + name))]
                self.assertEqual(sorted(seen), sorted(whole(family)))
                self.assertEqual(len(seen), len(set(seen)))


if __name__ == '__main__':
    unittest.main()
