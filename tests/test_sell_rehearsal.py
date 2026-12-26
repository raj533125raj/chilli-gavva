import unittest
import mockups
from tools import sell_rehearsal
import test_cache


def setUpModule():
    unittest.enterModuleContext(test_cache.small_site())     # the website is built here, its free pages are not the question


class SellJourney(unittest.TestCase):
    @unittest.skipUnless(mockups.available(),'Pillow and Poppler required')
    def test_real_files_apis_and_committed_encrypted_restore(self):
        result=sell_rehearsal.rehearse()
        self.assertEqual((result['paid_listings'],result['free_listings'],result['sales']),(2,2,1))
        self.assertGreater(result['pins'],0)
        self.assertTrue(result['restored'])
        self.assertEqual(len(result['encrypted_saved_sha']),40)
        self.assertLessEqual(result['evening_lines'],5)


if __name__=='__main__':unittest.main()
