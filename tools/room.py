#!/usr/bin/env python3
"""V6-J-1: how big is everything today, how big in six months, and which rule keeps it small? Nothing is deleted.

  python tools/room.py [--days 180] [--table docs/V6-ROOM.md]

Reads file sizes and git history of this folder only; it never fetches anything and never opens the private database.
"""
import argparse
import datetime as dt
import json
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
DATABASE, POINTER = 'agent_data.db.enc', 'products.version'
MB, GB = 1e6, 1e9
ASSET_LIMIT, HISTORY_ADVICE = 2 * 1024 ** 3, 10 * GB


def git(root, *args, given=None):
    """The answer of git, or '' when the piece is not on this machine (a small checkout has no old large files)."""
    done = subprocess.run(['git', *args], cwd=root, env=dict(os.environ, GIT_NO_LAZY_FETCH='1'), capture_output=True, text=True, input=given)
    return done.stdout if done.returncode == 0 else ''


def groups(root):
    """{folder: [bytes, files]} of the files that are saved in git."""
    found = {}
    for name in filter(None, git(root, 'ls-files', '-z').split('\0')):
        path = root / name
        if path.is_file():
            row = found.setdefault(name.split('/')[0] if '/' in name else 'main folder', [0, 0])
            row[0] += path.stat().st_size
            row[1] += 1
    return found


def history(root):
    """[(day, saves that day, database bytes or None, packs bytes or None)], oldest day first."""
    days = {}
    for line in git(root, 'log', '--format=%H %cs', '--', DATABASE, POINTER).splitlines():
        commit, day = line.split()
        days.setdefault(day, []).append(commit)
    # Most old sizes are not on this machine; any save of the day whose size is known will do (newest first).
    asked = [commit for commits in days.values() for commit in commits]
    answers = git(root, 'cat-file', '--batch-check=%(objecttype) %(objectsize)', given=''.join(f'{commit}:{DATABASE}\n' for commit in asked)).splitlines()
    sizes = {commit: int(line.split()[1]) for commit, line in zip(asked, answers) if line.startswith('blob ')}
    rows = []
    for day, commits in sorted(days.items()):
        try:
            paper = json.loads(git(root, 'show', f'{commits[0]}:{POINTER}'))
        except ValueError:
            paper = {}
        # A database in the release is named by the pointer; it weighs nothing in the history.
        named = (paper.get('database') or {}).get('size')
        rows.append((day, len(commits), next((sizes[commit] for commit in commits if commit in sizes), named), paper.get('size')))
    return rows


def growth(points):
    """Bytes per day between the first and the last known point of the last two weeks: [(day, bytes)]."""
    known = [(dt.date.fromisoformat(day), size) for day, size in points if size]
    if len(known) < 2:
        return 0.0
    recent = [point for point in known if (known[-1][0] - point[0]).days <= 14]
    first = recent[0] if len(recent) > 1 else known[-2]
    return max(0.0, (known[-1][1] - first[1]) / max(1, (known[-1][0] - first[0]).days))


def written(rows):
    """Bytes that all database saves put into the history so far; between two known sizes the growth is taken as even."""
    known = [(dt.date.fromisoformat(row[0]), row[2]) for row in rows if row[2]]
    total = 0
    for text, saves, _size, _packs in rows:
        day = dt.date.fromisoformat(text)
        before = [point for point in known if point[0] <= day][-1:] or known[:1]
        after = [point for point in known if point[0] >= day][:1] or known[-1:]
        if known:
            (day_a, size_a), (day_b, size_b) = before[0], after[0]
            total += saves * (size_a + (size_b - size_a) * (day - day_a).days / ((day_b - day_a).days or 1))
    return round(total)


def forecast(rows, days):
    database, packs = [(row[0], row[2]) for row in rows], [(row[0], row[3]) for row in rows]
    now = {'database': next((size for _day, size in reversed(database) if size), 0), 'packs': next((size for _day, size in reversed(packs) if size), 0)}
    per_day = {'database': growth(database), 'packs': growth(packs)}
    whole = rows[-8:-1] or rows          # today is not over yet
    saves = sum(row[1] for row in whole) / max(1, len(whole))
    later = {name: now[name] + per_day[name] * days for name in now}
    more = sum(saves * (now['database'] + per_day['database'] * day) for day in range(1, days + 1))
    so_far = written(rows)
    return {'now': now, 'per_day': per_day, 'later': later, 'saves': saves, 'history_now': so_far, 'history_later': so_far + more,
            'asset_full_in': (ASSET_LIMIT - now['packs']) / per_day['packs'] if per_day['packs'] else None}


def table(found, view, days):
    def size(number):
        return f'{number / GB:.1f} GB' if number >= GB else f'{number / MB:.1f} MB'
    lines = ['# Room: today and later', '', f'Measured {dt.date.today().isoformat()} by tools/room.py. "Later" = {days} days on, when the last two weeks go on the same way.',
             'Dry run: nothing was deleted or changed.', '', '| What | Today | Per day | Later |', '|---|---|---|---|']
    for label, name in (('Database (one encrypted file)', 'database'), ('Finished packs (one encrypted file, kept outside git)', 'packs')):
        lines.append(f"| {label} | {size(view['now'][name])} | +{size(view['per_day'][name])} | {size(view['later'][name])} |")
    lines.append(f"| All database saves together in the git history (counted, not read from GitHub) | {size(view['history_now'])} | {view['saves']:.0f} saves | {size(view['history_later'])} |")
    for name, (total, files) in sorted(found.items(), key=lambda item: -item[1][0])[:6]:
        lines.append(f'| Files in git: {name} ({files}) | {size(total)} | not measured | not measured |')
    if view['asset_full_in']:
        lines += ['', f"The packs file reaches the 2 GB limit of one GitHub file in about {view['asset_full_in']:.0f} days."]
    return '\n'.join(lines) + '\n'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--days', type=int, default=180)
    parser.add_argument('--table', type=Path)
    args = parser.parse_args(argv)
    rows = history(ROOT)
    if not rows:
        print('No saved database in this folder: nothing to measure.')
        return 1
    text = table(groups(ROOT), forecast(rows, args.days), args.days)
    if args.table:
        # Hand-written rules below the numbers stay.
        old = args.table.read_text() if args.table.exists() else ''
        mark = '\n## Rules'
        args.table.write_text(text + (mark + old.split(mark, 1)[1] if mark in old else ''))
    print(text, end='')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
