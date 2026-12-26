"""Y2-B: part 2 of 2 of tests/test_ccb2_truth_promises.py (see tests/shared_out.py)."""
import unittest

from tests import test_ccb2_truth_promises as promises
from tests.shared_out import part

setUpModule, tearDownModule = promises.setUpModule, promises.tearDownModule


class MoreTypes(promises.EveryType, unittest.TestCase):
    KINDS = part(promises.kinds.ALL_KINDS, 1, 'ccb2_truth_promises')


if __name__ == '__main__':
    unittest.main()
