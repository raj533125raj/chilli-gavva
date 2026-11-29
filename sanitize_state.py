"""Repair stored text with the shared scrubber before the secret guard/encryption. No values logged."""
import json
from pathlib import Path
import sqlite3
import tempfile
import os
import subprocess

import secret_guard
from atomic_state import writer, write_bytes


def _identifier(name):
    return '"' + name.replace('"', '""') + '"'


def sanitize_database(path):
    if not Path(path).exists():
        return 0
    changed = 0
    with sqlite3.connect(path) as conn:
        tables = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchall()
        for (table,) in tables:
            columns = [r[1] for r in conn.execute(f"PRAGMA table_info({_identifier(table)})")]
            # All application tables have rowids; do not alter primary keys or row counts.
            for row in conn.execute(f"SELECT rowid, * FROM {_identifier(table)}").fetchall():
                fields = []
                values = []
                for column, value in zip(columns, row[1:]):
                    if isinstance(value, str):
                        clean = secret_guard.scrub_stored_text(value)
                        if clean != value:
                            fields.append(_identifier(column) + ' = ?')
                            values.append(clean)
                if fields:
                    conn.execute(f"UPDATE {_identifier(table)} SET {', '.join(fields)} WHERE rowid = ?",
                                 values + [row[0]])
                    changed += 1
    if changed:
        # Remove old secret-bearing text from SQLite's freed pages, too.
        with sqlite3.connect(path) as conn:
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
