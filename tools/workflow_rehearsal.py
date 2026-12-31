"""Execute agent.yml shell steps offline in the single disposable parity checkout.

Only action uses, package installs, and the recursive unit-test command are skipped.
Shell scripts, encrypted state, Git commits and local-origin saves are real.
"""
import argparse
import ast
import json
import os
from pathlib import Path
import re
import secrets
import shlex
import signal
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

CYCLES = 3        # runs in a row per variant
# These steps keep a record in RUNNER_TEMP from one run to the next. With the test flag they would write it to a
# throw-away folder, so they run without it, as on GitHub. Network and keys stay blocked by offline_environment().
RECORDS = ('test_plan', 'fallback', 'Record independent save result')


def scalar(value):
    value = value.strip()
    if value in ('true', 'false'):
        return value == 'true'
    if value.startswith(('"', "'")) and value[-1:] == value[:1]:
        return ast.literal_eval(value)
    return value


def workflow_jobs(path, required=('cycle', 'recovery_inbox')):
    """Read the workflow's job/step subset without an optional YAML dependency.

    Run blocks retain their exact text. Unknown step syntax fails closed rather
    than silently dropping a new check. Expressions remain strings, not YAML tags.
    """
    lines = Path(path).read_text().splitlines(keepends=True)
    jobs, job, step = {}, None, None
    i = 0
    while i < len(lines):
        line = lines[i]
        match = re.match(r'^  ([\w-]+):\s*$', line)
        if match:
            job = match[1]
            jobs[job] = {'steps': []}
            step = None
        match = re.match(r'^      - (\w[\w-]*):\s*(.*?)\s*$', line)
        if match and job:
            step = {}
            jobs[job]['steps'].append(step)
            key, value = match.groups()
            step[key] = scalar(value)
        elif job and step is not None and re.match(r'^        [\w-]+:', line):
            key, value = line.strip().split(':', 1)
            if value.strip() in ('|', '|-', '|+'):
                i += 1
                block = []
                while i < len(lines) and (lines[i].startswith('          ') or not lines[i].strip()):
                    block.append(lines[i][10:] if lines[i].startswith('          ') else lines[i])
                    i += 1
                step[key] = ''.join(block)
                continue
            if key in ('env', 'with') and not value.strip():
                mapping = {}
                i += 1
                while i < len(lines) and (lines[i].startswith('          ') or not lines[i].strip()):
                    entry = lines[i].strip()
                    if entry and not entry.startswith('#'):
                        name, val = entry.split(':', 1)
                        mapping[name] = scalar(val)
                    i += 1
                step[key] = mapping
                continue
            step[key] = scalar(value)
        elif job and step is None and re.match(r'^    (if|needs):', line):
            key, value = line.strip().split(':', 1)
            jobs[job][key] = scalar(value)
        i += 1
    if not set(required) <= jobs.keys():
        raise ValueError('Missing required workflow jobs')
    return jobs


def expression(source, context):
    """Evaluate the small Actions expression grammar used by the real workflow."""
    source = str(source).strip()
    if source.startswith('${{') and source.endswith('}}'):
        source = source[3:-2].strip()
    source = source.replace('&&', ' and ').replace('||', ' or ')
    source = re.sub(r'!(?!=)', ' not ', source).strip()
    def visit(node):
        if isinstance(node, ast.Constant): return node.value
        if isinstance(node, ast.Name):
            return {'true': True, 'false': False, 'null': None}.get(node.id, context.get(node.id, ''))
        if isinstance(node, ast.Attribute):
            obj = visit(node.value)
            return obj.get(node.attr, '') if isinstance(obj, dict) else ''
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and not node.args and not node.keywords:
            return {'always': True, 'cancelled': False, 'success': not context.get('_failed'),
                    'failure': bool(context.get('_failed'))}[node.func.id]
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not): return not visit(node.operand)
        if isinstance(node, ast.BoolOp):
            result = visit(node.values[0])
            for val in node.values[1:]:
                if (isinstance(node.op, ast.And) and result) or (isinstance(node.op, ast.Or) and not result):
                    result = visit(val)
            return result
        if isinstance(node, ast.Compare) and len(node.ops) == 1:
            a, b = visit(node.left), visit(node.comparators[0])
            if isinstance(node.ops[0], ast.Eq): return a == b
            if isinstance(node.ops[0], ast.NotEq): return a != b
        raise ValueError('Unsupported workflow expression: ' + source)
    return visit(ast.parse(source, mode='eval').body)


