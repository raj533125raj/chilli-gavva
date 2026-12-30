"""Y2-B: the selling day with the robot's real number of drafts and packs, buyer-ready switch ON (was in test_x26_buyer_switch)."""
import unittest

import test_cache
from tests.test_x26_buyer_switch import play_day


def setUpModule():
    unittest.enterModuleContext(test_cache.small_site())     # the website is built here, its free pages are not the question


class LiveDays(unittest.TestCase):
    def test_live_day_and_the_same_day_after_a_test_timeout_keep_paid_and_free_listings(self):
        normal = play_day(True, False)
        after_timeout = play_day(True, True, played=normal)     # proves that it is the same day, else it fails
        for result in (normal, after_timeout):
            self.assertEqual(result['paid_listings'], 2)
            self.assertEqual(result['free_listings'], 2)
        self.assertEqual(after_timeout['fallback'], 'fallback')


if __name__ == '__main__':
    unittest.main()
