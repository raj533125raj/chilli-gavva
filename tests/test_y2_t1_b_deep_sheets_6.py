"""Y2-B: part 6 of 6 of the 54 proven drafts of tests/test_t1_b_deep_sheets.py (see tests/shared_out.py)."""
import unittest

from tests import test_t1_b_deep_sheets as deep
from tests.shared_out import part


class MoreDrafts(deep.EveryDraft, unittest.TestCase):
    KINDS = part(deep.SPECS, 5, 't1_b_deep_sheets')


if __name__ == '__main__':
    unittest.main()
