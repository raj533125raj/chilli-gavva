#!/usr/bin/env python3
"""What changed between two saves of the robot's memory: tables and row numbers, never the content (Y1 list).

  python3 tools/memory_diff.py old.db new.db              which rows are new, gone or changed
  python3 tools/memory_diff.py --then old.db              what the robot knew at the time of this copy, in numbers

Both files are plain databases; tools/memory_back.py --date brings one back from an old save. They are only read.
"""
import argparse
import contextlib
import hashlib
from pathlib import Path
import sqlite3


def _open(path):
    return contextlib.closing(sqlite3.connect(Path(path).resolve().as_uri() + '?mode=ro', uri=True))


def tables(conn):
    return sorted(n for (n,) in conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"))


def rows(conn, table):
    """{row number: check sum of the row}. Columns are named, so a new empty column alone is no change."""
    names = [r[1] for r in conn.execute(f'PRAGMA table_info("{table}")')]
    order = sorted(names)
    pick = ', '.join(f'"{n}"' for n in order)
    # A table without row numbers is compared by its content alone.
    try:
        found = conn.execute(f'SELECT rowid, {pick} FROM "{table}"')
    except sqlite3.OperationalError:
        found = ((None, *row) for row in conn.execute(f'SELECT {pick} FROM "{table}"'))
    answer = {}
    for number, *values in found:
        mark = hashlib.sha256(repr([(n, v) for n, v in zip(order, values) if v is not None]).encode()).hexdigest()
        answer[mark if number is None else number] = mark
    return answer


def compare(old, new):
    """{table: {'new': [...], 'gone': [...], 'changed': [...]}} for tables that differ; a whole table that came or went too."""
    found = {}
    with _open(old) as a, _open(new) as b:
        before, after = tables(a), tables(b)
        for table in sorted({*before, *after}):
            x = rows(a, table) if table in before else {}
            y = rows(b, table) if table in after else {}
            change = {'new': [n for n in y if n not in x], 'gone': [n for n in x if n not in y], 'changed': [n for n in y if n in x and x[n] != y[n]]}
            if any(change.values()) or (table in before) != (table in after):
                found[table] = change
    return found


def short(numbers, most=8):
    """1-5, 9, 12 …; a check sum (table without row numbers) is only counted."""
    if not numbers or not isinstance(numbers[0], int):
        return f'{len(numbers)} rows'
    groups = []
    for number in sorted(numbers):
        if groups and number == groups[-1][1] + 1:
            groups[-1][1] = number
        else:
            groups.append([number, number])
    parts = [str(a) if a == b else f'{a}-{b}' for a, b in groups]
    return f'{len(numbers)} rows: ' + ', '.join(parts[:most]) + (' …' if len(parts) > most else '')


KNOWN = (('approvals', "SELECT status, COUNT(*) FROM approvals GROUP BY status"), ('products built', "SELECT status, COUNT(*) FROM product_builds GROUP BY status"),
         ('deliveries', "SELECT status, COUNT(*) FROM product_deliveries GROUP BY status"), ('ideas', "SELECT status, COUNT(*) FROM niche_topics GROUP BY status"),
         ('tasks', "SELECT status, COUNT(*) FROM tasks GROUP BY status"), ('newest finished task', "SELECT substr(MAX(finished_ts),1,16) FROM tasks"),
         ('newest approval', "SELECT MAX(id), substr(MAX(ts),1,16) FROM approvals"))


def then(path):
    """[(what, numbers)]: counts and times only. A table that did not exist yet is left out."""
    answer = []
    with _open(path) as conn:
        for name, question in KNOWN:
            with contextlib.suppress(sqlite3.OperationalError):
                answer.append((name, ', '.join(' '.join(str(v) for v in row if v is not None) for row in conn.execute(question)) or 'none'))
    return answer


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('files', nargs='*', type=Path)
    parser.add_argument('--then', type=Path)
    args = parser.parse_args(argv)
    if args.then:
        for name, numbers in then(args.then):
            print(f'{name}: {numbers}')
        return 0
    if len(args.files) != 2:
        parser.error('two databases, or --then with one')
    found = compare(*args.files)
    for table, change in found.items():
        print(f'{table}: ' + ('; '.join(f'{kind} {short(numbers)}' for kind, numbers in change.items() if numbers) or 'the empty table came or went'))
    print(f'{len(found)} tables differ.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
