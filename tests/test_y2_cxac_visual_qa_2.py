"""Y2-B: part 2 of 2 of tests/test_cxac_visual_qa.py (see tests/shared_out.py)."""
import unittest

from tests import test_cxac_visual_qa as visual
from tests.shared_out import part


class MoreFormatsVisualTests(visual.AllFormatsVisualTests):
    KINDS = part(visual.LOOKED_AT, 1, 'cxac_visual_qa')


if __name__ == '__main__':
    unittest.main()
