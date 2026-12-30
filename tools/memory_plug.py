#!/usr/bin/env python3
"""Pulled plug, two savers, full disk, wrong clock, broken line, changed byte (Y1-H). Stand-in GitHub, made-up files.

  python3 tools/memory_plug.py [--moments 40] [--table docs/Y1-PULLED-PLUG.md]

A robot run is its own process here and really dies (os._exit) in front of one write, move, removal, program start or call to GitHub, or it
gets "no space left" there. Then a new machine starts from what GitHub has. Good means: it has one whole pair of the same
save, never older than the save before the accident, and the next save works without any hand.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import contextlib
import datetime as dt
import errno
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import state_store as store                      # noqa: E402
from tools.memory_world import FakeGitHub        # noqa: E402

DAY = dt.datetime(2027, 1, 4, 6, tzinfo=dt.timezone.utc)
STATE = (store.DATABASE, store.POINTER, store.ARCHIVE + '.parts')
MODES = ('git', 'both', 'release')
QUIET = dict(os.environ, GIT_AUTHOR_NAME='plug', GIT_COMMITTER_NAME='plug', GIT_AUTHOR_EMAIL='plug@example.invalid',
             GIT_COMMITTER_EMAIL='plug@example.invalid', GIT_CONFIG_NOSYSTEM='1', GIT_TERMINAL_PROMPT='0',
             GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='core.fsync', GIT_CONFIG_VALUE_0='none')


def git(folder, *args, ok=True):
    done = subprocess.run(['git', *args], cwd=folder, capture_output=True, env=QUIET)
    if ok and done.returncode:
        raise RuntimeError(f'git {args[0]}: {done.stderr.decode()[-200:]}')
    return done.stdout.decode().strip()


class Place:
    """One GitHub (a bare repository and a release) and any number of machines that come and go."""

    def __init__(self, folder):
        self.folder, self.count = Path(folder), 0
        self.origin, self.hub = self.folder / 'origin.git', self.folder / 'hub'

    ready = {}

    def make(self, mode, saves=8):
        """The first saves are made once per process and copied afterwards."""
        if (mode, saves) not in Place.ready:
            keep = tempfile.TemporaryDirectory(prefix='memory-plug-first-')
            Place.ready[mode, saves] = keep, Place(keep.name)._make(mode, saves)
        shutil.copytree(Place.ready[mode, saves][0].name, self.folder, symlinks=True, dirs_exist_ok=True)
        git(self.folder / 'first', 'remote', 'set-url', 'origin', str(self.origin))
        return self

    def _make(self, mode, saves):
        git('.', 'init', '-q', '--bare', '-b', 'main', str(self.origin))
        first = self.folder / 'first'
        git('.', 'clone', '-q', str(self.origin), str(first))
        (first / 'robot.py').write_text('print(1)\n')
        git(first, 'add', '-A')
        git(first, 'commit', '-qm', 'code')
        git(first, 'push', '-q', 'origin', 'HEAD:main')
        for number in range(1, saves + 1):
            self.save(first, number, mode, DAY + dt.timedelta(hours=number))
        return self

    def client(self, **fault):
        hub = FakeGitHub(self.hub, now=lambda: DAY + dt.timedelta(hours=9))
        for name, value in fault.items():
            setattr(hub, name, value)
        return store.GitHub('owner/repo', 'made-up', hub)

    def machine(self):
        self.count += 1
        place = self.folder / f'machine-{self.count}'
        git('.', 'clone', '-q', '--depth=2', 'file://' + str(self.origin), str(place))
        return place

    def save(self, machine, number, mode, now=DAY, client=None):
        """The storage part of the Save state step, in its order."""
        client = client or self.client()
        (machine / store.ARCHIVE).write_bytes(b'products %d ' % number + bytes(3000))
        (machine / store.DATABASE).write_bytes(b'database %d ' % number + bytes(3000))
        pointer = store.prepare_save(machine, client)
        if store.save_database(machine, client, None, mode, now):
            git(machine, 'add', '-f', store.DATABASE)
        else:
            git(machine, 'rm', '-q', '--cached', '--ignore-unmatch', store.DATABASE)
        if pointer['dual']:
            git(machine, 'add', '-f', store.ARCHIVE + '.parts')
        git(machine, 'add', store.POINTER)
        git(machine, 'commit', '-qm', f'save {number}')
        done = subprocess.run(['bash', str(ROOT / 'scripts/push_state.sh'), *STATE], cwd=machine, capture_output=True, env=QUIET)
        if done.returncode:
            return False
        with contextlib.suppress(store.StoreError):
            pointer = json.loads((machine / store.POINTER).read_text())
            store.prune(client, current=pointer) if mode == 'git' else store.prune_all(client, pointer, now)
        return True

    def number(self, client=None):
        """Which save a new machine opens; an error when the pair is not whole."""
        place = self.machine()
        try:
            store.restore_archive(place, client or self.client())
            pair = [(place / name).read_bytes().split(b' ')[1] for name in (store.ARCHIVE, store.DATABASE)]
        finally:
            shutil.rmtree(place)
        if pair[0] != pair[1]:
            raise AssertionError('two halves of different saves')
        return int(pair[0])


def accident(work, at, kind='dead'):
    """Run `work` in a process of its own that dies (or finds the disk full) in front of its write number `at`.
    Returns the number of writes that were reached."""
    read, write = os.pipe()
    child = os.fork()
    if not child:
        os.close(read)
        seen, on = [0], [True]

        def hook(event, args):
            if not on[0] or not (event in ('os.rename', 'os.remove', 'os.mkdir', 'subprocess.Popen', 'shutil.rmtree', 'memory_world.call') or
                                 event == 'open' and isinstance(args[2], int) and args[2] & (os.O_WRONLY | os.O_RDWR | os.O_CREAT)):
                return
            if event == 'open' and args[0] == os.devnull:
                return
            seen[0] += 1
            if seen[0] == at and kind == 'dead':
                os.write(write, b'%d' % seen[0])
                os._exit(137)
            if at and seen[0] >= at and kind == 'full' and event in ('open', 'os.mkdir'):
                raise OSError(errno.ENOSPC, 'No space left on device')
        with contextlib.suppress(BaseException):
            sys.stdout = sys.stderr = io.StringIO()
            sys.addaudithook(hook)
            work()
        on[0] = False
        os.write(write, b'%d' % seen[0])
        os._exit(0)
    os.close(write)
    os.waitpid(child, 0)
    with os.fdopen(read, 'rb') as stream:
        return int(stream.read() or 0)


def after(place, mode, allowed):
    """What a new machine finds, and whether the next save works. '' when everything is good."""
    try:
        found = place.number()
        if found not in allowed:
            return f'opens save {found}, expected {allowed}'
        if not place.save(place.machine(), 50, mode, DAY + dt.timedelta(hours=12)):
            return 'the next save was refused'
        return '' if place.number() == 50 else 'the next save does not open'
    except (store.StoreError, RuntimeError, AssertionError, OSError) as exc:
        return f'{type(exc).__name__}: {exc}'


def pulled(mode, moments, folder, kind='dead', part=0, parts=1):
    """[(moment, '' or what is wrong)] for one mode of saving; `part` of `parts` equal shares."""
    whole = Place(Path(folder) / f'{mode}-{kind}-{part}')
    whole.folder.mkdir()
    whole.make(mode)

    def copy(name):
        shutil.copytree(whole.folder, whole.folder.parent / f'{whole.folder.name}-{name}', symlinks=True)
        place = Place(whole.folder.parent / f'{whole.folder.name}-{name}')
        git(place.folder / 'first', 'remote', 'set-url', 'origin', str(place.origin))
        return place, place.machine()

    def run(place, machine):
        store.restore_archive(machine, place.client())
        place.save(machine, 9, mode, DAY + dt.timedelta(hours=9))
    place, machine = copy('count')
    total = accident(lambda: run(place, machine), 0)
    rows = []
    chosen = sorted({1 + round(i * (total - 1) / (moments - 1)) for i in range(moments)}) if moments > 1 else [total // 2]
    for at in chosen[part::parts]:
        place, machine = copy(at)
        accident(lambda: run(place, machine), at, kind)
        rows.append((f'{at} of {total}', after(place, mode, (8, 9))))
        shutil.rmtree(place.folder)
    return rows


def change(path, at=11):
    data = bytearray(Path(path).read_bytes())
    data[at] ^= 1
    Path(path).write_bytes(data)


def release_file(place, start, newest=True):
    rows = [row for row in FakeGitHub(place.hub).rows() if row['name'].startswith(start)]
    return place.hub / f"files/{rows[-1 if newest else 0]['id']}.bin"


def troubles(folder, part=0, parts=1):
    """[(trouble, what should happen, '' or what is wrong)]; the full-disk rows come from pulled(kind='full')."""
    rows, count = [], [0]

    def case(name, should, mode, action, allowed=(8, 9)):
        count[0] += 1
        if count[0] % parts != part:
            return
        place = Place(Path(folder) / f'case-{count[0]}')
        place.folder.mkdir()
        place.make(mode)
        machine = place.machine()
        store.restore_archive(machine, place.client())
        try:
            wrong = action(place, machine) or after(place, mode, allowed)
        except (store.StoreError, OSError, RuntimeError, AssertionError) as exc:
            wrong = f'{type(exc).__name__}: {exc}'
        rows.append((name, should, wrong))
        shutil.rmtree(place.folder)

    for mode in MODES:
        def two(place, machine, mode=mode):
            other = place.machine()
            store.restore_archive(other, place.client())
            first, second = place.save(machine, 9, mode), place.save(other, 10, mode)
            return '' if (first, second) == (True, False) else f'first {first}, second {second}'
        case(f'GitHub and the Mac save at once ({mode})', 'the first wins, the second stops and overwrites nothing', mode, two, (9,))

        def at_once(place, machine, mode=mode):
            other = place.machine()
            store.restore_archive(other, place.client())
            with ThreadPoolExecutor(2) as pool:
                done = list(pool.map(lambda job: place.save(*job, mode), ((machine, 9), (other, 10))))
            return '' if done.count(True) == 1 else f'{done.count(True)} of two were saved'
        case(f'both in the very same second ({mode})', 'exactly one is saved', mode, at_once, (9, 10))
        for years, words in ((-3, 'three years slow'), (3, 'three years fast')):
            def clock(place, machine, mode=mode, years=years):
                return '' if place.save(machine, 9, mode, DAY + dt.timedelta(days=365 * years)) else 'not saved'
            case(f'the clock is {words} ({mode})', 'the save works, no needed file is removed', mode, clock, (9,))

        def cut(place, machine, mode=mode):
            return '' if place.save(machine, 9, mode, client=place.client(break_after=1500)) else 'not saved'
        case(f'the line breaks in the middle of every upload ({mode})', 'git keeps the whole pair', mode, cut, (9,))

        def away(place, machine, mode=mode):
            return '' if place.save(machine, 9, mode, client=place.client(away=True)) else 'not saved'
        case(f'the release does not answer ({mode})', 'git keeps the whole pair', mode, away, (9,))

        def reading(place, machine):
            for fault in ({'away': True}, {'break_after': 1500}):
                try:
                    found = place.number(place.client(**fault))
                except store.StoreError:
                    continue                    # it stops and tries again in the next run
                if found != 8:
                    return f'opened the older save {found}'
            return ''
        case(f'the line breaks while a run starts ({mode})', 'it stops or opens the newest, never an older one', mode, reading, (8,))

    def byte(what):
        def action(place, machine):
            if what == 'database':
                change(release_file(place, 'state-'))
            elif what == 'products':
                change(release_file(place, 'products'))
            elif what == 'paper':
                (machine / store.POINTER).write_text((machine / store.POINTER).read_text().replace('"sha256": "', '"sha256": "0', 1))
                git(machine, 'commit', '-qam', 'damaged paper')
                git(machine, 'push', '-q', 'origin', 'HEAD:main')
            return ''
        return action
    case('one byte of the products in the release changed (release)', 'it is noticed; an older whole pair or a stop, never the damaged one',
         'release', byte('products'), tuple(range(1, 10)))
    case('one byte of the database in the release changed (release)', 'the same', 'release', byte('database'), tuple(range(1, 10)))
    case('one byte of the products in the release changed (both)', 'the same', 'both', byte('products'), tuple(range(1, 10)))
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--moments', type=int, default=40)
    parser.add_argument('--table', type=Path)
    args = parser.parse_args(argv)
    lines, bad = [], 0
    with tempfile.TemporaryDirectory(prefix='memory-plug-') as folder:
        parts = 5
        with ProcessPoolExecutor(parts) as pool:        # every share is a small world of its own
            kinds = (('dead', 'the program is killed', args.moments), ('full', 'the disk is full from there on', max(3, args.moments // 8)))
            jobs = {(kind, mode): [pool.submit(pulled, mode, count, folder, kind, part, parts) for part in range(parts)]
                    for kind, _words, count in kinds for mode in MODES}
            others = [pool.submit(troubles, folder, part, parts) for part in range(parts)]
        for kind, words, _count in kinds:
            for mode in MODES:
                rows = [row for job in jobs[kind, mode] for row in job.result()]
                wrong = [row for row in rows if row[1]]
                bad += len(wrong)
                lines.append((f'{words}, {len(rows)} moments of one run ({mode})', 'the save before or the new one opens, the next save works',
                              '; '.join(f'moment {at}: {why}' for at, why in wrong)))
        rows = sorted(row for job in others for row in job.result())
        bad += sum(bool(row[2]) for row in rows)
        lines += rows
    for name, _should, wrong in lines:
        print(f"{'NOT good' if wrong else 'good':8}  {name}" + (f': {wrong[:300]}' if wrong else ''))
    if args.table:
        args.table.write_text('# Pulled plug and 30 other troubles\n\nMade by tools/memory_plug.py with a stand-in GitHub and made-up files. "git", "both", "release": '
                              'DATABASE_MODE of state_store.py.\n\n| Trouble | What should happen | Result |\n|---|---|---|\n' +
                              ''.join(f"| {name} | {should} | {'NOT good: ' + wrong if wrong else 'good'} |\n" for name, should, wrong in lines))
    return int(bool(bad))


if __name__ == '__main__':
    raise SystemExit(main())
