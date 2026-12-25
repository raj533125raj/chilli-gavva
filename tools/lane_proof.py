#!/usr/bin/env python3
"""Would the short lane have been enough? The last real changes, looked at again.

  python tools/lane_proof.py --times TIMES.json [--times MORE.json] [--count 40] [--head SHA] [--table docs/V6-LANES.md]

TIMES.json comes from tools/test_times.py: which files every test opened, and how long it worked. For every change:
- how many tests the lane has and how much work that is, against all tests;
- the author's own tests: a test file changed together with the code belongs to that change. The proof leaves out the rule
  "a changed test always runs", so the map alone has to find it. A test the map does not choose is a possible miss;
- the names: a test that imports a changed module by name but was not chosen is a possible miss too.
"""
import argparse
import ast
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import test_lanes as lanes  # noqa: E402


def git(*args, root=ROOT):
    return subprocess.run(['git', *args], cwd=root, check=True, capture_output=True, text=True, timeout=60).stdout


def load(paths):
    """(map, {test: seconds of work}) from one or more files of tools/test_times.py; rows without a record stay out."""
    tests, cost = {}, {}
    for path in paths:
        for row in json.loads(Path(path).read_text())['files']:
            if 'touched' in row:
                tests[row['module']], cost[row['module']] = row['touched'], row['cpu']
    return {'form': lanes.FORM, 'tests': tests}, cost


def imports(source):
    """Module names a test file names in its import lines, wherever they stand."""
    found = set()
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return found
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.update(alias.name.split('.')[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            found.add(node.module.split('.')[0])
    return found


def look(changes, record, cost, named):
    """One change: size of the lane and the tests it might miss."""
    tests = sorted(record['tests'])
    picked, why = lanes.lane(changes, record, tests)
    if picked is None:
        return {'lane': len(tests), 'work': sum(cost.values()), 'all': why, 'own': 0, 'missed': []}
    # The author's tests must be found by the map alone: hide the change of the test files themselves.
    code = [(letter, path) for letter, path in changes if not lanes.module_of(path)]
    alone = lanes.lane(code, record, tests)[0] or {}
    own = {lanes.module_of(path) for letter, path in changes if letter == 'M'} & set(tests) if code else set()
    modules = {Path(path).stem for letter, path in code if letter == 'M' and path.endswith('.py') and '/' not in path}
    missed = [(name, 'changed together with the code') for name in sorted(own - set(alone))]
    missed += [(name, 'imports ' + ', '.join(sorted(named[name] & modules))) for name in tests
               if name not in picked and named.get(name, set()) & modules]
    return {'lane': len(picked), 'work': sum(cost[name] for name in picked), 'all': '', 'own': len(own), 'missed': missed}


def table(rows, total, count):
    short = [row for row in rows if not row['all']]
    lines = ['# Would the short lane have been enough?', '',
             f'The last {len(rows)} real changes, against a map of {count} test files ({total / 60:.0f} minutes of work).', '',
             f'- Changes that need all tests: {len(rows) - len(short)}.',
             f"- Work of the others in the middle: {sorted(row['work'] for row in short)[len(short) // 2] / 60:.0f} minutes of {total / 60:.0f}." if short else '',
             f"- Tests written or changed together with the code: {sum(row['own'] for row in rows)}. Not found by the map alone: "
             f"{sum(why.startswith('changed') for row in rows for _name, why in row['missed'])}.",
             f"- Tests that import a changed file but were not chosen: {sum(why.startswith('imports') for row in rows for _name, why in row['missed'])}.", '',
             '| Change | Files | Tests in the lane | Work (min) | Own tests | Possible misses |', '|---|---|---|---|---|---|']
    for row in rows:
        lines.append(f"| {row['sha']} | {row['files']} | {'all: ' + row['all'] if row['all'] else row['lane']} | {row['work'] / 60:.0f} | {row['own']} | "
                     + ('; '.join(f"{name.removeprefix('tests.')} ({why})" for name, why in row['missed'][:4]) or '-') + ' |')
    return '\n'.join(lines) + '\n'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--times', action='append', required=True)
    parser.add_argument('--count', type=int, default=40)
    parser.add_argument('--head', default='HEAD', help='the commit the map was measured on')
    parser.add_argument('--table')
    args = parser.parse_args(argv)
    record, cost = load(args.times)
    named = {}
    for name in record['tests']:
        path = ROOT / 'tests' / (name.split('.')[1] + '.py')
        named[name] = imports(path.read_text()) if path.exists() else set()
    rows = []
    for sha in git('log', '--no-merges', '--format=%h', args.head).split():
        changes = lanes.changes_since(sha + '^', sha)
        # A change of the robot's saved state or of notes only is no code change.
        if not any(not lanes.STATE.match(path) and not path.endswith('.md') for _letter, path in changes):
            continue
        rows.append(dict(look(changes, record, cost, named), sha=sha, files=len(changes)))
        if len(rows) == args.count:
            break
    text = table(rows, sum(cost.values()), len(cost))
    if args.table:
        Path(args.table).write_text(text)
    print(text)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
