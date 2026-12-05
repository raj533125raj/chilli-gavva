"""Lead fix push128: Save state crashed with UNIQUE(day,hash) after sanitize_state scrubbed message ledger digests (rehearsal 5 Dec)."""
import hashlib
import os
import sqlite3
import tempfile
import unittest
from unittest import mock

import sanitize_state
import secret_guard


class SanitizeNeverBreaksUniqueRows(unittest.TestCase):
    def test_scrubbed_duplicate_is_kept_not_crash(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = os.path.join(tmp, 'a.db')
            raw = 'card-a1b2'
            fake = lambda value: value.replace('1', '[x]')     # stands in for a scrubber that masks part of a value
            with sqlite3.connect(db) as conn:
                conn.execute('CREATE TABLE message_events(day TEXT, note TEXT, text TEXT, PRIMARY KEY(day,note))')
                conn.execute('INSERT INTO message_events VALUES(?,?,?)', ('2026-12-05', fake(raw), 'x'))
                conn.execute('INSERT INTO message_events VALUES(?,?,?)', ('2026-12-05', raw, 'x'))
            with mock.patch.object(secret_guard, 'scrub_stored_text', fake):
                sanitize_state.sanitize_database(db)          # must not raise
            with sqlite3.connect(db) as conn:
                self.assertEqual(conn.execute('SELECT COUNT(*) FROM message_events').fetchone()[0], 2)

    def test_digest_columns_are_left_alone(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = os.path.join(tmp, 'b.db')
            digests = [hashlib.sha256(str(i).encode()).hexdigest() for i in range(300)]
            with sqlite3.connect(db) as conn:
                conn.execute('CREATE TABLE message_sends(day TEXT, hash TEXT, kind TEXT, PRIMARY KEY(day,hash))')
                conn.executemany('INSERT INTO message_sends VALUES(?,?,?)', [('2026-12-05', d, 'urgent') for d in digests])
            with mock.patch.object(secret_guard, 'scrub_stored_text', lambda v: v.replace('1', '[x]')):
                sanitize_state.sanitize_database(db)
            with sqlite3.connect(db) as conn:
                self.assertEqual(sorted(r[0] for r in conn.execute('SELECT hash FROM message_sends')), sorted(digests))


if __name__ == '__main__':
    unittest.main()
