"""Y2-B: part 3 of 7 of tests/test_cxw_product_integration.py (see tests/shared_out.py)."""
import unittest

from tests import test_cxw_product_integration as product
from tests.shared_out import part


@unittest.skipUnless(product.Image is not None, 'Pillow required')
class MoreFormats(product.EveryFormat, unittest.TestCase):
    KINDS = part(product.sell_proof.FORMAT_ORDER, 2, 'cxw_product_integration')


if __name__ == '__main__':
    unittest.main()
