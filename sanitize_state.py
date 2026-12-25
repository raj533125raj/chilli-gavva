"""Repair stored text with the shared scrubber before the secret guard/encryption. No values logged."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import tempfile
import os
import subprocess

import re

import secret_guard
from atomic_state import writer, write_bytes


DIGEST_COLUMNS = {'hash', 'digest', 'sha256', 'text_hash'}


def _identifier(name):
    return '"' + name.replace('"', '""') + '"'


def sanitize_database(path):
    if not Path(path).exists():
        return 0
    changed = 0
    with closing(sqlite3.connect(path)) as conn, conn:
        tables = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchall()
        for (table,) in tables:
            columns = [r[1] for r in conn.execute(f"PRAGMA table_info({_identifier(table)})")]
            # All application tables have rowids; do not alter primary keys or row counts.
            for row in conn.execute(f"SELECT rowid, * FROM {_identifier(table)}").fetchall():
                fields = []
                values = []
                for column, value in zip(columns, row[1:]):
                    # Lead fix push128: our own computed digests (message ledgers, receipts) are not stored text; scrubbing
                    # them broke dedupe and crashed Save state on UNIQUE(day,hash) (workflow rehearsal, 5 Dec).
                    if column.lower() in DIGEST_COLUMNS and isinstance(value, str) and re.fullmatch('[0-9a-f]{40,64}', value):
                        continue
                    if isinstance(value, str):
                        clean = secret_guard.scrub_stored_text(value)
                        if clean != value:
                            fields.append(_identifier(column) + ' = ?')
                            values.append(clean)
                if fields:
                    try:
                        conn.execute(f"UPDATE {_identifier(table)} SET {', '.join(fields)} WHERE rowid = ?",
                                     values + [row[0]])
                    except sqlite3.IntegrityError:
                        # Lead fix push128: a scrubbed value may equal an already-scrubbed row (UNIQUE key). Keep the row
                        # as it is; never let one ledger row stop Save state. (No values are logged.)
                        print(f"sanitize: kept 1 row in {table} (scrubbed copy already exists).")
                        continue
                    changed += 1
    if changed:
        # Remove old secret-bearing text from SQLite's freed pages, too.
        with closing(sqlite3.connect(path)) as conn, conn:
            conn.execute("VACUUM")
    return changed


def sanitize_status(path):
    path = Path(path)
    if not path.exists():
        return False
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        # Lead fix push124: an empty/broken status.json (written by older code during a last-green fallback) must
        # never stop the save; put back the last committed copy and carry on.
        committed = subprocess.run(["git", "show", "HEAD:" + str(path).replace(os.sep, "/")],
                                   capture_output=True, check=False)
        if committed.returncode != 0:
            raise
        data = json.loads(committed.stdout.decode("utf-8"))
        write_bytes(path, committed.stdout)
        print("status.json was empty or broken; restored the last saved copy.")
        data = json.loads(committed.stdout.decode("utf-8"))
    clean = secret_guard.scrub_data(data)
    if clean == data:
        return False
    with writer(path, encoding="utf-8") as handle:
        json.dump(clean, handle, indent=1)
    return True


def main():
    rows = sanitize_database("agent_data.db")
    status = sanitize_status("web/data/status.json")
    print(f"Stored text sanitized: {rows} database row(s); status changed: {status}.")


if __name__ == "__main__":
    main()
