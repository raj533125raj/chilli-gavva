#!/usr/bin/env python3
"""safety_weekly.py - once a week, in a quiet hour, the robot rehearses its own accidents (Y5-A-3, gates S1 and S4).

  python3 tools/safety_weekly.py [--now] [--db agent_data.db]

S1: a small choice of steps is broken, the robot must stand up again. S4: plan B takes over on a copy (sleep, no internet, power cut, move).
Both play in temporary folders with a made-up outside world. Only the two answers are written into the database. "Started" is written
first and counts as "no": a rehearsal that dies is not repeated in every run and never looks good.
"""
import argparse
import datetime as dt
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import safety_watch

HOURS = (20, 21, 22)          # UTC; 01:30 to 04:30 in India
SECONDS = {'S1': 540, 'S4': 150}


def due(db_path, now):
    if now.hour not in HOURS:
        return []
    young = now + dt.timedelta(days=safety_watch.LIMITS['S1'] - 7)          # an answer older than 7 days counts as old
    s4 = now + dt.timedelta(days=safety_watch.LIMITS['S4'] - 7)
    return [key for key, moment in (('S1', young), ('S4', s4)) if safety_watch.result(key, db_path, moment) is None]


def clean():
    """No key goes into a rehearsal."""
    env = {name: os.environ[name] for name in ('PATH', 'HOME', 'LANG', 'TMPDIR') if name in os.environ}
    return dict(env, TZ='UTC', CHILLI_TEST='1', PYTHONPATH=os.pathsep.join((str(ROOT), str(ROOT / 'tests'))))


def rehearse(key):
    """(good, words)"""
    command = {'S1': [sys.executable, 'tools/safety_break_steps.py', '--weekly', '--jobs', '4'],
               'S4': [sys.executable, '-m', 'unittest', 'tests.test_y5_plan_b']}[key]
    try:
        done = subprocess.run(command, cwd=ROOT, env=clean(), capture_output=True, text=True, timeout=SECONDS[key])
    except subprocess.TimeoutExpired:
        return False, 'time aipoyindi'
    text = done.stdout + done.stderr
    if key == 'S1':
        count = re.search(r'(\d+) of (\d+) stood up again', text)
        return done.returncode == 0 and bool(count), f'{count[2]} lo {count[1]}' if count else 'modalavaledu'
    count = re.search(r'Ran (\d+) tests?', text)
    return done.returncode == 0 and bool(count), 'pass' if done.returncode == 0 and count else 'fail'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--now', action='store_true', help='do not wait for the week and the hour')
    parser.add_argument('--db', default=str(ROOT / 'agent_data.db'))
    args = parser.parse_args(argv)
    now = dt.datetime.now(dt.timezone.utc)
    wanted = ['S1', 'S4'] if args.now else due(args.db, now)
    if not wanted:
        print('Weekly rehearsal: not due.')
    for key in wanted:
        safety_watch.record(key, False, 'modalayyindi', args.db)
        good, words = rehearse(key)
        safety_watch.record(key, good, words, args.db)
        print(f'Weekly rehearsal {key}: {"good" if good else "not good"} ({words})')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
