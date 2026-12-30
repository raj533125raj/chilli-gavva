"""V6-J-1: the database can be squeezed before it is encrypted. Small since push142 (state_store.DATABASE_MODE); both forms are always readable."""
from pathlib import Path
import os
import sqlite3
import tempfile
import unittest

from scripts import db_crypt

KEY = {"DB_KEY": "made-up-test-key"}


class Squeeze(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.plain, self.saved, self.back = (str(self.home / name) for name in ("a.db", "a.enc", "b.db"))
        with sqlite3.connect(self.plain) as conn:
            conn.execute("CREATE TABLE notes(text)")
            conn.executemany("INSERT INTO notes VALUES(?)", [(f"calm line {number}",) for number in range(5000)])
        conn.close()

    def test_both_forms_and_the_same_bytes_come_back(self):
        sizes = []
        for extra in ({"DATABASE_MODE": "git"}, {"DB_SQUEEZE": "1"}):
            db_crypt.encrypt(self.plain, self.saved, environ=dict(KEY, **extra))
            sizes.append(os.path.getsize(self.saved))
            db_crypt.decrypt(self.saved, self.back, environ=KEY)          # the reader needs no switch
            self.assertEqual(Path(self.back).read_bytes(), Path(self.plain).read_bytes())
        self.assertGreater(sizes[0], os.path.getsize(self.plain))
        self.assertLess(sizes[1] * 2, sizes[0])
        self.assertEqual(sorted(os.listdir(self.home)), ["a.db", "a.enc", "b.db"])      # no plain copy is left behind

    def test_a_cut_file_or_a_wrong_key_never_replaces_the_database(self):
        db_crypt.encrypt(self.plain, self.saved, environ=dict(KEY, DB_SQUEEZE="1"))
        Path(self.back).write_bytes(b"the good one")
        with self.assertRaises(db_crypt.CryptError):
            db_crypt.decrypt(self.saved, self.back, environ={"DB_KEY": "another-test-key"})
        data = Path(self.saved).read_bytes()
        Path(self.saved).write_bytes(data[:len(data) // 32 * 16])
        with self.assertRaises(db_crypt.CryptError):
            db_crypt.decrypt(self.saved, self.back, environ=KEY)
        self.assertEqual(Path(self.back).read_bytes(), b"the good one")
        self.assertEqual(sorted(os.listdir(self.home)), ["a.db", "a.enc", "b.db"])


if __name__ == "__main__":
    unittest.main()
