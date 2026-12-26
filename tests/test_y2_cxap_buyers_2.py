"""Y2-LIST: part 2 of 3 of the formats of tests/test_cxap_buyers.py (see tests/shared_out.py)."""
import unittest

from tests import test_cxap_buyers as buyers
from tests.shared_out import part
from tools import sell_proof


class MoreFormatBuyerTests(buyers.EveryFormatBuyerTests):
    KINDS = part(sell_proof.FORMAT_ORDER, 1, 'cxap_buyers')


if __name__ == '__main__':
    unittest.main()
