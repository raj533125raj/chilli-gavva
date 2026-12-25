"""V6: the tool with the random shop answers sees a crash, a leak and a second product."""
import random
import unittest

import gumroad_api
from tools import shop_answers


class ShopTool(unittest.TestCase):
    def find(self, call, tries=300):
        rng = random.Random(1)
        return {problem for _kinds, problem in (shop_answers.once(call, rng) for _ in range(tries)) if problem}

    def test_a_crash_and_a_leak_are_seen(self):
        def crash(client):
            raise KeyError('x')

        def leak(client):
            raise gumroad_api.APIError('key ' + shop_answers.HIDDEN)
        self.assertEqual(self.find(crash, 3), {'not a clean stop: KeyError'})
        self.assertEqual(self.find(leak, 3), {'the error shows the key or the text of the answer'})

    def test_a_second_product_after_a_stumble_is_seen(self):
        self.assertIn('sent again although the first one may have worked', self.find(lambda c: c._request('POST', '/products', {})))

    def test_an_honest_no_is_fine(self):
        def no(client):
            raise gumroad_api.APIError('no')
        self.assertEqual(self.find(no, 3), set())


if __name__ == '__main__':
    unittest.main()
