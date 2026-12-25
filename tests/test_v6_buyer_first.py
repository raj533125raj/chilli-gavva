"""V6-F-2 (part of the lead's patch): what a buyer stumbles over is repaired first."""
import unittest
from unittest import mock

import listing_repairs


class BuyerFirst(unittest.TestCase):
    def test_the_buyers_problem_comes_first_and_the_rest_keeps_its_order(self):
        rows = [{'id': n} for n in 'abcd']
        with mock.patch('live_check.wanted', return_value=['c']):
            self.assertEqual([r['id'] for r in listing_repairs.buyer_first(rows)], list('cabd'))
        with mock.patch('live_check.wanted', side_effect=OSError):
            self.assertEqual(listing_repairs.buyer_first(rows), rows)


if __name__ == '__main__':
    unittest.main()
