"""Y2-B: the other half of the page types of tests/test_t2_print_proof.py."""
import unittest

from tests import test_t2_print_proof as proof


class MoreTypes(proof.EveryType, unittest.TestCase):
    KINDS = proof.KINDS[1::2]


if __name__ == '__main__':
    unittest.main()
