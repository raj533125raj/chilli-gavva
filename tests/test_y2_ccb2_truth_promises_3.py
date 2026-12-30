"""Y2-B: part 3 of 3 of tests/test_ccb2_truth_promises.py (see tests/shared_out.py)."""
import glob
import json
import os
import unittest

from tests import test_ccb2_truth_promises as promises
from tests.shared_out import part

setUpModule, tearDownModule = promises.setUpModule, promises.tearDownModule


class MoreTypes(promises.EveryType, unittest.TestCase):
    KINDS = part(promises.kinds.ALL_KINDS, 2, 'ccb2_truth_promises')


class BibleSpecs(unittest.TestCase):
    def test_every_bible_spec_stays_ready(self):
        out = os.path.join(promises._TMP, "bible")
        os.makedirs(out, exist_ok=True)
        for index, path in enumerate(sorted(glob.glob(os.path.join(promises.ROOT, "specs", "bible", "*.json")))):
            with self.subTest(spec=os.path.basename(path)):
                with open(path, encoding="utf-8") as handle:
                    spec = json.load(handle)
                folder = os.path.join(out, promises.pb.build_product(spec, 300 + index, out))
                verdict = promises.check(folder)
                self.assertEqual(verdict["verdict"], "ready", verdict["problems"])


if __name__ == '__main__':
    unittest.main()
