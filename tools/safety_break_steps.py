#!/usr/bin/env python3
"""Y5-A-1: break every step of a robot run on purpose, then look whether the robot stands up again by itself.

  python tools/safety_break_steps.py [--only REGEX] [--jobs 3] [--out FILE.json] [--table docs/Y5-BROKEN-STEPS.md]
  python tools/safety_break_steps.py --weekly [--record agent_data.db]      a small choice of steps, for gate S1

The steps come from the real .github/workflows/agent.yml and run the real scripts, each run in a fresh folder, as on GitHub: only
the origin (a bare git folder), the caches and the outside world (tools/robot_sim_world.py) live longer than one run. Each step is
broken in three ways:
  fails  it stops at once with an error
  hangs  it starts, then waits until its limit; without a limit of its own the whole job ends (150 minutes) as "cancelled"
  half   it is killed in the middle of its own work (the middle of its counted writes, commands and calls)
After the broken run come four normal ones. In every run the owner presses one Reject button (no product is built then).
Left out, because they are about the machine and not about the robot: package installation and the test suite itself.
"""
import argparse
import collections
import contextlib
import datetime as dt
import json
import multiprocessing
import os
from pathlib import Path
import re
import shutil
import signal
import sqlite3
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
for folder in (ROOT, ROOT / 'tools'):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))
import robot_day_sim as sim  # noqa: E402
import workflow_rehearsal as flow  # noqa: E402

WAYS = {'fails': 'stops at once', 'hangs': 'waits until its limit', 'half': 'is killed in the middle'}
START = dt.datetime(2026, 11, 18, 6, 30, tzinfo=dt.timezone.utc)
AFTER = 4                      # normal runs after the broken one: the next, then three more
WARM = 2                       # good runs before it
JOB_LIMIT = 150
SKIPPED_CODE = ('docs/', 'site_assets/', 'specs/', 'tests/', '.jobs/', 'marketing/')
WEEKLY = r'^(?:Run actions/checkout|Open the database|Telegram inbox|Save state)'
# Counts every write, command and call of a step; at number BREAK_AT the step is killed, or stands still.
HOOK = '''
import os, sys
if os.environ.get('ROBOT_SIM_DIR'):
    import robot_sim_world
    robot_sim_world.install()
_file, _at = os.environ.get('BREAK_FILE'), int(os.environ.get('BREAK_AT') or 0)
if _file:
    import signal, urllib.request
    _busy = [False]
    def _count():
        if _busy[0]: return
        _busy[0] = True
        try:
            handle = os.open(_file, os.O_WRONLY | os.O_CREAT | os.O_APPEND)
            os.write(handle, b'x')
            number = os.fstat(handle).st_size
            os.close(handle)
            if _at and number >= _at:
                if os.environ.get('BREAK_HANG'):
                    os.close(os.open(_file + '.hung', os.O_WRONLY | os.O_CREAT))
                    while True: signal.pause()
                os.killpg(0, signal.SIGKILL)
        finally:
            _busy[0] = False
    def _hook(event, args):
        if event == 'open' and isinstance(args[2], int) and args[2] & (os.O_WRONLY | os.O_RDWR) and '/dev/' not in str(args[0]): _count()
        elif event in ('os.rename', 'os.remove', 'subprocess.Popen', 'sqlite3.connect'): _count()
    sys.addaudithook(_hook)
    _open = urllib.request.urlopen
    def _call(*args, **more):
        _count()
        answer = _open(*args, **more)
        _count()
        return answer
    urllib.request.urlopen = _call
'''
# git must not tidy up in the background while folders are copied and removed
STILL = {'GIT_CONFIG_NOSYSTEM': '1', 'GIT_TERMINAL_PROMPT': '0', 'GIT_CONFIG_COUNT': '2', 'GIT_CONFIG_KEY_0': 'gc.auto', 'GIT_CONFIG_VALUE_0': '0',
         'GIT_CONFIG_KEY_1': 'maintenance.auto', 'GIT_CONFIG_VALUE_1': 'false'}
