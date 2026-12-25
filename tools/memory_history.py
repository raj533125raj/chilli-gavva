#!/usr/bin/env python3
"""The old history: one new first commit with today's files (Y1-D). See docs/Y1-OLD-HISTORY.md first.

  python3 tools/memory_history.py rehearse                       way 1 and way 2 on a small made-up repository
  python3 tools/memory_history.py prepare --source FOLDER --to NEW   builds the short repository beside the old one; pushes nothing
  python3 tools/memory_history.py send --folder NEW --to ADDRESS --old SHA      asks for a typed sentence, then sends it

`prepare` stops at every doubt: unsaved work, an unpushed save, a database that is not in the release yet, a file that is not the same.
`send` replaces the main branch only while it is still exactly SHA (a lease); if a robot saved meanwhile, nothing happens.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
SENTENCE = 'yes, start a new history'
MESSAGE = 'New short history (the old one is kept on the Mac). Files are the same.'


class Doubt(Exception):
    """A reason to stop."""


def git(folder, *args, ok=True, env=None):
    done = subprocess.run(['git', *args], cwd=folder, capture_output=True, text=True, env=dict(os.environ, GIT_TERMINAL_PROMPT='0', **(env or {})))
    if ok and done.returncode:
        raise Doubt(f'git {args[0]} did not work')
    return done.stdout.strip() if done.returncode == 0 else None


def prepare(source, target, need_release=True):
    """A repository with exactly one commit: the tree of the newest main. Returns (old commit, new commit)."""
    source, target = Path(source), Path(target)
    if target.exists():
        raise Doubt('the new folder exists already')
    if git(source, 'status', '--porcelain'):
        raise Doubt('the source folder has unsaved changes')
    git(source, 'fetch', '-q', 'origin', '+refs/heads/main:refs/remotes/origin/main')
    old = git(source, 'rev-parse', 'origin/main')
    if git(source, 'rev-parse', 'HEAD') != old:
        raise Doubt('the source folder is not exactly the newest main')
    pointer = json.loads((source / 'products.version').read_text())
    if need_release and not (pointer.get('database_saves') or {}).get('proven'):
        raise Doubt('the database is not proven in the release yet; the old history is still its only second copy')
    target.mkdir(parents=True)
    git(target, 'init', '-q', '-b', 'main')
    for name in ('user.name', 'user.email'):
        git(target, 'config', name, git(source, 'config', name))
    # Only the objects of the newest tree travel: a shallow fetch, then a commit without a parent on the same tree.
    git(target, 'fetch', '-q', '--depth=1', source.resolve().as_uri(), 'HEAD')
    tree = git(target, 'rev-parse', 'FETCH_HEAD^{tree}')
    new = git(target, 'commit-tree', tree, '-m', MESSAGE)
    git(target, 'reset', '-q', '--hard', new)
    if git(target, 'rev-parse', 'HEAD^{tree}') != git(source, 'rev-parse', old + '^{tree}') or git(target, 'rev-list', '--count', 'HEAD') != '1':
        raise Doubt('the new tree is not the same as the old one')
    return old, new


def send(folder, address, old, typed):
    if typed != SENTENCE:
        raise Doubt('the sentence was not typed; nothing was sent')
    there = (git(folder, 'ls-remote', address, 'refs/heads/main') or '').split('\t')[0]
    if there and there != old:
        raise Doubt('main moved since the preparation; prepare again')
    if git(folder, 'push', '-q', f'--force-with-lease=refs/heads/main:{old if there else ""}', address, 'HEAD:refs/heads/main', ok=False) is None:
        raise Doubt('the other side refused; nothing changed there')


# ---- rehearsal -------------------------------------------------------------------------------------------------
def size(folder):
    """MB after the other side cleaned up everything that no name holds any more."""
    git(folder, 'reflog', 'expire', '--expire=now', '--all')
    git(folder, 'gc', '-q', '--prune=now')
    return sum(p.stat().st_size for p in Path(folder).rglob('*') if p.is_file()) / 1e6


def robot_save(work, number):
    """One save of the robot with its own push script: fresh checkout, new state, commit, push. True when it arrived."""
    (work / 'agent_data.db.enc').write_bytes(os.urandom(200_000))
    pointer = json.loads((work / 'products.version').read_text())
    pointer['successful_saves'] = number
    (work / 'products.version').write_text(json.dumps(pointer))
    git(work, 'add', '-A')
    git(work, 'commit', '-qm', f'agent: state {number}')
    return subprocess.run(['bash', 'scripts/push_state.sh', 'agent_data.db.enc', 'products.version'], cwd=work, capture_output=True).returncode == 0


def checkout(hub, folder):
    shutil.rmtree(folder, ignore_errors=True)
    git(folder.parent, 'clone', '-q', '--depth', '50', '--branch', 'main', hub.as_uri(), str(folder))
    for name, value in (('user.name', 'Test'), ('user.email', 'name@example.com')):
        git(folder, 'config', name, value)
    return folder


def stand_in(base, saves=80):
    """The shape of the real repository, small: many states, parts, old branches, daily tags, pull request names."""
    hub, seed = base / 'hub.git', base / 'seed'
    git(base, 'init', '-q', '--bare', '-b', 'main', str(hub))
    git(base, 'init', '-q', '-b', 'main', str(seed))
    for name, value in (('user.name', 'Test'), ('user.email', 'name@example.com')):
        git(seed, 'config', name, value)
    git(hub, 'config', 'uploadpack.allowAnySHA1InWant', 'true')
    git(hub, 'config', 'uploadpack.allowFilter', 'true')
    git(seed, 'remote', 'add', 'origin', hub.as_uri())
    (seed / 'scripts').mkdir()
    shutil.copy(ROOT / 'scripts/push_state.sh', seed / 'scripts')
    (seed / 'robot.py').write_text('print("robot")\n')
    (seed / 'products.tar.gz.enc.parts').mkdir()
    for number in range(4):
        (seed / f'products.tar.gz.enc.parts/part-{number:03}').write_bytes(os.urandom(500_000))
    for number in range(saves):
        (seed / 'agent_data.db.enc').write_bytes(os.urandom(200_000))
        (seed / 'products.version').write_text(json.dumps({'successful_saves': number, 'database_saves': {'proven': True}}))
        git(seed, 'add', '-A')
        git(seed, 'commit', '-qm', f'agent: state {number}')
        if number % 8 == 0:
            git(seed, 'tag', f'robot-daily-report/{number}')
        if number % 16 == 0:
            git(seed, 'branch', f'old-work-{number}')
    git(seed, 'tag', 'robot-state', 'HEAD~60')
    git(seed, 'push', '-q', '--all', 'origin')
    git(seed, 'push', '-q', '--tags', 'origin')
    git(hub, 'update-ref', 'refs/pull/1/head', git(seed, 'rev-parse', 'HEAD~20'))
    return hub


def rehearse(say=print):
    answer = {}
    with tempfile.TemporaryDirectory(prefix='memory-history-') as folder:
        base = Path(folder).resolve()
        hub = stand_in(base)
        answer['before'] = size(hub)
        answer['save before'] = robot_save(checkout(hub, base / 'run'), 100)
        # A run that began before the change and wants to save after it.
        late = checkout(hub, base / 'late')
        source = checkout(hub, base / 'source')
        old, new = prepare(source, base / 'short')
        backup = base / 'backup.git'
        git(base, 'clone', '-q', '--mirror', hub.as_uri(), str(backup))
        # Doubt 1: no sentence. Doubt 2: a robot saves between preparing and sending.
        for typed, saved in (('yes', False), (SENTENCE, True)):
            if saved:
                robot_save(checkout(hub, base / 'run'), 101)
            try:
                send(base / 'short', hub.as_uri(), old, typed)
                raise AssertionError('it did not stop')
            except Doubt:
                pass
        answer['stops'] = True
        # Way 2 first (the old repository stays untouched): a new empty one with the short history.
        old, new = prepare(checkout(hub, base / 'source'), base / 'short2')
        fresh = base / 'new.git'
        git(base, 'init', '-q', '--bare', '-b', 'main', str(fresh))
        send(base / 'short2', fresh.as_uri(), old, SENTENCE)
        answer['way 2 after'] = size(fresh)
        answer['way 2 save'] = robot_save(checkout(fresh, base / 'run'), 103)
        # Way 1: the same place, a new main.
        send(base / 'short2', hub.as_uri(), old, SENTENCE)
        answer['way 1, only main'] = size(hub)
        for name in git(hub, 'for-each-ref', '--format=%(refname)', 'refs/heads', 'refs/tags').splitlines():
            if name == 'refs/tags/robot-state':
                git(hub, 'update-ref', name, git(hub, 'rev-parse', 'main'))         # the release files hang on this name
            elif name != 'refs/heads/main':
                git(hub, 'update-ref', '-d', name)
        answer['way 1, branches and tags too'] = size(hub)
        answer['late run is refused'] = not robot_save(late, 102)
        answer['way 1 save'] = robot_save(checkout(hub, base / 'run'), 103)
        git(hub, 'update-ref', '-d', 'refs/pull/1/head')                            # on GitHub only GitHub can do this
        answer['way 1, if GitHub also let go of the pull requests'] = size(hub)
        # The way back: the mirror on the Mac still opens every old save.
        answer['old saves in the backup'] = int(git(backup, 'rev-list', '--count', 'main'))
    for name, value in answer.items():
        say(f"{name}: {f'{value:.1f} MB' if isinstance(value, float) else value}")
    return answer


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('what', choices=('rehearse', 'prepare', 'send'))
    parser.add_argument('--source', type=Path)
    parser.add_argument('--folder', type=Path)
    parser.add_argument('--to')
    parser.add_argument('--old')
    args = parser.parse_args(argv)
    try:
        if args.what == 'rehearse':
            start = time.time()
            rehearse()
            print(f'{time.time() - start:.0f} seconds')
        elif args.what == 'prepare':
            if not (args.source and args.to):
                raise Doubt('say --source and --to')
            print('old {}\nnew {}'.format(*prepare(args.source, args.to)))
        else:
            if not (args.folder and args.to and args.old):
                raise Doubt('say --folder, --to and --old')
            if not sys.stdin.isatty():
                raise Doubt('a person has to type the sentence')
            send(args.folder, args.to, args.old, input(f'Type exactly: {SENTENCE}\n> '))
            print('Sent.')
        return 0
    except (Doubt, OSError, ValueError) as why:
        print(f'Stopped: {why}.')
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
