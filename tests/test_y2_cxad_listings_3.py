"""Y2-LIST: part 3 of 3 of the formats of tests/test_cxad_listings.py (see tests/shared_out.py)."""
import unittest

from tests import test_cxad_listings as listings
from tests.shared_out import part
from tools import sell_proof


class MoreFormatCopyTests(listings.EveryFormatCopyTests):
    KINDS = part(sell_proof.FORMAT_ORDER, 2, 'cxad_listings')


if __name__ == '__main__':
    unittest.main()