def expand(value, context):
    return re.sub(r'\$\{\{(.*?)\}\}', lambda m: str(expression(m[1], context)).lower()
                  if isinstance(expression(m[1], context), bool) else str(expression(m[1], context)), str(value))


def enabled(condition, context):
    condition = str(condition or 'success()')
    explicit_status = re.search(r'\b(always|cancelled|success|failure)\(', condition)
    return (explicit_status or not context.get('_failed')) and bool(expression(condition, context))


def run_job(job, repo, env, context, logs, timeout_tests=False, before=None):
    """before: {step name: function} called just before that step, for something that happens in the world meanwhile."""
    context = dict(context, steps={}, _failed=False)
    results = []
    for index, step in enumerate(job['steps']):
        name = step.get('name', step.get('uses', str(index)))
        record = {'name': name, 'outcome': 'skipped', 'outputs': {}}
        if step.get('id'): context['steps'][step['id']] = record
        results.append(record)
        if not enabled(step.get('if'), context) or 'uses' in step:
            continue
        if 'run' not in step: raise ValueError('Missing run block: ' + name)
        if before and name in before: before[name]()
        script = expand(step['run'], context)
        # Omit installer commands, retaining the rest of their shell blocks
        # (in particular the real mockup/tool checks after installation).
        script = re.sub(r'if timeout \d+s python3 tools/ci_install\.py[^\n]*; then', 'if true; then', script)      # everything is ready here
        script = re.sub(r'^.*(?:python3 tools/ci_install\.py|python3 -m pip install|sudo apt-get)[^\n]*$',
                        ': # package installation supplied by the parent CI job', script, flags=re.M)
        script = re.sub(r'^.*python3 tools/run_tests_chunked.py[^\n]*$',
                        'exit 124' if timeout_tests else ': # recursive unit suite checked separately',
                        script, flags=re.M)
        output = Path(env['RUNNER_TEMP']) / ('output-' + str(index))
        output.write_text('')
        step_env = dict(env, GITHUB_OUTPUT=str(output))
        step_env.update({k: expand(v, context) for k, v in step.get('env', {}).items()})
        if step.get('id') in RECORDS or name in RECORDS: step_env.pop('CHILLI_TEST', None)
        log = logs / (str(len(list(logs.iterdir()))) + '.log')
        began = time.monotonic()
        with log.open('w') as stream:
            process = subprocess.Popen(['bash', '-e', '-o', 'pipefail', '-c', script], cwd=repo,
                                       env=step_env, stdout=stream, stderr=subprocess.STDOUT,
                                       start_new_session=True)
            try:
                rc = process.wait(timeout=float(step.get('timeout-minutes', 10)) * 60)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait()
                rc = 124
        record.update(outcome='success' if rc == 0 else 'failure', log=str(log), returncode=rc, seconds=round(time.monotonic() - began, 2))
        for line in output.read_text().splitlines():
            if '=' not in line: raise ValueError('Unsupported step output: ' + line)
            key, value = line.split('=', 1)
            record['outputs'][key] = value
        if rc and not step.get('continue-on-error'):
            context['_failed'] = True
            context['job'] = {'status': 'failure'}
            print('REHEARSAL FAIL: ' + name + '\n' + '\n'.join(log.read_text().splitlines()[-6:]), flush=True)
        print(name + ': ' + record['outcome'], flush=True)
    return {'result': 'failure' if context['_failed'] else 'success', 'steps': results,
            'outputs': {'inbox_started': context['steps'].get('inbox', {}).get('outputs', {}).get('started', '')}}


