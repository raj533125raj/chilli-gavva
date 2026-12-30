#!/usr/bin/env python3
"""safety_pairs.py - two failures at once (Y5 list): random pairs of broken steps, then four normal runs.

  python3 tools/safety_pairs.py [--count 200] [--seed 1] [--jobs 3] [--out FILE.json] [--table docs/Y5-PAIRS.md]

Half of the pairs break two steps of the same run, the other half one step now and one in the next run. Judged as in tools/safety_break_steps.py: are the
runs after it good, is a button press lost, is something said twice, is the saved database whole?
"""
import argparse
import collections
import json
import multiprocessing
import os
from pathlib import Path
import random
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
for folder in (ROOT, ROOT / 'tools'):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))
import safety_break_steps as breaks  # noqa: E402


def pairs(count, seed=1, used=None):
    """used: the steps of a normal run; a step that sleeps until something fails would make the pair a single failure."""
    dice, every, found = random.Random(seed), [case for case in breaks.cases() if not used or case[0] in used], []
    order = {breaks.name_of(step): number for number, step in enumerate(breaks.steps_of()[0])}
    while len(found) < count:
        one, two = dice.sample(every, 2)
        together = len(found) % 2 == 0
        if together:
            if one[0] == two[0]:
                continue
            one, two = sorted((one, two), key=lambda case: order[case[0]])
        case = (one, two, 'same run' if together else 'next run')
        if case not in found:
            found.append(case)
    return found


def play(case, prepared):
    one, two, when = case
    with tempfile.TemporaryDirectory(prefix='pair_') as folder:
        place = breaks.Place(Path(folder) / 'place')
        breaks.copy(prepared, place.base)
        facts = place.load()
        before = len(breaks.sent(place))
        first = breaks.one_run(place, dict((one, two)) if when == 'same run' else one, facts['usual'])
        second = first if when == 'same run' else breaks.one_run(place, two, facts['usual'])
        later = [breaks.one_run(place) for _number in range(breaks.AFTER - (when != 'same run'))]
        met = lambda answer, name: next((row for row in answer['rows'] if row['name'] == name), {})
        used = [bool(met(first, one[0]).get('broken')), bool(met(second, two[0]).get('broken'))]
        row = breaks.judge(one, place, facts, first, {'broken': True}, later, breaks.sent(place)[before:])
        return {'one': one, 'two': two, 'when': when, 'used': used, 'problems': row['problems'], 'back': row['back'],
                'minutes': first['minutes'] + (second['minutes'] if second is not first else 0), 'messages': row['messages'], 'logs': row['logs']}


def _one(args):
    case, prepared = args
    try:
        return play(case, prepared)
    except Exception as problem:
        return {'one': case[0], 'two': case[1], 'when': case[2], 'used': [True, True], 'problems': [f'the case itself broke: {type(problem).__name__}: {str(problem)[:300]}'], 'back': 0, 'minutes': 0, 'messages': 0}


def run(count=200, seed=1, jobs=3, out=None):
    os.environ.setdefault('CHILLI_TEST', '1')
    rows = []
    with tempfile.TemporaryDirectory(prefix='pair_start_') as folder:
        prepared = breaks.prepare(Path(folder) / 'place').base
        with tempfile.TemporaryDirectory(prefix='pair_look_') as look:
            place = breaks.Place(Path(look) / 'place')
            breaks.copy(prepared, place.base)
            used = {row['name'] for row in breaks.one_run(place)['rows'] if row['outcome'] != 'skipped'}
        with multiprocessing.get_context('spawn').Pool(jobs) as pool:
            for row in pool.imap_unordered(_one, [(case, prepared) for case in pairs(count, seed, used)]):
                rows.append(row)
                if out:
                    out.write_text(json.dumps(rows, indent=1))
    return rows


def table(rows):
    both = [row for row in rows if all(row['used'])]
    good = [row for row in rows if not row['problems']]
    lines = ['# Two failures at once', '', f'{len(good)} of {len(rows)} random pairs end well; in {len(both)} of them both steps were really used.',
             'Good again after: ' + ', '.join(f'{count} times after run {back}' if back else f'{count} times never' for back, count in sorted(collections.Counter(row['back'] or 0 for row in rows).items())) + '.', '',
             '| First | Second | When | Result |', '|---|---|---|---|']
    for row in rows:
        if row['problems']:
            lines.append(f"| {row['one'][0]} ({breaks.WAYS[row['one'][1]]}) | {row['two'][0]} ({breaks.WAYS[row['two'][1]]}) | {row['when']} | {'; '.join(row['problems']).replace('|', '/')[:300]} |")
    return '\n'.join(lines) + '\n'


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('--count', type=int, default=200)
    parser.add_argument('--seed', type=int, default=1)
    parser.add_argument('--jobs', type=int, default=3)
    parser.add_argument('--out', type=Path)
    parser.add_argument('--table', type=Path)
    args = parser.parse_args(argv)
    rows = run(args.count, args.seed, args.jobs, args.out)
    text = table(rows)
    if args.table:
        args.table.write_text(text)
    print(text)
    return 0


if __name__ == '__main__':
    sys.exit(main())
