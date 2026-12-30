#!/usr/bin/env python3
"""The slowest database questions of the robot (Y1 list): every SELECT text in the code that needs no value, timed on one database.

  python3 tools/memory_slow.py --db day.db [--top 20]

Only questions without placeholders can be asked from outside; each is asked five times and the best time counts. "scan": the
whole table is read, so it gets slower as the table grows. The file is only read.
"""
import argparse
import contextlib
from pathlib import Path
import re
import sqlite3
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import memory_tables                  # noqa: E402


def questions(root=ROOT):
    """{question: files}"""
    found = {}
    for path in sorted(root.glob('*.py')):
        for text in memory_tables.strings(path):
            words = ' '.join(text.split())
            if re.match(r'SELECT\b.*\bFROM\b', words, re.I) and '?' not in words and '{' not in words and ':' not in words:
                found.setdefault(words, set()).add(path.name)
    return found


def timed(path, asked):
    """[(milliseconds, rows, scan?, question, files)], slowest first."""
    answer = []
    with contextlib.closing(sqlite3.connect(Path(path).resolve().as_uri() + '?mode=ro', uri=True)) as conn:
        for question, files in asked.items():
            try:
                best = None
                for _ in range(5):
                    start = time.perf_counter()
                    rows = len(conn.execute(question).fetchall())
                    best = min(best or 9e9, time.perf_counter() - start)
                plan = ' '.join(r[3] for r in conn.execute('EXPLAIN QUERY PLAN ' + question))
                answer.append((best * 1000, rows, bool(re.search(r'\bSCAN (?!.*USING)', plan)), question, sorted(files)))
            except sqlite3.Error:
                continue                        # a piece of a longer question, or a table that is not there yet
    return sorted(answer, reverse=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--db', type=Path, required=True)
    parser.add_argument('--top', type=int, default=20)
    args = parser.parse_args(argv)
    rows = timed(args.db, questions())
    print(f'{len(rows)} questions asked, {sum(r[0] for r in rows):.0f} ms together')
    for ms, count, scan, question, files in rows[:args.top]:
        print(f"{ms:8.2f} ms {count:6} rows {'scan ' if scan else '     '}{', '.join(files)[:40]}: {question[:150]}")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
