#!/usr/bin/env python3
"""V6-K-1, plan B: when GitHub does not start the robot any more, this Mac makes the same runs.

  python3 tools/plan_b.py --home ~/ChilliPlanB check          what is ready, what is missing (starts nothing)
  python3 tools/plan_b.py --home ~/ChilliPlanB run            one robot run
  python3 tools/plan_b.py --home ~/ChilliPlanB run --every 30 a run every 30 minutes, until Ctrl+C; then it hands back
  python3 tools/plan_b.py --home ~/ChilliPlanB back           give the work back to GitHub

It has no steps of its own: it reads .github/workflows/agent.yml and does the robot's steps in the same order with the
same guards. Nothing is done twice, because:
 - the alarm clock is told "the Mac works" first; GitHub runs then stand down by themselves (always_on.py gate);
 - it starts only from the newest saved state. When the newest state cannot be read, it does not start;
 - it stops when somebody else saved a newer state meanwhile; it never overwrites and never forces a push;
 - it hands back only after its own last state is saved.
Keys come from the Mac's Keychain (service "chilli-gavva", account = the name of the secret) or from the environment.
They are never printed and never written to a file.
"""
import argparse
import datetime as dt
import fcntl
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = '.github/workflows/agent.yml'
REPOSITORY = 'https://github.com/raj533125raj/chilli-gavva.git'
SERVICE = 'chilli-gavva'
NEEDED = ('DB_KEY', 'TELEGRAM_BOT_TOKEN', 'TELEGRAM_CHAT_ID', 'GITHUB_TOKEN')
GUARDS = ('tests.test_r22_markdown_currency', 'tests.test_secret_guard', 'tests.test_autofix_control_copy')
STATE = ('agent_data.db.enc', 'products.version', 'products.tar.gz.enc.parts', 'web/data/status.json', '.scheduler_locks')
# The robot's work, in the order of the workflow. Everything else there is about the GitHub machine itself.
STEPS = ('Restore verified products snapshot', 'Open the database', 'Unpack private products', 'Run scheduled recipe (if slot matches now)',
         'Run one agent cycle', 'Telegram inbox (buttons, commands, new draft alerts, daily report)', 'Export approved content',
         'Check for approved product builds', 'Build product files from approved drafts', 'Pack private products',
         'Gumroad autolist and free traffic', 'Save state')


class Stop(Exception):
    """A reason not to run, in words for a person."""


class Later(Stop):
    """A reason that goes away by itself (no internet, GitHub busy, the Mac slept): with --every the next try comes by itself."""


QUIET = 600        # seconds without a heartbeat after which GitHub may be about to take over (the clock forgets the Mac after 12 minutes)


# ---- the workflow file ---------------------------------------------------------------------------------------
def steps_of(text):
    """[{'name', 'id', 'if', 'env', 'run', 'minutes', 'may_fail'}] of the cycle job (the few forms that agent.yml uses)."""
    found, block, key = [], None, None
    for line in text.splitlines():
        if re.match(r'      - (?:name|uses):', line):
            block, key = {'name': '', 'id': '', 'if': '', 'env': {}, 'run': '', 'minutes': 10.0, 'may_fail': False}, None
            found.append(block)
            line = line.replace('- ', '  ', 1)
        if block is None or not line.strip():
            if key == 'run' and block:
                block['run'] += '\n'
            continue
        depth = len(line) - len(line.lstrip())
        if depth < 8:
            if not line.lstrip().startswith('#'):
                block, key = None, None
            continue
        if key == 'run' and depth >= 10:
            block['run'] += line[10:] + '\n'
        elif line.lstrip().startswith('#'):
            continue
        elif depth == 8:
            key, _colon, value = line.strip().partition(':')
            value = value.strip()
            if key == 'run':
                block['run'] = '' if value == '|' else value + '\n'
                key = 'run' if value == '|' else None
            elif key in ('name', 'id', 'if'):
                block[key] = value
            elif key == 'timeout-minutes':
                block['minutes'] = float(value)
            elif key == 'continue-on-error':
                block['may_fail'] = value == 'true'
        elif key == 'env' and depth == 10:
            name, _colon, value = line.strip().partition(':')
            block['env'][name] = value.strip().strip('\'"')
    return found


