from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import secret_guard


class SecretValues(unittest.TestCase):
    def test_new_secret_names_are_checked_in_memory_without_printing_values(self):
        for name in ('GUMROAD_ACCESS_TOKEN','PINTEREST_ACCESS_TOKEN','PINTEREST_BOARD_ID'):
            self.assertIn(name,secret_guard.SECRET_ENV)
            value='private-'+name.lower().replace('_','-')
            with patch.dict('os.environ',{name:value}):
                findings=secret_guard.scan_text('Private field: '+value)
                self.assertTrue(findings,name)
                self.assertNotIn(value,str(findings))
                self.assertNotIn(value,secret_guard.scrub_text(value))