def offline_environment(repo, work, moment):
    hooks = work / 'workflow-hooks'
    hooks.mkdir(exist_ok=True)
    # No fake network response can hide an accidental publisher. Every Python
    # network connection fails, and all remote credentials are empty.
    (hooks / 'sitecustomize.py').write_text(
        'import socket, os\n'
        'def blocked(*a, **k): raise OSError("Workflow rehearsal network forbidden")\n'
        'socket.socket.connect = blocked\nsocket.socket.connect_ex = blocked\nsocket.getaddrinfo = blocked\n'
        'from tools.robot_sim_world import install_clock\n'
        'from datetime import datetime\n'
        'install_clock(datetime.fromisoformat(os.environ["REHEARSAL_NOW"]).timestamp())\n')
    runner = work / 'workflow-runner'
    runner.mkdir(exist_ok=True)
    binaries = work / 'workflow-bin'
    binaries.mkdir(exist_ok=True)
    python = binaries / 'python3'
    if python.is_symlink(): python.unlink()
    python.write_text('#!/bin/bash\nexec ' + shlex.quote(sys.executable) + ' "$@"\n')
    python.chmod(0o700)
    env = dict(PATH=str(binaries) + os.pathsep + os.environ.get('PATH', '/usr/bin:/bin'),
               HOME=str(work / 'home'), RUNNER_TEMP=str(runner), TMPDIR=str(work / 'tmp'),
               PYTHONPATH=os.pathsep.join((str(hooks), str(repo))), REHEARSAL_NOW=moment,
               GITHUB_WORKSPACE=str(repo), GITHUB_ACTIONS='true', CHILLI_TEST='1', CHILLI_DRY_RUN='1',
               GITHUB_REPOSITORY='rehearsal/robot', GITHUB_RUN_ID='1', GITHUB_RUN_ATTEMPT='1',
               GIT_TERMINAL_PROMPT='0', GIT_CONFIG_NOSYSTEM='1', TZ='UTC',
               GIT_AUTHOR_NAME='workflow rehearsal', GIT_AUTHOR_EMAIL='name@example.com',
               GIT_COMMITTER_NAME='workflow rehearsal', GIT_COMMITTER_EMAIL='name@example.com')
    for name in ('HOME', 'TMPDIR'): Path(env[name]).mkdir(exist_ok=True)
    return env


def push(bare, text):
    """A person pushes new code to main from another computer: a real commit on top of whatever is there."""
    parent = subprocess.check_output(['git', '--git-dir', str(bare), 'rev-parse', 'refs/heads/main'], text=True).strip()
    index = dict(os.environ, GIT_INDEX_FILE=str(bare / 'push-index'), GIT_DIR=str(bare), GIT_AUTHOR_NAME='push', GIT_COMMITTER_NAME='push',
                 GIT_AUTHOR_EMAIL='name@example.com', GIT_COMMITTER_EMAIL='name@example.com')
    def run(*args, data=None):
        return subprocess.run(['git', *args], env=index, input=data, text=True, capture_output=True, check=True).stdout.strip()
    run('read-tree', parent)
    blob = run('hash-object', '-w', '--stdin', data=text + '\n')
    run('update-index', '--add', '--cacheinfo', f'100644,{blob},rehearsal_new_code.py')
    commit = run('commit-tree', run('write-tree'), '-p', parent, '-m', 'new code')
    run('update-ref', 'refs/heads/main', commit)
    return commit


