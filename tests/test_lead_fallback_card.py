"""Lead 22 Dec (#2186): the card still works when last_green restored older code without owner_setup.py."""
import datetime as dt
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

import guardrails
import message_diet


class FallbackCard(unittest.TestCase):
    def test_card_without_owner_setup(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = str(Path(tmp) / 'robot.db')
            guardrails.connect(db).close()
            monday = dt.datetime(2026, 12, 21, 14, 30, tzinfo=dt.timezone.utc)
            for kind, now in (('morning', monday), ('evening', monday), ('evening', monday + dt.timedelta(days=6))):
                with mock.patch.dict(sys.modules, {'owner_setup': None, 'make_next': None}):
                    text = message_diet.card(kind, db, now)
                self.assertNotIn('/setup', text)
                self.assertIn('Next:', text)


if __name__ == '__main__':
    unittest.main()
