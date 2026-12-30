"""Y2-B: part 2 of 3 of tests/test_och_niche_sweep.py (see tests/shared_out.py)."""
import unittest

from tests import test_och_niche_sweep as sweep
from tests.shared_out import part

KINDS = part(sweep.FORMAT_ORDER, 1, 'och_niche_sweep')
globals().update(sweep.kind_classes(KINDS, __name__))

if __name__ == '__main__':
    unittest.main()