def machines(job, repo, bare, env, ctx, logs, part=''):
    """The four ways of new code (robot-tests.yml plays elsewhere): wait, red, green, nobody answers; pushes in between.

    part: '' = all; 'wait' = until the machines found a red test, 'go' = from their green answer on (two test machines share it)."""
    from datetime import datetime
    from tools.after_save_rehearsal import git
    from tools.ci_test_plan import PATIENCE
    runner = Path(env['RUNNER_TEMP'])
    keep = {'robot-green-sha.txt', 'robot-full-sha.txt', 'robot-cycle-safety.json', 'robot-failure-state.json', 'robot-rollback-state.json',
            'code-answer.json'}
    story = []
    def answer(sha, result, failed=()):
        (runner / 'code-answer.json').write_text(json.dumps({'form': 1, 'sha': sha, 'result': result, 'failed': list(failed), 'minutes': 12}))
    def cycle(title, mode, suite, before=None):
        for path in runner.iterdir():
            if path.name not in keep:
                shutil.rmtree(path) if path.is_dir() and not path.is_symlink() else path.unlink()
        git(repo, 'fetch', '-q', 'origin', 'main')          # what the checkout step does: the newest main
        git(repo, 'reset', '-q', '--hard', 'FETCH_HEAD')
        result = run_job(job, repo, env, ctx, logs, before=before)
        found = {step['name']: step for step in result['steps']}
        got = (found['Select current or last green code']['outputs'].get('mode'), found['Check whether the full suite is needed']['outputs'].get('suite'))
        saved = subprocess.check_output(['git', '--git-dir', str(bare), 'log', '-1', '--format=%s', 'refs/heads/main'], text=True).strip()
        ok = result['result'] == 'success' and got == (mode, suite) and saved.startswith('agent: state')
        story.append({'title': title, 'mode': got[0], 'suite': got[1], 'saved': saved, 'ok': ok})
        print(f"MACHINES {'OK' if ok else 'FAIL'}: {title} -> code {got[0]}, tests {got[1]}", flush=True)
        if not ok:
            raise AssertionError('New code story failed: ' + title)
        return found
    if part != 'go':
        first = push(bare, 'FIRST = 1')
        cycle('a push, the machines still play', 'waiting', 'waiting')
    second = push(bare, 'SECOND = 2')
    if part != 'go':
        answer(first, 'green')
        cycle('a second push, the answer is about the first', 'waiting', 'waiting')
        answer(second, 'red', ['FAIL: test_one_run_alone_says_nothing (tests.test_v6_old_code.OldCode)'])
        cycle('the machines found a failing test', 'fallback', 'red')
    if part == 'wait':
        return story
    third = []
    answer(second, 'green')
    cycle('green, and somebody pushes in the middle of this run', 'current', 'fast',
          before={'Save state': lambda: third.append(push(bare, 'THIRD = 3'))})
    if subprocess.run(['git', '--git-dir', str(bare), 'merge-base', '--is-ancestor', third[0], 'refs/heads/main']).returncode:
        raise AssertionError('The save lost the code pushed in the middle')
    cycle('the next run meets that new code', 'waiting', 'waiting')
    safety = runner / 'robot-cycle-safety.json'
    state = json.loads(safety.read_text())
    state['waiting']['since'] = datetime.fromisoformat(env['REHEARSAL_NOW']).timestamp() - PATIENCE - 60
    safety.write_text(json.dumps(state))
    cycle('nobody answered for three hours: the robot plays the tests itself', 'current', 'full')
    cycle('its own pass counts from now on', 'current', 'fast')
    return story