def value_of(expression, known):
    """The value of one GitHub expression. `known(path)` answers names such as secrets.DB_KEY; anything else is refused."""
    parts = re.findall(r"'(?:[^']|'')*'|&&|\|\||==|!=|!|\(|\)|[\w.-]+|\S", expression)
    place = [0]

    def peek():
        return parts[place[0]] if place[0] < len(parts) else None

    def take():
        place[0] += 1
        return parts[place[0] - 1]

    def one():
        part = take() if peek() else None
        if part == '!':
            return not one()
        if part == '(':
            inner = either()
            if peek() != ')':
                raise Stop(f'cannot read the workflow expression: {expression}')
            take()
            return inner
        if part and part[0] == "'":
            return part[1:-1].replace("''", "'")
        if part and re.fullmatch(r'[A-Za-z_][\w.-]*', part):
            if peek() == '(':
                take()
                if peek() != ')':
                    raise Stop(f'cannot read the workflow expression: {expression}')
                take()
                return known(part + '()')
            return known(part)
        raise Stop(f'cannot read the workflow expression: {expression}')

    def same():
        left = one()
        while peek() in ('==', '!='):
            sign, right = take(), one()
            left = (left == right) if sign == '==' else (left != right)
        return left

    def both():
        left = same()
        while peek() == '&&':
            take()
            right = same()
            left = right if left else left
        return left

    def either():
        left = both()
        while peek() == '||':
            take()
            right = both()
            left = left if left else right
        return left
    answer = either()
    if peek() is not None:
        raise Stop(f'cannot read the workflow expression: {expression}')
    return answer


def fill(text, known):
    def put(match):
        value = value_of(match[1], known)
        return {True: 'true', False: 'false', None: ''}.get(value, value) if isinstance(value, bool) or value is None else str(value)
    return re.sub(r'\$\{\{\s*(.*?)\s*\}\}', put, text)


# ---- keys, clock, state ----------------------------------------------------------------------------------------
def keychain(name):
    """One key from the environment or the Keychain; '' when it is not there."""
    if os.environ.get(name):
        return os.environ[name]
    if not shutil.which('security'):
        return ''
    done = subprocess.run(['security', 'find-generic-password', '-s', SERVICE, '-a', name, '-w'], capture_output=True, text=True)
    return done.stdout.strip() if done.returncode == 0 else ''


def git(folder, *args, check=True):
    done = subprocess.run(['git', *args], cwd=folder, capture_output=True, text=True, env=dict(os.environ, GIT_TERMINAL_PROMPT='0'))
    if check and done.returncode:
        raise Stop(f'git {args[0]} did not work')          # its own text may contain an address with a key
    return done.stdout.strip() if done.returncode == 0 else None


