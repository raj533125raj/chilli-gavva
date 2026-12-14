"""Lead fix (push132): a Gumroad sale with no price field must still count as a real sale."""
import sqlite3
import unittest

import sale_sources


class SaleWithoutPrice(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(':memory:')

    def tearDown(self):
        self.conn.close()

    def real(self, sale, sid='s1'):
        return sale_sources.record(self.conn, sid, 1, sale)[1]

    def test_missing_price_counts(self):
        self.assertEqual(self.real({'id': 's1', 'product_id': 'p'}), 1)

    def test_paid_price_counts(self):
        self.assertEqual(self.real({'price': int('5' + '00')}), 1)

    def test_zero_price_test_and_unpaid_do_not_count(self):
        self.assertEqual(self.real({'price': 0}, 'a'), 0)
        self.assertEqual(self.real({'test': True}, 'b'), 0)
        self.assertEqual(self.real({'paid': False}, 'c'), 0)
        self.assertEqual(self.real({'is_gift_receiver_purchase': True}, 'd'), 0)

    def test_odd_price_type_does_not_count(self):
        self.assertEqual(self.real({'price': '5.00'}, 'e'), 0)


if __name__ == '__main__':
    unittest.main()
