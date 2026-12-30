"""The list: what changed between two saves, and what the robot knew then. Numbers only."""
import contextlib
import io
from pathlib import Path
import shutil
import sqlite3
import tempfile
import unittest

from tools import memory_diff as diff


class Diff(unittest.TestCase):
    def test_tables_and_row_numbers_never_the_content(self):
        with tempfile.TemporaryDirectory() as folder:
            old, new = Path(folder) / 'old.db', Path(folder) / 'new.db'
            with contextlib.closing(sqlite3.connect(old)) as conn, conn:
                conn.executescript("CREATE TABLE approvals (id INTEGER PRIMARY KEY, ts, status, title); CREATE TABLE same (a); INSERT INTO same VALUES (1);"
                                   "CREATE TABLE gone_table (a); CREATE TABLE bare (k TEXT PRIMARY KEY, v) WITHOUT ROWID; INSERT INTO bare VALUES ('k', 1);")
                conn.executemany('INSERT INTO approvals VALUES (?,?,?,?)', [(n, '2026-11-03T10:00:00', 'approved', 'private words') for n in range(1, 6)])
            shutil.copyfile(old, new)
            with contextlib.closing(sqlite3.connect(new)) as conn, conn:
                conn.executescript("DROP TABLE gone_table; ALTER TABLE same ADD COLUMN b; UPDATE approvals SET status='rejected' WHERE id=2; DELETE FROM approvals WHERE id=4;"
                                   "INSERT INTO approvals VALUES (6,'','x','private'),(7,'','x','private'),(9,'','x','private'); UPDATE bare SET v=2;")
            found = diff.compare(old, new)
            self.assertEqual(found['approvals'], {'new': [6, 7, 9], 'gone': [4], 'changed': [2]})
            self.assertEqual(set(found), {'approvals', 'bare', 'gone_table'})
            self.assertEqual(diff.short([6, 7, 9]), '3 rows: 6-7, 9')
            self.assertEqual(diff.short(list(range(1, 40, 2))), '20 rows: 1, 3, 5, 7, 9, 11, 13, 15 …')
            with contextlib.redirect_stdout(io.StringIO()) as said:
                diff.main([str(old), str(new)])
                diff.main(['--then', str(old)])
            self.assertIn('approvals: approved 5', said.getvalue())
            self.assertIn('newest approval: 5 2026-11-03T10:00', said.getvalue())
            self.assertNotIn('private', said.getvalue())
            self.assertEqual(diff.compare(old, old), {})


if __name__ == '__main__':
    unittest.main()
