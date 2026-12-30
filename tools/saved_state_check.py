#!/usr/bin/env python3
"""Could an old saved state be brought back? Looks at the last save of every month, without any key.

  python tools/saved_state_check.py [--ref HEAD] [--each month|week] [--table docs/V6-SAVED-STATES.md]

Checked for each save: the database file is there, has the form of an encrypted file and is not cut off; the products are
there in one piece, in all their parts with the right check sum, or named as a file of a GitHub release (that file is not in
git and is not opened here). The newer database lives in the release too, then the save names it in products.version. NOT checked: whether the key opens it, and what is inside. Only reads git; changes nothing.
"""
import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
DATABASE, PRODUCTS, VERSION = 'agent_data.db.enc', 'products.tar.gz.enc', 'products.version'


def git(*args, root=ROOT):
    return subprocess.run(['git', *args], cwd=root, check=True, capture_output=True, timeout=120).stdout


def saves(ref='HEAD', each='month', root=ROOT):
    """[(period, day, commit)]: the last save of the database in each month or week, oldest first."""
    last = {}
    for line in git('log', '--format=%H %cs', ref, '--', DATABASE, VERSION, root=root).decode().splitlines():
        commit, day = line.split()
        date = dt.date.fromisoformat(day)
        period = day[:7] if each == 'month' else '{}-W{:02}'.format(*date.isocalendar()[:2])
        last.setdefault(period, (period, day, commit))
    return [last[name] for name in sorted(last)]


def tree(commit, root=ROOT):
    """{path: (object, size)} of the saved files of one commit."""
    found = {}
    for row in git('ls-tree', '-r', '-l', '-z', commit, '--', DATABASE, PRODUCTS, PRODUCTS + '.parts', VERSION, root=root).decode().split('\0'):
        if row:
            facts, path = row.split('\t', 1)
            _mode, _kind, name, size = facts.split()
            found[path] = (name, int(size))
    return found


def form(name, size, root=ROOT):
    """'' when the file looks like a whole OpenSSL file: its mark, then full blocks of 16 bytes."""
    process = subprocess.Popen(['git', 'cat-file', 'blob', name], cwd=root, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    with process.stdout:
        head = process.stdout.read(16)
        while process.stdout.read(1 << 20):
            pass
    if process.wait():
        return 'cannot be read from git'
    if head[:8] != b'Salted__':
        return 'does not begin like an encrypted file'
    return '' if size >= 32 and size % 16 == 0 else 'is cut off'


def joined(files, root=ROOT):
    """(sha256, size, first bytes) of the parts put together in the order of their names."""
    mark, size, head = hashlib.sha256(), 0, b''
    for path in sorted(path for path in files if path.startswith(PRODUCTS + '.parts/part-')):
        data = git('cat-file', 'blob', files[path][0], root=root)
        head = head or data[:8]
        mark.update(data)
        size += len(data)
    return mark.hexdigest(), size, head


def look(commit, root=ROOT):
    """{'database': (good, words), 'products': (True | False | None, words)}; None = cannot be seen from here."""
    files = tree(commit, root)
    try:
        paper = json.loads(git('cat-file', 'blob', files[VERSION][0], root=root)) if VERSION in files else {}
    except ValueError:
        paper = {}
    if DATABASE in files:
        problem = form(*files[DATABASE], root=root)
        answer = {'database': (not problem, problem or f'whole, {files[DATABASE][1] / 1e6:.1f} MB')}
    elif (paper.get('database') or {}).get('asset'):
        answer = {'database': (None, f"only in a GitHub release: {paper['database']['asset']}")}
    else:
        return {'database': (False, 'missing'), 'products': (False, 'not looked at')}
    has_parts = any(path.startswith(PRODUCTS + '.parts/part-') for path in files)
    if PRODUCTS in files:
        problem = form(*files[PRODUCTS], root=root)
        answer['products'] = (not problem, problem or f'one whole file, {files[PRODUCTS][1] / 1e6:.0f} MB')
        return answer
    if not has_parts:
        answer['products'] = (None, 'only in a GitHub release: ' + str(paper['asset'])) if paper.get('asset') else (False, 'missing')
        return answer
    found, size, head = joined(files, root)
    beside = PRODUCTS + '.parts/SHA256'
    beside = git('cat-file', 'blob', files[beside][0], root=root).decode('ascii', 'replace').split()[:1] if beside in files else []
    wanted = [paper.get('sha256'), (paper.get('last_parts') or {}).get('sha256')] + beside
    if beside and beside != [found]:
        answer['products'] = (False, 'the parts do not fit the check sum beside them')
    elif head != b'Salted__':
        answer['products'] = (False, 'the parts do not begin like an encrypted file')
    elif paper.get('sha256') == found:
        answer['products'] = (True, f'all parts, check sum right, {size / 1e6:.0f} MB')
    elif found in wanted:
        answer['products'] = (True, f"parts of an older save are whole ({size / 1e6:.0f} MB); the newest is in a GitHub release: {paper.get('asset')}")
    elif not any(wanted):
        answer['products'] = (size % 16 == 0, f'all parts, no check sum was written down, {size / 1e6:.0f} MB' if size % 16 == 0 else 'the parts are cut off')
    else:
        answer['products'] = (False, 'the check sum of the parts is wrong')
    return answer


def table(rows):
    word = {True: 'good', False: '**BAD**', None: 'not in git'}
    lines = ['# Could an old saved state be brought back?', '', 'The last save of each period, looked at without any key.', '',
             '| Period | Day | Commit | Database | Products |', '|---|---|---|---|---|']
    for (period, day, commit), answer in rows:
        lines.append(f'| {period} | {day} | {commit[:9]} | ' + ' | '.join(f'{word[good]}: {text}' for good, text in (answer['database'], answer['products'])) + ' |')
    lines += ['', 'Not checked: whether the key opens a file, what is inside, and the files in GitHub releases.', '']
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--ref', default='HEAD')
    parser.add_argument('--each', choices=('month', 'week'), default='month')
    parser.add_argument('--table')
    args = parser.parse_args(argv)
    rows = [(save, look(save[2])) for save in saves(args.ref, args.each)]
    text = table(rows)
    if args.table:
        Path(args.table).write_text(text)
    print(text)
    return 1 if any(good is False for _save, answer in rows for good, _text in answer.values()) else 0


if __name__ == '__main__':
    sys.exit(main())
