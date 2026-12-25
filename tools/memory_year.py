#!/usr/bin/env python3
"""One year of the database in a minute (Y1-E-2): the rows that one real simulated day added, 365 times, with and without the rules.

  python3 tools/memory_year.py --after day2.db [--before day1.db] [--days 365]

The two files are databases of tools/robot_day_sim.py (--keep); without --before everything in --after counts as one day.
Dates move on, numbers go up, and the words of every text are mixed anew each day, so that a year does not squeeze better than
real life. Reads the two files only; works in a temporary folder.
"""
import argparse
import contextlib
import datetime as dt
from pathlib import Path
import random
import re
import shutil
import sqlite3
import sys
import tempfile
import zlib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import memory_small                              # noqa: E402

DATE = re.compile(r'20\d\d-\d\d-\d\d')


def added(before, after):
    """{table: (columns, rows, name of the number column or None)} that the day added."""
    old = sqlite3.connect(Path(before).resolve().as_uri() + '?mode=ro', uri=True) if before else None
    found = {}
    with contextlib.closing(sqlite3.connect(Path(after).resolve().as_uri() + '?mode=ro', uri=True)) as conn:
        for (table,) in conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchall():
            info = conn.execute(f'PRAGMA table_info("{table}")').fetchall()
            keys = [r[1] for r in info if r[5]]
            count = lambda c: c.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]          # noqa: E731
            rows = conn.execute(f'SELECT * FROM "{table}" ORDER BY rowid').fetchall()
            if old and old.execute('SELECT 1 FROM sqlite_master WHERE name=?', (table,)).fetchone():
                rows = rows[count(old):]
            if rows:
                found[table] = ([r[1] for r in info], rows, keys[0] if len(keys) == 1 and 'INT' in next(r[2] for r in info if r[5]).upper() else None)
    if old:
        old.close()
    return found


def mixed(text, shift, dice):
    """The same letters in a new order; dates move on, JSON keeps its form and a hash stays one word."""
    if re.fullmatch(r'20\d\d-\d\d-\d\d.*', text) and len(text) < 40:
        return DATE.sub(lambda m: (dt.date.fromisoformat(m[0]) + dt.timedelta(days=shift)).isoformat(), text)
    if re.fullmatch('[0-9a-f]{12,}', text):
        return f'{dice.getrandbits(4 * len(text)):0{len(text)}x}'

    def part(found):
        words = found[0].split(' ')
        dice.shuffle(words)
        return ' '.join(words)
    head, tail = (text, '') if ', sold on ' not in text else text.split(', sold on ', 1)
    if tail:                                            # the fixed order to the writer: the same words every day
        return mixed(head, shift, dice) + ', sold on ' + tail
    return re.sub(r'[^"\\{}\[\]:,\n]{12,}', part, text)


def year(source, day, days, rules):
    """(MB open, MB saved, rows per table) after so many days."""
    dice = random.Random(1)
    with tempfile.TemporaryDirectory(prefix='memory-year-') as folder:
        path = Path(folder) / 'year.db'
        shutil.copyfile(source, path)
        start = dt.datetime(2027, 1, 1, 12, tzinfo=dt.timezone.utc)
        with contextlib.closing(sqlite3.connect(path, isolation_level=None)) as conn:
            conn.execute('PRAGMA synchronous=OFF')
            conn.execute('PRAGMA journal_mode=MEMORY')
            top = {t: conn.execute(f'SELECT COALESCE(MAX("{key}"),0) FROM "{t}"').fetchone()[0] for t, (_c, _r, key) in day.items() if key}
            step = max(top.values(), default=0) + 1
            base = (start.date() - dt.date(2026, 11, 16)).days
            for number in range(days):
                conn.execute('BEGIN')
                for table, (columns, rows, key) in day.items():
                    fresh = []
                    for row in rows:
                        values = []
                        for name, value in zip(columns, row):
                            if name in (key, 'approval_id', 'aid') and isinstance(value, int):
                                value += step * (number + 1)
                            elif isinstance(value, str):
                                dice.seed(f'{number} {value}')          # the same text twice on one day stays the same text
                                value = mixed(value, base + number, dice)
                            values.append(value)
                        fresh.append(values)
                    try:
                        conn.executemany(f'INSERT OR REPLACE INTO "{table}" VALUES ({",".join("?" * len(columns))})', fresh)
                    except sqlite3.IntegrityError:
                        pass                            # a table made for one single row: it cannot grow
                for table, column, keep in (('message_events', 'day', 8), ('promise_cycles', 'stamp', 30)):      # the robot's own cleaning
                    if table in day:
                        conn.execute(f'DELETE FROM {table} WHERE {column} < ?', ((start + dt.timedelta(days=number - keep)).strftime('%Y-%m-%d'),))
                if 'llm_reply_cache' in day:
                    conn.execute('DELETE FROM llm_reply_cache WHERE rowid NOT IN (SELECT rowid FROM llm_reply_cache ORDER BY rowid DESC LIMIT 100)')
                if rules:
                    memory_small.clean(conn, start + dt.timedelta(days=number), dry=False)
                conn.execute('COMMIT')
            if rules:
                conn.execute(f'PRAGMA page_size={memory_small.PAGE}')
            conn.execute('VACUUM')
            if conn.execute("SELECT 1 FROM sqlite_master WHERE name='memory_undo'").fetchone():
                print(f"   undo copies in it: {conn.execute('SELECT SUM(LENGTH(data)) FROM memory_undo').fetchone()[0] / 1e6:.1f} MB")
            of = dict(conn.execute('SELECT name, SUM(pgsize) FROM dbstat GROUP BY name ORDER BY 2 DESC LIMIT 8'))
        data = path.read_bytes()
        return len(data) / 1e6, len(zlib.compress(data, 9)) / 1e6, of


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--after', type=Path, required=True)
    parser.add_argument('--before', type=Path)
    parser.add_argument('--days', type=int, default=365)
    args = parser.parse_args(argv)
    day = added(args.before, args.after)
    print('one day adds: ' + ', '.join(f'{t} {len(r)}' for t, (_c, r, _k) in sorted(day.items(), key=lambda x: -len(x[1][1]))[:12]))
    for rules in (False, True):
        opened, saved, tables = year(args.after, day, args.days, rules)
        print(f"{args.days} days {'with' if rules else 'without'} the rules: {opened:.1f} MB open, {saved:.1f} MB saved; "
              + ', '.join(f'{t} {b / 1e6:.1f}' for t, b in tables.items()))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
