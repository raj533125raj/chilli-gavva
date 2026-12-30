"""Y2-B: part 3 of 3 of tests/test_ccb1_theme_images.py (see tests/shared_out.py)."""
import unittest

from tests import test_ccb1_theme_images as themes
from tests.shared_out import part

setUpModule, tearDownModule = themes.setUpModule, themes.tearDownModule
KINDS = part(themes.ALL_KINDS, 2, 'ccb1_theme_images')


@unittest.skipUnless(themes.READY, 'needs Pillow and pdftoppm')
class MoreProductTypeTests(themes.TypeChecks, unittest.TestCase):
    """The same five checks for each type of this part."""


themes.attach(MoreProductTypeTests, KINDS)

if __name__ == '__main__':
    unittest.main()
