"""Y2-B: the odd half of the 20 seeded rounds of tests/test_ocd_plugins_fuzz.py."""
import unittest

from tests import test_ocd_plugins_fuzz as fuzz

setUpModule, tearDownModule = fuzz.setUpModule, fuzz.tearDownModule


class MoreRounds(fuzz.PluginFuzz, unittest.TestCase):
    """100 seeded inputs a round."""


fuzz.attach(MoreRounds, range(1, fuzz.METHOD_COUNT, 2))

if __name__ == '__main__':
    unittest.main()
