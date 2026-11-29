"""58 approved rows and ten real packs survive normal and test-timeout days."""
import unittest
import mockups
from tools.sell_rehearsal import rehearse


@unittest.skipUnless(mockups.available(),'Pillow and Poppler required for actual buyer packs')
class LiveSellingDay(unittest.TestCase):
    def verify_day(self, timeout):
        result=rehearse(live_shape=True,test_timeout=timeout)
        self.assertEqual((result['approved'],result['old_packs'],result['new_built']),(58,10,2))
        self.assertEqual(result['paid_listings'],2)
        self.assertGreaterEqual(result['day_one_free_samples'],1)
        self.assertEqual(result['free_listings'],2)
        self.assertEqual(result['channel_posts'],4)
        self.assertEqual(result['sales'],1)
        self.assertEqual(result['fallback'],'fallback' if timeout else 'current')
        self.assertEqual(result['stale_replay_messages'],0)
        self.assertTrue(result['restored'])
        self.assertLessEqual(result['evening_lines'],5)

    def test_normal_saved_day_with_real_schema_and_public_channel(self):
        self.verify_day(False)

    def test_timeout_saved_day_with_real_schema_and_public_channel(self):
        self.verify_day(True)


if __name__=='__main__':unittest.main()
