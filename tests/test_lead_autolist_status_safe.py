"""Lead fix push128: /autolist status answered "/autolist lo problem vachindi" (1 Dec 13:00) because one pack check crashed."""
import os
import tempfile
import unittest
from unittest import mock

import gumroad_autolist


class StatusNeverCrashes(unittest.TestCase):
    def test_bad_pack_check_still_gives_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = os.path.join(tmp, 'x.db')
            store = {'enabled': True, 'probe': {'ok': True, 'reason': 'Gumroad probe OK'}}
            with mock.patch.object(gumroad_autolist, 'get', side_effect=lambda k, d=None, db=None: store.get(k, d)), \
                 mock.patch.object(gumroad_autolist, 'available', side_effect=TypeError('bad pack')), \
                 mock.patch.object(gumroad_autolist, 'records', return_value={}), \
                 mock.patch.object(gumroad_autolist, 'listed_today', return_value=2):
                text = gumroad_autolist.status(db, os.path.join(tmp, 'products'))
        self.assertIn('Autolist: ON', text)
        self.assertIn('Robot list chesindi: 2', text)
        self.assertIn('malli chustundi', text)
        self.assertIn('Next: /autolist off', text)


if __name__ == '__main__':
    unittest.main()