class Desk:
    """The Mac's own folder for plan B: a clone of the robot, a note of its own last save, the lock."""

    def __init__(self, home, repository=REPOSITORY, key=keychain, clock=None, say=print):
        self.home, self.repository, self.key, self.say = Path(home).expanduser(), repository, key, say
        self.robot, self.note = self.home / 'robot', self.home / 'plan-b.json'
        if clock is None:
            sys.path.insert(0, str(ROOT))
            import always_on as clock
        self.clock, self.now, self.last_beat = clock, time.time, time.time()

    def ask_clock(self, call, *args, **more):
        address, secret = self.key('ALWAYS_ON_URL'), self.key('ALWAYS_ON_SECRET')
        return getattr(self.clock, call)(*args, url=address, secret=secret, **more) if address and secret else None

    def mine(self):
        try:
            return json.loads(self.note.read_text())
        except (OSError, ValueError):
            return {}

    def remember(self, **facts):
        rows = dict(self.mine(), **facts)
        fresh = self.note.with_suffix('.new')
        fresh.write_text(json.dumps(rows, indent=1))
        fresh.replace(self.note)

    def missing(self):
        return [name for name in NEEDED if not self.key(name)] + [name for name in ('git', 'openssl', 'bash', 'pdftoppm') if not shutil.which(name)]

    def github_is_quiet(self, sure=False):
        """Tell the clock that the Mac works; Stop when a GitHub run is going on or the clock does not answer."""
        if self.ask_clock('heartbeat') is None:
            if sure:
                return
            raise Later('the alarm clock does not answer, so GitHub runs cannot be told to wait. Switch the workflow off on GitHub, then add --github-is-off')
        state = self.ask_clock('status') or {}
        if state.get('run_in_progress') is not False and not sure:
            raise Later('a GitHub run may be going on; try again in a few minutes')

    def newest_state(self):
        """Bring the clone to the newest saved state. Unsaved work of this Mac is saved first or stops everything."""
        if not (self.robot / '.git').is_dir():
            self.home.mkdir(parents=True, exist_ok=True)
            git(self.home, 'clone', '-q', '--filter=blob:none', '--depth=50', '--branch', 'main', self.repository, str(self.robot))
            git(self.robot, 'config', 'user.name', 'chilli-gavva-bot')
            git(self.robot, 'config', 'user.email', 'chilli-gavva-bot@users.noreply.github.com')
            return
        if git(self.robot, 'fetch', '-q', '--depth=50', 'origin', '+refs/heads/main:refs/remotes/origin/main', check=False) is None:
            # Only the maker of the newest state may go on without GitHub: this Mac, when nobody else ran since.
            if not self.mine().get('saved') or self.mine()['saved'] != git(self.robot, 'rev-parse', 'HEAD'):
                raise Later('GitHub cannot be reached and the state here may be old. An old state would sell or post twice')
            return
        if self.unsaved():
            self.save_waiting()
        git(self.robot, 'checkout', '-q', '-f', '-B', 'main', 'origin/main')

    def unsaved(self):
        return int(git(self.robot, 'rev-list', '--count', 'origin/main..HEAD') or 0)

    def save_waiting(self):
        """Runs that were saved on this Mac while GitHub was away go to GitHub in one plain push."""
        base = git(self.robot, 'merge-base', 'HEAD', 'origin/main', check=False)
        if base != git(self.robot, 'rev-parse', 'origin/main'):
            raise Stop('both this Mac and GitHub saved a new state. Nothing was overwritten; Claude must look at it')
        git(self.robot, 'push', '-q', 'origin', 'HEAD:main')
        git(self.robot, 'fetch', '-q', '--depth=50', 'origin', '+refs/heads/main:refs/remotes/origin/main')

    # ---- sleep and power cut
    def beat_once(self):
        if self.ask_clock('heartbeat') is not None:
            self.last_beat = self.now()

    def still_mine(self):
        """After a sleep or a long time without internet: Later when GitHub took the work over meanwhile. Asked before every step."""
        if self.now() - self.last_beat < QUIET or not self.key('ALWAYS_ON_URL'):
            return
        self.beat_once()
        state = self.ask_clock('status') or {}
        seen = git(self.robot, 'ls-remote', 'origin', 'refs/heads/main', check=False)
        moved = seen and seen.split()[0] != git(self.robot, 'rev-parse', 'origin/main')
        if state.get('run_in_progress') or moved:
            # Like a GitHub run that died: the newer state counts, the robot's own checks find what was half done.
            self.remember(open=False, steps={}, given_up=dt.datetime.now(dt.timezone.utc).isoformat())
            raise Later('the Mac was away for a while and GitHub took over. This run ends here, nothing is saved over the newer state')

    def cut_run(self):
        """The journal of a run that a power cut ended, when its work on this disk is still the newest and whole; otherwise {}."""
        note = self.mine()
        if not note.get('open') or not note.get('base') or not (self.robot / '.git').is_dir():
            return {}
        git(self.robot, 'fetch', '-q', '--depth=50', 'origin', '+refs/heads/main:refs/remotes/origin/main', check=False)
        if git(self.robot, 'rev-parse', 'origin/main') != note.get('remote'):
            return {}
        (self.robot / '.git/index.lock').unlink(missing_ok=True)      # left by the cut; the lock of plan B says nobody else is here
        database = self.robot / 'agent_data.db'
        if database.is_file():
            import sqlite3
            try:
                conn = sqlite3.connect(database)
                try:
                    whole = conn.execute('PRAGMA quick_check').fetchone()[0] == 'ok'
                finally:
                    conn.close()
            except sqlite3.Error:
                whole = False
            if not whole:
                return {}
        return note.get('steps') or {}

    # ---- one run
    def guards(self):
        done = subprocess.run([sys.executable, '-m', 'unittest', *GUARDS], cwd=self.robot, capture_output=True, text=True, timeout=300,
                              env={'PATH': os.environ['PATH'], 'HOME': str(self.home), 'CHILLI_TEST': '1', 'PYTHONPATH': os.pathsep.join(('.', 'tests'))})
        if done.returncode:
            raise Stop('a safety test of the saved code is red, so this code does not run')

    def play(self, wanted=STEPS, done=None):
        """{step name: 'success' | 'failure' | 'skipped'}: the workflow's own steps, one after the other."""
        steps = {step['name']: step for step in steps_of((self.robot / WORKFLOW).read_text())}
        lost = [name for name in wanted if name not in steps]
        if lost:
            raise Stop('the workflow changed, plan B does not know it any more: ' + ', '.join(lost))
        outputs, results, broken = {'gate': {'run': 'true'}}, {}, False
        with tempfile.TemporaryDirectory(prefix='plan-b-') as temp:
            temp = Path(temp)
            tools = temp / 'bin'
            tools.mkdir()
            for name, body in (('python3', f'exec "{sys.executable}" "$@"'), ('timeout', 'limit="${1%s}"; shift; exec perl -e \'alarm shift; exec @ARGV\' "$limit" "$@"')):
                if name == 'python3' or not shutil.which(name):
                    (tools / name).write_text('#!/bin/bash\n' + body + '\n')
                    (tools / name).chmod(0o700)

            def known(path):
                kind, _dot, rest = path.partition('.')
                if kind in ('secrets', 'vars'):
                    return self.key(rest)
                if path.startswith('github.event.inputs.'):
                    return ''
                if kind == 'steps':
                    step, _dot, field = rest.partition('.')
                    return results_by_id.get(step, '') if field == 'outcome' else outputs.get(step, {}).get(field.removeprefix('outputs.'), '')
                if path in ('always()', 'cancelled()', 'failure()', 'success()'):
                    return {'always()': True, 'cancelled()': False, 'failure()': broken, 'success()': not broken}[path]
                raise Stop(f'plan B does not know "{path}" in the workflow')
            results_by_id = {}
            for name, (result, values) in (done or {}).items():        # a run that was cut goes on where it stopped
                if name in wanted:
                    results[name], results_by_id[steps[name]['id']], outputs[steps[name]['id']] = result, result, values
                    broken = broken or (result == 'failure' and not steps[name]['may_fail'])
            extra = temp / 'env'
            extra.touch()
            for name in wanted:
                if name in results:
                    continue
                self.still_mine()
                step = steps[name]
                rule = re.sub(r'^\$\{\{\s*|\s*\}\}$', '', step['if']) or 'success()'
                on = value_of(rule, known) and (not broken or re.search(r'(?:always|cancelled|failure)\(\)', rule))
                if not on:
                    results[name] = 'skipped'
                    continue
                out = temp / 'out'
                out.write_text('')
                env = {key: os.environ[key] for key in ('PATH', 'LANG', 'TMPDIR') if key in os.environ}
                env.update(HOME=str(self.home), PATH=f"{tools}{os.pathsep}{env.get('PATH', '')}", RUNNER_TEMP=str(temp), GITHUB_OUTPUT=str(out), GITHUB_ENV=str(extra),
                           GITHUB_WORKSPACE=str(self.robot), GITHUB_REPOSITORY=re.sub(r'^https://github\.com/|\.git$', '', self.repository), TZ='UTC',
                           GIT_TERMINAL_PROMPT='0')
                env.update(line.split('=', 1) for line in extra.read_text().splitlines() if '=' in line)
                env.update({key: fill(value, known) for key, value in step['env'].items()})
                try:
                    code = subprocess.run(['bash', '-e', '-o', 'pipefail', '-c', fill(step['run'], known)], cwd=self.robot, env=env, timeout=step['minutes'] * 60,
                                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode
                except subprocess.TimeoutExpired:
                    code = 124
                results[name] = 'success' if code == 0 else 'failure'
                results_by_id[step['id']] = results[name]
                outputs[step['id']] = dict(line.split('=', 1) for line in out.read_text().splitlines() if '=' in line)
                broken = broken or (code != 0 and not step['may_fail'])
                self.remember(steps=dict(self.mine().get('steps') or {}, **{name: [results[name], outputs[step['id']]]}))
                self.say(f"{dt.datetime.now():%H:%M} {results[name]:8} {name}")
        return results

    def run(self, sure=False, wanted=STEPS):
        lost = self.missing()
        if lost:
            raise Stop('missing on this Mac: ' + ', '.join(lost))
        self.home.mkdir(parents=True, exist_ok=True)
        with open(self.home / 'plan-b.lock', 'w') as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                raise Stop('plan B is already running in another window') from None
            self.github_is_quiet(sure)
            done = threading.Event()

            self.last_beat = self.now()

            def beat():        # the clock forgets the Mac after 12 minutes
                while not done.wait(240):
                    # After a sleep still_mine() must see the gap first.
                    if self.now() - self.last_beat < QUIET:
                        self.beat_once()
            thread = threading.Thread(target=beat, daemon=True)
            thread.start()
            try:
                cut = self.cut_run()
                if cut:
                    self.say('the last run was cut; it goes on where it stopped')
                    before = self.mine()['base']
                else:
                    self.newest_state()
                self.guards()
                if not cut:
                    before = git(self.robot, 'rev-parse', 'HEAD')
                    # from here on something may have been sold or posted
                    self.remember(open=True, steps={}, base=before, remote=git(self.robot, 'rev-parse', 'origin/main'))
                results = self.play(wanted, cut) if cut else self.play(wanted)
                saved = results.get('Save state') == 'success' or git(self.robot, 'rev-parse', 'HEAD') != before
                if not saved:
                    raise Stop('the run could not be saved. Do not start another run; Claude must look at the folder ' + str(self.robot))
                self.remember(open=False, steps={}, saved=git(self.robot, 'rev-parse', 'HEAD'), when=dt.datetime.now(dt.timezone.utc).isoformat())
                return results
            finally:
                done.set()
                thread.join()

    def back(self):
        """GitHub takes over again, once everything of this Mac is saved there."""
        if self.mine().get('open'):
            raise Stop('the last run on this Mac was not saved. GitHub must not start from an older state; Claude must look first')
        if (self.robot / '.git').is_dir():
            if git(self.robot, 'fetch', '-q', '--depth=50', 'origin', '+refs/heads/main:refs/remotes/origin/main', check=False) is None:
                raise Stop('GitHub cannot be reached yet; the last state is still only on this Mac')
            if self.unsaved():
                self.save_waiting()
        if self.key('ALWAYS_ON_URL') and self.ask_clock('heartbeat', stopping=True) is None:
            raise Stop('everything is saved, but the alarm clock does not answer. It takes over by itself after 12 minutes')


def move(source, target):
    """The robot moves to a new, empty repository when GitHub closed the account (Y5-F-3). `source`: a folder with the newest saved state.

    The new place gets one first commit with everything that is saved in git today. The old history stays behind: plan B's folder has only
    a part of it, and a push of a part is refused. Nothing in the source folder changes."""
    source = Path(source).expanduser()
    if not (source / '.git').exists() and not (source / 'HEAD').is_file():
        raise Stop('there is no copy of the robot in ' + str(source))
    there = git(source, 'ls-remote', target, check=False)
    if there is None:
        raise Stop('the new place does not answer')
    if there:
        raise Stop('the new place is not empty. Nothing was changed')
    wanted = [name for name in STATE[:3] if git(source, 'ls-tree', 'HEAD', '--', name)]
    if STATE[0] not in wanted:
        raise Stop('the copy has no saved database')
    tree = git(source, 'rev-parse', 'HEAD^{tree}')
    who = ('-c', 'user.name=chilli-gavva-bot', '-c', 'user.email=chilli-gavva-bot@users.noreply.github.com')
    first = git(source, *who, 'commit-tree', tree, '-m', 'The robot moves in')
    git(source, 'push', '-q', target, first + ':refs/heads/main')
    if git(source, 'ls-remote', target, 'refs/heads/main').split()[0] != first:
        raise Stop('the new place did not keep the state')
    return first


def keep_going(desk, every, sure=False, wait=time.sleep, rounds=None):
    """A run every so many minutes. What goes away by itself never ends the program; what a person must see does."""
    made = 0
    while rounds is None or made < rounds:
        made += 1
        try:
            desk.run(sure)
        except Later as why:
            desk.say(f'{dt.datetime.now():%H:%M} waits: {why}')
        wait(max(5, every) * 60)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--home', default='~/ChilliPlanB')
    parser.add_argument('--github-is-off', action='store_true', help='only when you switched the workflow off on GitHub yourself')
    parser.add_argument('--every', type=int, help='minutes between two runs')
    parser.add_argument('what', choices=('check', 'run', 'back', 'move'))
    parser.add_argument('--repository', default=REPOSITORY, help='where the robot is saved; another address after a move')
    parser.add_argument('--from', dest='source', help='move: a folder with the newest saved state (default: the folder of plan B)')
    args = parser.parse_args(argv)
    desk = Desk(args.home, args.repository)
    try:
        if args.what == 'move':
            if args.repository == REPOSITORY:
                raise Stop('say where to: --repository ADDRESS')
            move(args.source or desk.robot, args.repository)
            print('Moved. From now on add --repository to every call of plan B.')
            return 0
        if args.what == 'check':
            lost, state = desk.missing(), desk.ask_clock('status')
            print('Plan B: ' + ('ready' if not lost else 'missing: ' + ', '.join(lost)))
            print('Alarm clock: ' + ('answers' if state else 'no answer') + (f"; last run {state.get('minutes_since_last_run')} minutes ago" if state else ''))
            return int(bool(lost))
        if args.what == 'back':
            desk.back()
            print('GitHub works again. Close this window.')
            return 0
        try:
            if args.every:
                keep_going(desk, args.every, args.github_is_off)
            desk.run(args.github_is_off)
            print('One run is done and saved. GitHub still waits; to give the work back use: back')
            return 0
        except KeyboardInterrupt:
            desk.back()
            print('Stopped. GitHub works again.')
            return 0
    except Stop as why:
        print(f'Plan B stopped: {why}.')
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
