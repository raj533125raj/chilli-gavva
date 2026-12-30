"""Y2-LIST: part 4 of 4 of the formats of tests/test_cxz_samples.py (see tests/shared_out.py)."""
import unittest

from tests import test_cxz_samples as samples
from tests.shared_out import part


class MoreFormats(samples.FormatSamples):
    KINDS = part(samples.sell_proof.FORMAT_ORDER, 3, 'cxz_samples')


if __name__ == '__main__':
    unittest.main()