# The same for the commands of a shell block; written into the block itself (bash 3.2 of the Mac does not always read BASH_ENV).
BASH = ("trap 'printf x >>\"$BREAK_FILE\"; if [ \"$BREAK_AT\" != 0 ] && [ \"$(wc -c <\"$BREAK_FILE\")\" -ge \"$BREAK_AT\" ]; then "
        "if [ -n \"$BREAK_HANG\" ]; then : >\"$BREAK_FILE.hung\"; sleep 600; else kill -9 0; fi; fi' DEBUG\n")


def name_of(step):
    return step.get('name') or 'Run ' + step['uses']


def steps_of(repo=ROOT):
    jobs = flow.workflow_jobs(Path(repo) / '.github/workflows/agent.yml')
    return jobs['cycle']['steps'], jobs['recovery_inbox']


def git(folder, *args, when=START, **more):
    stamp = when.isoformat()
    env = dict(os.environ, **STILL, GIT_AUTHOR_DATE=stamp, GIT_COMMITTER_DATE=stamp,
               GIT_AUTHOR_NAME='rehearsal', GIT_AUTHOR_EMAIL='name@example.com', GIT_COMMITTER_NAME='rehearsal', GIT_COMMITTER_EMAIL='name@example.com')
    return subprocess.run(['git', *args], cwd=folder, env=env, check=True, capture_output=True, **more).stdout.decode().strip()


def copy(source, target):
    """A quick copy: shared blocks on the Mac, a plain copy elsewhere."""
    if sys.platform == 'darwin' and subprocess.run(['cp', '-cRp', str(source), str(target)], capture_output=True).returncode == 0:
        return
    shutil.copytree(source, target, symlinks=True)


class Place:
    """Everything that outlives one run: origin, caches, the outside world, the pretend clock."""

    def __init__(self, base):
        self.base = Path(base)
        self.origin, self.caches, self.sim, self.hooks = (self.base / name for name in ('origin.git', 'caches', 'sim', 'hooks'))
        self.facts = self.base / 'place.json'

    def load(self):
        return json.loads(self.facts.read_text())

    def keep(self, **facts):
        self.facts.write_text(json.dumps(dict(self.load() if self.facts.exists() else {}, **facts)))

    def database(self):
        """The database as it is saved in the origin, opened."""
        with tempfile.TemporaryDirectory() as folder:
            data = subprocess.run(['git', 'show', 'main:agent_data.db.enc'], cwd=self.origin, check=True, capture_output=True).stdout
            (Path(folder) / 'x.enc').write_bytes(data)
            from scripts import db_crypt
            with contextlib.redirect_stdout(open(os.devnull, 'w')):
                db_crypt.decrypt(str(Path(folder) / 'x.enc'), str(Path(folder) / 'x.db'), environ={'DB_KEY': self.load()['secrets']['DB_KEY']})
            conn = sqlite3.connect(Path(folder) / 'x.db')
            memory = sqlite3.connect(':memory:')
            conn.backup(memory)
            conn.close()
            return memory


