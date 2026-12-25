#!/usr/bin/env python3
"""All tables of the robot's database: how big, who writes, who reads (Y1-E-1). Names and numbers only, never the content.

  python3 tools/memory_tables.py [--db agent_data.db] [--table docs/Y1-TABLES.md]

Without --db only the code is read (rows and MB stay empty). Reads only.
"""
import argparse
import ast
import datetime as dt
from pathlib import Path
import re
import sqlite3
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import memory_small                              # noqa: E402

MADE = re.compile(r'CREATE\s+(?:VIRTUAL\s+)?TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?["`\[]?(\w+)', re.I)
WRITES = re.compile(r'(?:INSERT\s+(?:OR\s+\w+\s+)?INTO|REPLACE\s+INTO|UPDATE(?:\s+OR\s+\w+)?|DELETE\s+FROM)\s+["`\[]?(\w+)', re.I)
READS = re.compile(r'(?:\bFROM|\bJOIN)\s+["`\[]?(\w+)', re.I)
DELETES = re.compile(r'DELETE\s+FROM\s+["`\[]?(\w+)', re.I)


def code_files(root=ROOT):
    return sorted(p for folder in ('', 'tools', 'scripts') for p in (root / folder).glob('*.py')
                  if not p.name.startswith(('memory_growth', 'memory_plug', 'memory_seconds', 'memory_drill', 'memory_versions')))      # they make tables of their own


def strings(path):
    """Every text in the file, f-strings with {} where a value goes; comments and names do not count."""
    try:
        tree = ast.parse(path.read_text(errors='replace'))
    except SyntaxError:
        return []
    found, inside = [], set()
    for node in ast.walk(tree):
        if isinstance(node, ast.JoinedStr):
            inside.update(id(part) for part in node.values)
            found.append(''.join(part.value if isinstance(part, ast.Constant) else '{}' for part in node.values))
    return found + [node.value for node in ast.walk(tree) if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in inside]


def usage(root=ROOT):
    """{table: {'makes', 'writes', 'reads', 'deletes', 'named': files}}; `named`: the bare name stands in a text of the file,
    so a helper that builds its question from a name may use the table there."""
    tables, texts = {}, {path.relative_to(root).as_posix(): strings(path) for path in code_files(root)}
    for name, rows in texts.items():
        for text in rows:
            for table in MADE.findall(text):
                tables.setdefault(table, {key: set() for key in ('makes', 'writes', 'reads', 'deletes', 'named')})['makes'].add(name)
    bare = {table: re.compile(rf'\b{re.escape(table)}\b') for table in tables}
    for name, rows in texts.items():
        for text in rows:
            for key, pattern in (('writes', WRITES), ('deletes', DELETES)):
                for table in pattern.findall(text):
                    if table in tables:
                        tables[table][key].add(name)
            for table in READS.findall(re.sub(r'DELETE\s+FROM', 'DELETE', text, flags=re.I)):
                if table in tables:
                    tables[table]['reads'].add(name)
            if len(text) < 80 and not re.search(r'\b(?:CREATE|INSERT|SELECT|UPDATE|DELETE|DROP|ALTER)\b', text, re.I):
                for table in tables:
                    if table in text and bare[table].search(text):
                        tables[table]['named'].add(name)
    return tables


def sizes(path):
    """{table: (rows, bytes or None)}; the bytes of a table count its indexes too."""
    conn = sqlite3.connect(Path(path).resolve().as_uri() + '?mode=ro', uri=True)
    try:
        names = [row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
        try:
            of = dict(conn.execute("SELECT m.tbl_name, SUM(s.pgsize) FROM dbstat s JOIN sqlite_master m ON m.name = s.name GROUP BY m.tbl_name"))
        except sqlite3.Error:
            of = {}
        return {name: (conn.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0], of.get(name)) for name in names}
    finally:
        conn.close()


def unread(tables):
    """Tables that some code writes and no code reads, not even through a helper that knows the name."""
    return sorted(name for name, use in tables.items() if not use['reads'] and not use['named'] - use['makes'] - use['writes'])


def page(tables, found, source):
    lines = ['# All tables of the database', '', f'Made {dt.date.today().isoformat()} by tools/memory_tables.py. {source}', '',
             f'{len(tables)} tables in the code. "Names only": a helper that builds its question from the name.', '',
             '| Table | Rows | KB | Made in | Written by | Read by | Rows are removed by | Limit in memory_small.py |', '|---|---|---|---|---|---|---|---|']
    limits = {}
    for table, _day, days, _more, change in memory_small.RULES:
        limits.setdefault(table, []).append(f"{days} days: {'row goes' if change is None else 'text shorter'}")
    limits.update(dict.fromkeys(memory_small.NEVER, ['stays for ever']))

    def some(files):
        rows = sorted(files)
        return ', '.join(rows[:3]) + (f' +{len(rows) - 3}' if len(rows) > 3 else '')
    order = sorted(tables, key=lambda name: (-(found.get(name, (0, 0))[1] or 0), name))
    for name in order:
        rows, size = found.get(name, ('', None))
        use = tables[name]
        only = use['named'] - use['makes'] - use['writes'] - use['reads']
        lines.append(f"| {name} | {rows} | {round(size / 1024) if size else ''} | {some(use['makes'])} | {some(use['writes'])} | "
                     f"{some(use['reads']) or ('names only: ' + some(only) if only else '**nobody**')} | {some(use['deletes']) or '—'} | {'; '.join(limits.get(name, ['none']))} |")
    return '\n'.join(lines) + '\n'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--db', type=Path)
    parser.add_argument('--source', default='')
    parser.add_argument('--table', type=Path)
    args = parser.parse_args(argv)
    tables, found = usage(), sizes(args.db) if args.db else {}
    if args.table:
        old = args.table.read_text() if args.table.exists() else ''
        mark = '\n## Rules'
        args.table.write_text(page(tables, found, args.source) + (mark + old.split(mark, 1)[1] if mark in old else ''))
    print(f"{len(tables)} tables; never read: {', '.join(unread(tables)) or 'none'}")
    print('biggest: ' + ', '.join(f'{name} {rows} rows {round((size or 0) / 1024)} KB' for name, (rows, size) in
                                  sorted(found.items(), key=lambda item: -(item[1][1] or 0))[:22]))
    grow = sorted(name for name, use in tables.items() if use['writes'] and not use['deletes'])
    print(f'tables whose rows are never removed: {len(grow)}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
