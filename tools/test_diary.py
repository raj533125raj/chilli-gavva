"""The diary of the nightly tests (Y2-E-1): which file, how many seconds, failed, passed when alone.

    night : write this night into the diary (nightly-tests.yml; the diary travels in the same cache as the test map)
    show  : a page for people

A file that failed and then passed alone failed by chance. It is named, and for 14 nights it is on the "shaky" list:
time to repair it. A shaky file that fails twice holds new code back for one day at most (ci_shares.py writes it into the
answer, ci_test_plan.py counts the day). The short guard tests can never be on that list.
"""
import argparse
import datetime
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

FORM = 1
NIGHTS = 60          # nights kept
SHAKY = 14           # clean nights until a file leaves the list
SLOWER = 2.0         # named when a file needs this many times its usual seconds (and 30 s more)


def file_of(name):
    """'tests.test_x.Class', 'test_a (tests.test_x.Class.test_a)', 'ERROR: test_x ...' -> 'tests.test_x' ('' = no file)."""
    inside = re.search(r'\((?:tests\.)?(test_\w+)\.', str(name))
    found = inside or re.search(r'\b(?:tests\.)?(test_\w+)', str(name))
    return 'tests.' + found[1] if found else ''


def read(path):
    try:
        found = json.loads(Path(path).read_text(encoding='utf-8'))
        if found.get('form') == FORM and isinstance(found.get('nights'), list):
            return found
    except (OSError, ValueError, AttributeError):
        pass
    return {'form': FORM, 'nights': []}


def one_night(report, night, sha):
    seconds, red, chance = {}, set(), {}
    for row in report.get('chunks', []):
        names = {file_of(name) for name in row['modules']} - {''}
        for name in names:
            seconds[name] = round(seconds.get(name, 0) + float(row['seconds']) / len(names), 1)
        if row.get('flaky'):
            for test in row['flaky']:
                name = file_of(test)
                chance.setdefault(name if name in names else sorted(names)[0], []).append(str(test)[:160])
        elif row.get('returncode'):
            red |= names
    return {'night': night, 'sha': sha, 'passed': bool(report.get('passed')), 'tests': int(report.get('tests', 0)), 'files': len(seconds),
            'red': sorted(red), 'chance': chance, 'seconds': {name: value for name, value in sorted(seconds.items()) if value >= 5}}


def add(diary, row):
    """The same night written twice: the later one counts, but a chance failure is never forgotten by a second run."""
    nights = [old for old in diary['nights'] if old['night'] != row['night']]
    for old in diary['nights']:
        if old['night'] == row['night']:
            for name, tests in old['chance'].items():
                row['chance'].setdefault(name, tests)
    diary['nights'] = sorted(nights + [row], key=lambda one: one['night'])[-NIGHTS:]
    return diary


def shaky(diary):
    """{file: night of the last chance failure} of the last SHAKY nights, never a guard test."""
    from tools.ci_fast_suite import FAST_MODULES
    found = {}
    for row in diary['nights'][-SHAKY:]:
        for name in row['chance']:
            if name and name not in FAST_MODULES:
                found[name] = row['night']
    return found


def slower(diary):
    """Files that needed much more than their usual (middle) seconds of the nights before: [(file, usual, now)]."""
    if len(diary['nights']) < 4:
        return []
    now, before, found = diary['nights'][-1]['seconds'], diary['nights'][-8:-1], []
    for name, value in now.items():
        old = sorted(row['seconds'][name] for row in before if name in row['seconds'])
        if len(old) >= 3 and value >= old[len(old) // 2] * SLOWER and value >= old[len(old) // 2] + 30:
            found.append((name, old[len(old) // 2], value))
    return sorted(found, key=lambda row: row[1] - row[2])


def page(diary):
    lines = ['## Diary of the nights', '', '| Night | Files | Tests | Passed | Failed | Failed by chance |', '|---|---|---|---|---|---|']
    for row in reversed(diary['nights'][-14:]):
        lines.append(f"| {row['night']} | {row['files']} | {row['tests']} | {'yes' if row['passed'] else 'no'} | "
                     f"{', '.join(row['red'][:4]) or '-'} | {', '.join(sorted(row['chance'])) or '-'} |")
    lines += ['', '### To repair: failed once, passed alone', ''] + ([f'- {name} (last: {night})' for name, night in sorted(shaky(diary).items())] or ['Nothing.'])
    lines += [f'- {name}: usually {usual:.0f} s, this night {now:.0f} s' for name, usual, now in slower(diary)[:10]]
    return '\n'.join(lines) + '\n'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('action', choices=('night', 'show'))
    parser.add_argument('--diary', type=Path, required=True)
    parser.add_argument('--report', type=Path)
    parser.add_argument('--sha', default='')
    parser.add_argument('--night', default='')
    args = parser.parse_args(argv)
    diary = read(args.diary)
    if args.action == 'night':
        night = args.night or datetime.datetime.now(datetime.timezone.utc).date().isoformat()
        datetime.date.fromisoformat(night)
        try:
            report = json.loads(args.report.read_text(encoding='utf-8'))
        except (OSError, ValueError, AttributeError):
            print('This night left no report: nothing written.')      # a night without numbers is not a good night
            return 0
        add(diary, one_night(report, night, args.sha))
        args.diary.parent.mkdir(parents=True, exist_ok=True)
        fresh = args.diary.with_name(args.diary.name + '.new')
        fresh.write_text(json.dumps(diary, indent=1), encoding='utf-8')
        os.replace(fresh, args.diary)
    text = page(diary)
    print(text)
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a', encoding='utf-8') as out:
            out.write(text)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
