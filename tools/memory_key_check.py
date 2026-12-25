#!/usr/bin/env python3
"""Does the key in this Mac's Keychain open the newest copy? (Y1-F-3) The key is never shown, written or sent.

  python3 tools/memory_key_check.py [--home ~/ChilliBackup]

The Keychain item: service "chilli-gavva", account "DB_KEY". See docs/Y1-KEY-TENGLISH.md.
"""
import argparse
import json
from pathlib import Path
import sqlite3
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import state_store as store                      # noqa: E402
from scripts import db_crypt                     # noqa: E402
from tools import memory_copy                    # noqa: E402
from tools.plan_b import keychain                # noqa: E402


def check(home, key=keychain):
    """(good, words for the owner). The opened database lives in a private temp folder for a moment only."""
    here = memory_copy.copies(home)
    if not here:
        return False, 'Mac lo copy ledu. Mundu copy box run cheyandi.'
    folder, value = here[-1], key('DB_KEY')
    if not value:
        return False, 'Keychain lo DB_KEY ledu. docs/Y1-KEY-TENGLISH.md lo line 3 nunchi cheyandi.'
    if memory_copy.whole(folder):
        return False, 'Mac lo unna copy damage ayindi. Copy box malli run cheyandi.'
    day = json.loads((folder / 'copy.json').read_text())['saved'][:10]
    with tempfile.TemporaryDirectory(prefix='key-check-') as temp:
        opened = Path(temp) / 'opened.db'
        try:
            db_crypt.decrypt(str(folder / store.DATABASE), str(opened), environ={'DB_KEY': value})
            conn = sqlite3.connect(opened)
            try:
                good = conn.execute('PRAGMA integrity_check').fetchall() == [('ok',)]
                tables = conn.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table'").fetchone()[0]
            finally:
                conn.close()
        except (db_crypt.CryptError, sqlite3.Error):
            return False, f'Ee key tho {day} copy open avvaledu. Key tappu: GitHub lo unna adhe key kavali.'
    return (True, f'Key correct ✅ {day} copy open ayindi ({tables} tables).') if good else (False, 'Copy open ayindi kani lopala damage undi.')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--home', default=memory_copy.HOME)
    good, words = check(parser.parse_args(argv).home)
    print(words)
    return int(not good)


if __name__ == '__main__':
    raise SystemExit(main())
