"""Y2-LIST: part 3 of 3 of the formats of tests/test_cxn_builder_listings.py (see tests/shared_out.py)."""
import unittest

from tests import test_cxn_builder_listings as listings
from tests.shared_out import part


class MoreFormatListings(listings.EveryFormatListing):
    KINDS = part(listings.sell_proof.FORMAT_ORDER, 2, 'cxn_builder_listings')


if __name__ == '__main__':
    unittest.main()