def rehearse(repo, products, variants=('normal', 'timeout', 'sunday', 'machines')):
    from tools.after_save_rehearsal import disposable, prepare, git
    # These two need a saved green run before them; alone, one is enough.
    if variants[0] in ('timeout', 'machines', 'wait', 'go'): variants = ('once',) + tuple(variants)
    repo = disposable(repo)
    work = repo.parent
    jobs = workflow_jobs(repo / '.github/workflows/agent.yml')
    origin = git(repo, 'remote', 'get-url', 'origin')
    if not Path(origin).is_absolute(): raise ValueError('Rehearsal requires a local source origin')
    # The sole checkout stays in place. Only a bare object store is added; it is
    # never a second test copy and cannot run application code.
    bare = work / 'workflow-origin.git'
    if not bare.exists(): subprocess.run(['git', 'init', '--bare', '-q', str(bare)], check=True)
    logs = work / 'workflow-logs'
    logs.mkdir(exist_ok=True)
    reports = []
    try:
        runner = work / 'workflow-runner'
        if runner.exists(): shutil.rmtree(runner)
        prepare(repo, products)
        key = (work / 'after-save-fixture-key').read_text()
        git(repo, 'remote', 'set-url', 'origin', str(bare))
        # Local transport only; refuse a symlinked or remote destination.
        if bare.is_symlink() or not bare.is_dir(): raise ValueError('Unsafe local origin')
        # Share immutable local objects instead of packing the entire historical
        # database for each seed. Subsequent Save blocks still push normally.
        (bare / 'objects/info/alternates').write_text(str(repo / '.git/objects') + '\n')
        # A test machine has only the newest commit. The practice GitHub must know that too: after a merge it looked for the
        # older parents when a save met a push, and the save failed (first run on GitHub, 31 Dec 2026).
        edge = repo / '.git/shallow'
        if edge.exists(): shutil.copy2(edge, bare / 'shallow')
        else: (bare / 'shallow').unlink(missing_ok=True)
        subprocess.run(['git', '--git-dir', str(bare), 'update-ref', 'refs/heads/main',
                        git(repo, 'rev-parse', 'HEAD')], check=True)
        for variant in variants:
            moment = '2026-11-29T06:30:00+00:00' if variant == 'sunday' else '2026-11-30T07:00:00+00:00'
            env = offline_environment(repo, work, moment)
            ctx = {'secrets': {'DB_KEY': key}, 'vars': {}, 'runner': {'temp': env['RUNNER_TEMP'], 'os': 'Linux'},
                   'github': {'event_name': 'workflow_dispatch', 'event': {'inputs': {'force': 'yes'}},
                              'repository': 'rehearsal/robot', 'run_id': '1', 'run_attempt': '1'},
                   'job': {'status': 'success'}}
            if variant in ('machines', 'wait', 'go'):
                reports += machines(jobs['cycle'], repo, bare, env, ctx, logs, '' if variant == 'machines' else variant)
                continue
            for cycle in range(1 if variant == 'once' else CYCLES):
                # Each hosted run has fresh temporary files. Only records
                # restored by actions/cache may survive into the next cycle.
                cached = {'robot-green-sha.txt', 'robot-full-sha.txt',
                          'robot-cycle-safety.json', 'robot-failure-state.json', 'robot-rollback-state.json'}
                for path in Path(env['RUNNER_TEMP']).iterdir():
                    if path.name not in cached:
                        if path.is_dir() and not path.is_symlink(): shutil.rmtree(path)
                        else: path.unlink()
                # A successful saved-code baseline must precede the timeout.
                before = git(repo, 'rev-parse', 'HEAD')
                result = run_job(jobs['cycle'], repo, env, ctx, logs, timeout_tests=variant == 'timeout')
                recovery_ctx = dict(ctx, needs={'cycle': result}, _failed=result['result'] == 'failure')
                if enabled(jobs['recovery_inbox'].get('if'), recovery_ctx):
                    recovery = run_job(jobs['recovery_inbox'], repo, env, ctx, logs)
                    if recovery['result'] != 'success': result['result'] = 'failure'
                result.update(variant=variant, cycle=cycle + 1, before=before, saved=git(repo, 'rev-parse', 'HEAD'))
                reports.append(result)
                if result['result'] != 'success': raise RuntimeError('Workflow rehearsal failed: ' + variant)
                remote = subprocess.check_output(['git', '--git-dir', str(bare), 'rev-parse', 'refs/heads/main'], text=True).strip()
                if remote != result['saved']:
                    raise AssertionError('Save did not reach the local origin')
                if variant == 'timeout':
                    selector = next(s for s in result['steps'] if s['name'] == 'Select current or last green code')
                    if selector['outputs'].get('mode') != 'fallback':
                        raise AssertionError('Timeout did not execute saved fallback code')
            # Exercise the real recovery shell too, as the auto-fix completion
            # event would. Empty network credentials must produce no delivery.
            recovery = run_job(jobs['recovery_inbox'], repo, env, ctx, logs)
            if recovery['result'] != 'success':
                raise RuntimeError('Recovery inbox rehearsal failed')
        (work / 'workflow-rehearsal.json').write_text(json.dumps(reports, indent=2))
        print('WORKFLOW REHEARSAL: PASS (' + ', '.join(variants) + '; 3 cycles each, machines ' + str(sum('title' in row for row in reports)) + ')', flush=True)
        return reports
    finally:
        git(repo, 'remote', 'set-url', 'origin', origin)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', required=True)
    parser.add_argument('--products')
    parser.add_argument('--variant', choices=('all', 'days', 'normal', 'timeout', 'sunday', 'machines', 'wait', 'go'), default='all')
    args = parser.parse_args(argv)
    variants = {'all': ('normal', 'timeout', 'sunday', 'machines'), 'days': ('normal', 'sunday')}.get(args.variant, (args.variant,))
    rehearse(Path(args.repo), Path(args.products or Path(args.repo).parent / 'real-products'), variants)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
