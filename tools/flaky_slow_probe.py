"""Run the thirty slowest measured modules three times, sequentially, with durable evidence."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from tools import run_tests_chunked as runner


def plan(report, count=30):
    costs = {}
    for row in report['chunks']:
        for module in {'.'.join(m.split('.')[:2]) for m in row['modules']}:
            if not re.fullmatch(r'tests\.test_[A-Za-z0-9_]+', module):
                raise ValueError('Invalid test module in timing report')
            costs[module] = costs.get(module, 0) + float(row['seconds'])
    if len(costs) < count:
        raise ValueError('Timing report does not cover thirty modules')
    return [dict(module=m, before=costs[m]) for m in sorted(costs, key=lambda m: (-costs[m], m))[:count]]


def markdown(state):
    lines = ['# X26 slow and flaky test evidence', '',
             'Source snapshot: '+state['head']+'. Each module runs alone three times with its own temporary directory.',
             'Before = observed full-suite chunk seconds; split class/method chunks are summed. Shared chunks are charged to each member, so these baseline costs are scheduling observations, not standalone measurements.',
             'The table is updated after every completed repetition. Pending cells are not test results.', '',
             '| Module | Before seconds | Run 1 | Run 2 | Run 3 | Outcome |',
             '|---|---:|---|---|---|---|']
    for row in state['plan']:
        runs = [r for r in state['runs'] if r['module'] == row['module']]
        cells = [f"{r['seconds']:.2f}s; Ran {r['tests']} tests; "+('OK' if r['ok'] else 'FAILED') for r in runs]
        statuses = {r['ok'] for r in runs}
        outcome = ('PASS/FAIL VARIATION' if len(statuses) > 1 else
                   'failed consistently' if statuses == {False} else '3/3 pass' if len(runs) == 3 else 'pending')
        lines.append('| '+row['module']+f" | {row['before']:.2f} | "+' | '.join(cells+['pending']*(3-len(cells)))+' | '+outcome+' |')
    lines += ['', f"Completed repetitions: {len(state['runs'])}/90. No test is removed or weakened.",
              'Failed output is retained in the private probe evidence directory; investigate every failure before marking this task DONE.']
    prior = state.get('prior')
    if prior:
        lines += ['', '## Before correction', '', 'Prior snapshot: '+prior['head']+'.']
        if prior.get('correction'):
            lines += ['', prior['correction']]
        for row in prior['runs']:
            if not row['ok']:
                lines.append(f"- {row['module']} repetition {row['repetition']}: Ran {row['tests']} tests in {row['seconds']:.2f}s FAILED.")
                lines += ['  '+name for name in row.get('failures', [])]
    return '\n'.join(lines)+'\n'


def resume_allowed(head, current, root=ROOT):
    # Part-by-part report commits must not force completed repetitions to be
    # thrown away. Only the probe/report itself may differ from the snapshot.
    result = subprocess.run(['git', 'diff', '--quiet', head, '--', '.',
        ':(exclude)docs/X26-FLAKY.md', ':(exclude)tools/flaky_slow_probe.py',
        ':(exclude)tests/test_x26_slow_probe.py'], cwd=root, check=False,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if result.returncode:
        return False
    untracked = subprocess.check_output(['git', 'ls-files', '--others', '--exclude-standard'],
                                        cwd=root, text=True).splitlines()
    allowed = {'docs/X26-FLAKY.md', 'tools/flaky_slow_probe.py', 'tests/test_x26_slow_probe.py'}
    return all(name in allowed for name in untracked)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--timings', type=Path, required=True)
    parser.add_argument('--workdir', type=Path, required=True)
    parser.add_argument('--report', type=Path, default=ROOT/'docs/X26-FLAKY.md')
    parser.add_argument('--prior-results', type=Path)
    args = parser.parse_args(argv)
    head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    args.workdir.mkdir(parents=True, exist_ok=True)
    saved = args.workdir/'results.json'
    state = json.loads(saved.read_text()) if saved.exists() else dict(head=head, plan=plan(json.loads(args.timings.read_text())), runs=[])
    if args.prior_results and not saved.exists():
        state['prior'] = json.loads(args.prior_results.read_text())
    if not resume_allowed(state['head'], head):
        raise ValueError('Source changed; preserve this evidence and use a new workdir for the new snapshot')
    from atomic_state import write_text
    write_text(saved, json.dumps(state, indent=2)+'\n')
    write_text(args.report, markdown(state))
    env = dict(os.environ, CHILLI_TEST='1', PYTHONPATH=os.pathsep.join((str(ROOT), str(ROOT/'tests'))))
    env.pop('RUNNER_TEMP', None)
    for row in state['plan']:
        module = row['module']
        completed = sum(r['module'] == module for r in state['runs'])
        for number in range(completed+1, 4):
            print(f'START {module} repetition {number}/3', flush=True)
            with tempfile.TemporaryDirectory(prefix='probe-', dir=args.workdir) as tmp:
                private = dict(env, TMPDIR=tmp, TEMP=tmp, TMP=tmp)
                started = time.monotonic()
                rc, output, timed_out = runner.run_with_stack_on_timeout(
                    [sys.executable, '-m', 'unittest', module], 900, private)
                seconds = time.monotonic()-started
            parsed = runner.parse_unittest_output(output)
            ok = rc == 0 and not timed_out and parsed['run'] > 0 and not parsed['failures'] and not parsed['errors']
            import secret_guard
            (args.workdir/(module+'.'+str(number)+'.log')).write_text(secret_guard.scrub_text(output))
            state['runs'].append(dict(module=module, repetition=number, seconds=seconds, tests=parsed['run'],
                                      failures=parsed['failing_tests'], ok=ok, returncode=rc, timed_out=timed_out))
            write_text(saved, json.dumps(state, indent=2)+'\n')
            write_text(args.report, markdown(state))
            print(f"FINISH {module} {number}/3: Ran {parsed['run']} tests in {seconds:.2f}s "+('OK' if ok else 'FAILED'), flush=True)
        if any(not r['ok'] for r in state['runs'] if r['module'] == module):
            print('Stopped after this module: investigate the retained failure before continuing.', flush=True)
            return 1
    return 0 if all(r['ok'] for r in state['runs']) else 1


if __name__ == '__main__':
    raise SystemExit(main())
