#!/usr/bin/env python3
"""Where the seconds of a robot run go: from GitHub's public run pages, and from a rehearsal on this Mac.

  python tools/code_run_profile.py --folder PLACE [--runs 50]        read the last runs (public, no login) and print the table
  python tools/code_run_profile.py --folder PLACE --saved            the same from the files that are already there
  python tools/code_run_profile.py --rehearsal REHEARSAL.json        seconds per step of tools/workflow_rehearsal.py

GitHub answers 60 questions an hour without a login, and every run is one question, so runs that were read once are kept.
"""
import argparse
import collections
import datetime as dt
import json
from pathlib import Path
import statistics
import urllib.error
import urllib.request

REPO = 'raj533125raj/chilli-gavva'
API = 'https://api.github.com/repos/'
GOAL = 240          # seconds of one robot run (gate C3)
SHORT = 100         # a run below this only looked whether the Mac worker is running


def ask(address, opener=urllib.request.urlopen):
    request = urllib.request.Request(API + address, headers={'User-Agent': 'run-times-reader', 'Accept': 'application/vnd.github+json'})
    with opener(request, timeout=30) as answer:
        return json.loads(answer.read())


def fetch(folder, count=50, repo=REPO, opener=urllib.request.urlopen, workflow='agent.yml'):
    """Read the last finished runs into folder. Returns how many runs could not be read (GitHub's limit)."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    runs = ask(f'{repo}/actions/workflows/{workflow}/runs?per_page={count}&status=completed', opener)['workflow_runs']
    missing = 0
    for run in runs:
        place = folder / f"run-{run['id']}.json"
        if place.exists():
            continue
        try:
            jobs = ask(f"{repo}/actions/runs/{run['id']}/jobs?per_page=30", opener)['jobs']
        except (urllib.error.URLError, OSError, ValueError, KeyError):
            missing += 1
            continue
        place.write_text(json.dumps({'id': run['id'], 'began': run['created_at'], 'jobs': jobs}))
    return missing


def _seconds(part):
    if not part.get('started_at') or not part.get('completed_at'):
        return None
    first, last = (dt.datetime.fromisoformat(part[key].replace('Z', '+00:00')) for key in ('started_at', 'completed_at'))
    return (last - first).total_seconds()


def read(folder, job='cycle'):
    """[{'began', 'seconds', 'steps': {name: seconds}}] of every real robot run in folder, oldest first."""
    rows = []
    for place in Path(folder).glob('run-*.json'):
        run = json.loads(place.read_text())
        for one in run['jobs']:
            whole = _seconds(one)
            if one['name'] != job or not whole or whole < SHORT:
                continue
            steps = {}
            for step in one.get('steps') or []:
                spent = _seconds(step)
                if step.get('conclusion') != 'skipped' and spent is not None:
                    steps[step['name']] = steps.get(step['name'], 0) + spent
            rows.append({'began': run['began'], 'seconds': whole, 'steps': steps})
    return sorted(rows, key=lambda row: row['began'])


def summary(rows):
    """{'runs', 'middle', 'longest', 'over_goal', 'steps': [(name, runs, middle, longest)]}, the slowest step first."""
    if not rows:
        return {'runs': 0, 'middle': None, 'longest': None, 'over_goal': 0, 'steps': []}
    spent = collections.defaultdict(list)
    for row in rows:
        for name, seconds in row['steps'].items():
            spent[name].append(seconds)
    whole = [row['seconds'] for row in rows]
    steps = [(name, len(values), statistics.median(values), max(values)) for name, values in spent.items()]
    return {'runs': len(rows), 'middle': statistics.median(whole), 'longest': max(whole), 'over_goal': sum(s > GOAL for s in whole),
            'steps': sorted(steps, key=lambda step: (-step[2], -step[3], step[0]))}


def table(result, smallest=1):
    lines = [f"Robot runs: {result['runs']} · middle {result['middle']:.0f} s · longest {result['longest']:.0f} s · "
             f"over {GOAL} s: {result['over_goal']}", '', '| Step | Runs | Middle, s | Longest, s |', '|---|---|---|---|']
    lines += [f'| {name} | {runs} | {middle:.0f} | {longest:.0f} |' for name, runs, middle, longest in result['steps'] if longest > smallest]
    return '\n'.join(lines)


def rehearsal(path):
    """The same rows from tools/workflow_rehearsal.py (workflow-rehearsal.json)."""
    rows = []
    for number, run in enumerate(json.loads(Path(path).read_text())):
        steps = {step['name']: step['seconds'] for step in run.get('steps', ()) if step.get('seconds') is not None}
        if steps:
            rows.append({'began': str(number), 'seconds': sum(steps.values()), 'steps': steps})
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--folder')
    parser.add_argument('--runs', type=int, default=50)
    parser.add_argument('--saved', action='store_true')
    parser.add_argument('--rehearsal')
    args = parser.parse_args(argv)
    if args.rehearsal:
        rows = rehearsal(args.rehearsal)
    elif args.folder:
        missing = 0 if args.saved else fetch(args.folder, args.runs)
        if missing:
            print(f'{missing} runs not read: GitHub answers 60 questions an hour without a login. Try again later.')
        rows = read(args.folder)
    else:
        parser.error('--folder or --rehearsal is needed')
    result = summary(rows)
    if not result['runs']:
        print('Not checked: no finished robot run found')
        return 1
    print(table(result))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