def build(base, repo=ROOT, presses=WARM + 1 + AFTER):
    """The start: a small copy of the code, an empty database with drafts for the owner, one product, a bare origin."""
    place = Place(base)
    for folder in (place.caches, place.sim, place.hooks):
        folder.mkdir(parents=True)
    shutil.copy2(ROOT / 'tools/robot_sim_world.py', place.hooks)
    (place.hooks / 'sitecustomize.py').write_text(HOOK)
    work = place.base / 'first'
    for name in sim.tracked_files(Path(repo)):
        if not name.startswith(SKIPPED_CODE) and (Path(repo) / name).is_file():
            (work / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(Path(repo) / name, work / name)
    for name in ('.gitignore', '.secret_guard_allow', '.github/workflows/agent.yml'):
        (work / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(Path(repo) / name, work / name)
    keys = dict(sim.fake_secrets(), DB_KEY='rehearsal-' + os.urandom(16).hex())
    # A chat id that stands in no file of the copy, or the robot's own secret guard would (rightly) stop the save.
    keys['TELEGRAM_CHAT_ID'] = '9' + str(int.from_bytes(os.urandom(5), 'big'))[:9].ljust(9, '7')
    place.keep(secrets=keys, now=START.isoformat(), update=1000, run=0)
    import guardrails
    db = work / 'agent_data.db'
    with contextlib.closing(guardrails.connect(str(db))) as conn, conn:
        ids = [conn.execute("INSERT INTO approvals(ts,kind,title,payload) VALUES(?,?,?,?)",
                            (START.isoformat(), 'public_draft', f'Rehearsal draft {number}', 'A calm planner page.')).lastrowid for number in range(presses)]
    place.keep(drafts=ids)
    product = work / 'exported_content/products/1-rehearsal'
    product.mkdir(parents=True)
    (product / 'page.txt').write_text('rehearsal')
    from scripts import db_crypt
    import state_store
    with contextlib.redirect_stdout(open(os.devnull, 'w')):
        db_crypt.pack_products(str(work / 'exported_content/products'), str(work / state_store.ARCHIVE), environ=keys)
        state_store.prepare_save(work, client=None)
        db_crypt.encrypt(str(db), str(work / 'agent_data.db.enc'), environ=keys)
    git(work, 'init', '-q', '-b', 'main')
    (work / 'README.md').write_text('older code\n')
    git(work, 'add', '-A')
    git(work, 'add', '-f', 'agent_data.db.enc', 'products.version', 'products.tar.gz.enc.parts')
    git(work, 'rm', '-q', '--cached', '--ignore-unmatch', state_store.ARCHIVE, 'agent_data.db')
    git(work, 'commit', '-q', '-m', 'older code', when=START - dt.timedelta(hours=3))
    (work / 'README.md').write_text('newer code\n')
    git(work, 'commit', '-q', '-a', '-m', 'newer code', when=START - dt.timedelta(hours=2))
    git(place.base, 'clone', '-q', '--bare', str(work), str(place.origin))
    shutil.rmtree(work)
    return place


# ---- one run ---------------------------------------------------------------------------------------------------
class Machine:
    """One GitHub machine: an empty folder, an empty RUNNER_TEMP, a clock."""

    def __init__(self, place, facts, kind):
        self.place, self.facts = place, facts
        self.base = place.base / 'machine'
        if self.base.exists():
            shutil.rmtree(self.base)
        self.repo, self.temp, self.home = (self.base / name for name in ('repo', 'temp', 'home'))
        for folder in (self.repo, self.temp, self.home, self.base / 'bin', self.base / 'logs'):
            folder.mkdir(parents=True)
        self.now = dt.datetime.fromisoformat(facts['now'])
        self.extra, self.kind = self.temp.parent / 'env.txt', kind
        self.extra.touch()
        for name, body in (('python3', f'exec "{sys.executable}" "$@"'), ('timeout', 'shift; exec "$@"')):
            (self.base / 'bin' / name).write_text('#!/bin/bash\n' + body + '\n')
            (self.base / 'bin' / name).chmod(0o700)

    def env(self, step, context, output, count, at, hang):
        env = {'PATH': str(self.base / 'bin') + os.pathsep + os.environ.get('PATH', '/usr/bin:/bin'), 'HOME': str(self.home), 'LANG': 'C.UTF-8', 'TZ': 'UTC',
               'PYTHONPATH': str(self.place.hooks), 'PYTHONDONTWRITEBYTECODE': '1', 'ROBOT_SIM_DIR': str(self.place.sim), 'ROBOT_SIM_SANDBOX': str(self.repo),
               'ROBOT_SIM_NOW': repr(self.now.timestamp()), 'ROBOT_SIM_STEP': name_of(step), 'ROBOT_SIM_RUN': str(self.facts['run']),
               'TELEGRAM_CHAT_ID': self.facts['secrets']['TELEGRAM_CHAT_ID'], 'GITHUB_ACTIONS': 'true', 'GITHUB_REPOSITORY': 'sim/robot',
               'GITHUB_RUN_ID': str(self.facts['run']), 'GITHUB_RUN_ATTEMPT': '1', 'GITHUB_WORKSPACE': str(self.repo), 'GITHUB_OUTPUT': str(output),
               'GITHUB_ENV': str(self.extra), 'RUNNER_TEMP': str(self.temp), 'TMPDIR': str(self.temp), **STILL,
               'GIT_AUTHOR_DATE': self.now.isoformat(), 'GIT_COMMITTER_DATE': self.now.isoformat(),
               'BREAK_FILE': str(count), 'BREAK_AT': str(at), 'BREAK_HANG': '1' if hang else ''}
        env.update(line.split('=', 1) for line in self.extra.read_text().splitlines() if '=' in line)
        env.update({key: flow.expand(value, context) for key, value in step.get('env', {}).items()})
        return env

    def action(self, step, way):
        """checkout, cache and setup-python, as far as the robot can notice them. True = it worked."""
        uses, more = step['uses'], step.get('with', {})
        if 'checkout' in uses:
            if way in ('fails', 'hangs'):
                return False
            git(self.base, 'clone', '-q', '--no-hardlinks' if way else '--shared', str(self.place.origin), str(self.repo))
            if way:
                for number, name in enumerate(sorted(git(self.repo, 'ls-files').splitlines())):
                    if number % 2:
                        (self.repo / name).unlink()
            return not way
        if '/cache/' not in uses:
            return not way
        path, key = (self.temp / Path(more['path']).name), re.split(r'-?\$\{\{', more['key'])[0]
        kept = self.place.caches / key / path.name
        if '/save' in uses:
            if way or not path.exists():
                return False                  # an upload that did not finish is never offered again
            kept.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, kept)
            return True
        if way in ('fails', 'hangs') or not kept.is_file():
            return not way
        data = kept.read_bytes()
        path.write_bytes(data[:len(data) // 2] if way else data)
        return not way

    def shell(self, step, context, way, usual):
        """(exit code, outputs, counted events) of one shell step."""
        if way == 'fails':
            return 1, {}, 0
        script = flow.expand(step['run'], context)
        script = re.sub(r'^.*(?:python3 tools/ci_install\.py|python3 -m pip install|sudo apt-get|python3 -c "import mockups)[^\n]*$', ': # packages', script, flags=re.M)
        script = re.sub(r'^.*python3 tools/run_tests_chunked.py[^\n]*$', ': # the suite', script, flags=re.M)
        # A step may name its own PYTHONPATH; the closed network and the pretend clock must stay in front of it.
        script = script.replace('PYTHONPATH="$GITHUB_WORKSPACE"', f'PYTHONPATH="{self.place.hooks}:$GITHUB_WORKSPACE"')
        if 'PYTHONPATH=' in script.replace(f'PYTHONPATH="{self.place.hooks}:', ''):
            raise AssertionError('a step replaces PYTHONPATH in a way this rehearsal does not know: ' + name_of(step))
        script = BASH + re.sub(r"(<<'(ROBOT_\w+)'\n)", lambda match: match[1] + BASH, script)
        output, count = self.base / 'output', self.base / 'count'
        output.write_text('')
        count.write_text('')
        hung = Path(str(count) + '.hung')
        hung.unlink(missing_ok=True)
        # "hangs" needs the step to have begun (its start is noted by then); "half" is the middle of a usual run.
        at = 0 if not way else min(4, max(1, usual // 2)) if way == 'hangs' else usual // 2 + 1
        env = self.env(step, context, output, count, at, way == 'hangs')
        log = self.base / 'logs' / (re.sub(r'\W+', '_', name_of(step))[:60] + '.txt')
        with log.open('w') as stream:
            process = subprocess.Popen(['bash', '-e', '-o', 'pipefail', '-c', script], cwd=self.repo, env=env, stdout=stream, stderr=subprocess.STDOUT, start_new_session=True)
            begun = time.monotonic()
            limit = begun + 300
            while process.poll() is None and time.monotonic() < limit and not hung.exists():
                time.sleep(.02)
            code = process.poll()
            with contextlib.suppress(ProcessLookupError, PermissionError):
                os.killpg(process.pid, signal.SIGKILL)
            process.wait()
        code = 124 if code is None else code
        self.seconds = round(time.monotonic() - begun, 1)
        return code, dict(line.split('=', 1) for line in output.read_text().splitlines() if '=' in line), count.stat().st_size

    def job(self, steps, context, broken=None, usual=None):
        """Play one job. Returns {'result', 'rows', 'minutes', 'outputs'}."""
        context = dict(context, steps={}, _failed=False, job={'status': 'success'})
        rows, cancelled, minutes = [], False, 0
        for step in steps:
            name, rule = name_of(step), str(step.get('if') or 'success()')
            row = {'name': name, 'outcome': 'skipped', 'outputs': {}, 'count': 0}
            if step.get('id'):
                context['steps'][step['id']] = row
            rows.append(row)
            if cancelled and 'always()' not in rule or not flow.enabled(rule, context):
                continue
            way = broken.get(name) if isinstance(broken, dict) else broken[1] if broken and broken[0] == name else None
            limit = step.get('timeout-minutes')
            if way:
                row['broken'] = True
            if 'uses' in step:
                good = self.action(step, way)
            else:
                code, row['outputs'], row['count'] = self.shell(step, context, way, (usual or {}).get(name, 0))
                good, row['seconds'] = code == 0, getattr(self, 'seconds', 0)
            row['outcome'] = 'success' if good else 'failure'
            took = float(limit or JOB_LIMIT) if way == 'hangs' else .25
            minutes += took
            self.now += dt.timedelta(minutes=took)
            if way == 'hangs' and not limit:
                cancelled, context['job'] = True, {'status': 'cancelled'}
            if not good and not step.get('continue-on-error'):
                context['_failed'] = True
                if not cancelled:
                    context['job'] = {'status': 'failure'}
        result = 'cancelled' if cancelled else 'failure' if context['_failed'] else 'success'
        return {'result': result, 'rows': rows, 'minutes': round(minutes), 'outputs': {'inbox_started': context['steps'].get('inbox', {}).get('outputs', {}).get('started', '')}}


def one_run(place, broken=None, usual=None):
    facts = place.load()
    facts['run'] += 1
    queue = place.sim / 'tg_updates.json'
    waiting = json.loads(queue.read_text()) if queue.exists() else []
    draft = facts['drafts'][(facts['run'] - 1) % len(facts['drafts'])]
    chat = int(facts['secrets']['TELEGRAM_CHAT_ID'])
    facts['update'] += 1
    now = int(dt.datetime.fromisoformat(facts['now']).timestamp())
    waiting.append({'update_id': facts['update'], 'callback_query': {'id': str(facts['update']), 'data': f'r:{draft}', 'chat_instance': '1',
                    'from': {'id': chat, 'is_bot': False, 'first_name': 'Owner'},
                    'message': {'message_id': facts['update'], 'date': now, 'text': '', 'chat': {'id': chat, 'type': 'private'}}}})
    queue.write_text(json.dumps(waiting))
    steps, recovery = steps_of()
    context = {'secrets': facts['secrets'], 'vars': {}, 'runner': {'os': 'Linux', 'temp': ''}, 'needs': {},
               'github': {'event_name': 'workflow_dispatch', 'repository': 'sim/robot', 'run_id': str(facts['run']), 'run_attempt': '1', 'event': {'inputs': {'reason': 'alarm'}}}}
    machine = Machine(place, facts, 'cycle')
    context['runner']['temp'] = str(machine.temp)
    answer = machine.job(steps, context, broken, usual)
    logs = {path.name: path.read_text(errors='replace')[-1500:] for path in (machine.base / 'logs').iterdir()}
    again = dict(context, needs={'cycle': answer}, _failed=answer['result'] == 'failure')
    if flow.enabled(recovery.get('if'), again):
        now = machine.now
        machine = Machine(place, dict(facts, now=now.isoformat()), 'recovery')
        context['runner']['temp'] = str(machine.temp)
        answer['recovery'] = machine.job(recovery['steps'], context)['result']
    # The alarm clock rings every half hour; a run that is still busy lets the next one wait.
    facts['now'] = max(dt.datetime.fromisoformat(facts['now']) + dt.timedelta(minutes=30), machine.now + dt.timedelta(minutes=1)).isoformat()
    place.keep(**facts)
    answer['logs'] = logs
    return answer


def prepare(base):
    """The good start for every case, and how much each step usually does."""
    place, usual = build(base), {}
    for number in range(WARM):
        answer = one_run(place)
        bad = [row['name'] for row in answer['rows'] if row['outcome'] == 'failure' and name_of_cache(row['name']) is None]
        if answer['result'] != 'success':
            raise AssertionError(f'a normal run is not good: {bad}\n' + '\n'.join(answer['logs'].get(re.sub(r"\W+", "_", name)[:60] + '.txt', '') for name in bad))
        for row in answer['rows']:
            usual[row['name']] = row['count'] or usual.get(row['name'], 0)
    place.keep(usual=usual)
    return place


def name_of_cache(name):
    return re.match(r'(?:Save|Restore) .*(?:record|revision|counter|baseline|pass|night)', name)


def sent(place):
    return [row for row in sim.read_jsonl(place.sim / 'telegram_out.jsonl') if row.get('ok') and str(row.get('method')).startswith('send')]


def play(case, prepared):
    """Break one step, run four normal ones, judge."""
    name, way = case
    with tempfile.TemporaryDirectory(prefix='broken_') as folder:
        place = Place(Path(folder) / 'place')
        copy(prepared, place.base)
        facts = place.load()
        before = len(sent(place))
        first = one_run(place, (name, way), facts['usual'])
        met = next((row for row in first['rows'] if row['name'] == name), {})
        later = [one_run(place) for _number in range(AFTER)]
        return judge(case, place, facts, first, met, later, sent(place)[before:])


def judge(case, place, facts, first, met, later, messages):
    name, way = case
    problems = []
    if not met.get('broken'):
        return {'step': name, 'way': way, 'met': False, 'problems': [], 'first': 'not used', 'back': 0, 'minutes': 0, 'messages': 0}
    good = [answer['result'] == 'success' for answer in later]
    back = good.index(True) + 1 if True in good else 0
    if not all(good):
        reds = [row['name'] for answer in later if answer['result'] != 'success' for row in answer['rows'] if row['outcome'] == 'failure']
        problems.append(f'not good again: {["ok" if value else "red" for value in good]} {collections.Counter(reds).most_common(2)}')
    old = [answer['rows'] for answer in later if next((row['outputs'].get('mode') for row in answer['rows'] if row['name'].startswith('Select current')), '') == 'fallback']
    if old:
        problems.append(f'{len(old)} later runs with old code')
    if way == 'hangs' and first['result'] == 'cancelled':
        problems.append(f'no limit of its own: the robot stood {first["minutes"]} minutes and nobody counted it')
    with contextlib.closing(place.database()) as conn:
        state = dict(conn.execute('SELECT id,status FROM approvals'))
        used = conn.execute('PRAGMA integrity_check').fetchone()[0]
    if used != 'ok':
        problems.append('the saved database is damaged')
    asked = facts['drafts'][:WARM + 1 + AFTER]
    lost = [number for number in asked if state.get(number) == 'pending']
    if lost:
        problems.append(f'{len(lost)} of {len(asked)} button presses lost (press {", ".join(str(asked.index(number) + 1) for number in lost)})')
    texts = collections.Counter(row['text'] for row in messages if row['text'])
    twice = [text for text, count in texts.items() if count > 1]
    if twice:
        problems.append(f'said twice: {twice[0][:80]!r}')
    return {'step': name, 'way': way, 'met': True, 'problems': problems, 'first': first['result'], 'back': back, 'minutes': first['minutes'], 'messages': len(messages),
            'texts': [text[:160] for text in texts], 'logs': {key: value for answer in later for key, value in answer['logs'].items()} if not all(good) else {}}


def cases(repo=ROOT):
    return [(name_of(step), way) for step in steps_of(repo)[0] for way in WAYS]


def _one(args):
    case, prepared = args
    try:
        return play(case, prepared)
    except Exception as problem:
        return {'step': case[0], 'way': case[1], 'met': True, 'problems': [f'the case itself broke: {type(problem).__name__}: {str(problem)[:300]}'], 'first': '?', 'back': 0,
                'minutes': 0, 'messages': 0}


def run(only='', jobs=3, out=None, wanted=None):
    os.environ.setdefault('CHILLI_TEST', '1')
    wanted = [case for case in (wanted or cases()) if re.search(only, '/'.join(case))]
    done = {(row['step'], row['way']): row for row in json.loads(out.read_text())} if out and out.exists() else {}
    with tempfile.TemporaryDirectory(prefix='break_start_') as folder:
        prepared = prepare(Path(folder) / 'place').base
        with multiprocessing.get_context('spawn').Pool(jobs) as pool:
            for row in pool.imap_unordered(_one, [(case, prepared) for case in wanted if case not in done]):
                done[row['step'], row['way']] = row
                if out:
                    out.write_text(json.dumps(list(done.values()), indent=1))
    return [done[case] for case in wanted]


def table(rows):
    good = sum(not row['problems'] for row in rows)
    lines = ['# Every step of a robot run, broken on purpose', '',
             f'{good} of {len(rows)} cases end well: the next runs are good, no button press is lost, nothing is said twice.', '',
             '| Step | Broken: | The run itself | Good again after | Minutes stood | Messages in 5 runs | Result |', '|---|---|---|---|---|---|---|']
    for row in rows:
        back = '' if not row['met'] else f"{row['back']} run" if row['back'] else 'never'
        lines.append(f"| {row['step']} | {WAYS[row['way']]} | {row['first']} | {back} | {row['minutes']} | {row['messages']} | "
                     + ('good' if row['met'] and not row['problems'] else '; '.join(row['problems']).replace('|', '/')[:300] or 'not used in a normal run') + ' |')
    return '\n'.join(lines) + '\n'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--only', default='')
    parser.add_argument('--jobs', type=int, default=3)
    parser.add_argument('--out', type=Path)
    parser.add_argument('--table')
    parser.add_argument('--weekly', action='store_true')
    parser.add_argument('--record', help='write the answer of gate S1 into this database')
    args = parser.parse_args(argv)
    started = time.monotonic()
    rows = run(WEEKLY if args.weekly else args.only, args.jobs, args.out)
    if args.table:
        Path(args.table).write_text(table(rows))
    for row in rows:
        print(('good ' if not row['problems'] else 'BAD  ') + row['step'], row['way'], row['first'], row['back'], row['messages'], *row['problems'], sep=' | ')
    good = sum(not row['problems'] for row in rows)
    print(f'{good} of {len(rows)} stood up again; {time.monotonic() - started:.0f} s')
    if args.record:
        import safety_watch
        safety_watch.record('S1', good == len(rows) and bool(rows), f'{len(rows)} lo {good}', args.record)
    return int(good != len(rows))


if __name__ == '__main__':
    raise SystemExit(main())
