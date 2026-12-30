#!/usr/bin/env python3
"""The whole robot back from one copy: an empty folder, an empty new repository, the copy and the key (Y1-G-1).

  python3 tools/memory_rebuild.py --copy ~/ChilliBackup/2027-01-04_060000 --to ~/ChilliBack --send ADDRESS

--copy  one folder of tools/memory_copy.py, or a folder with all files of one monthly set saved from the Telegram chat
--send  the address of a NEW, EMPTY repository; without it everything is prepared and nothing is sent
The key comes from the Keychain or from DB_KEY and is only used to prove that the copy opens. A repository that already holds
something is refused, so this can never overwrite the running robot. Afterwards: docs/Y1-NOT-IN-THE-COPY.md.
"""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
import tarfile
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import memory_code                               # noqa: E402
import state_store as store                      # noqa: E402
from scripts import db_crypt, product_parts      # noqa: E402

PIECE = re.compile(r'(?P<name>.+?)\.(?P<set>\d{4}-\d\d-[0-9a-f]{8})\.part-(?P<number>\d{3})-of-(?P<count>\d{3})$')


class Stop(Exception):
    """Why nothing (more) was done, in words for a person."""


def git(folder, *args, ok=True):
    done = subprocess.run(['git', *args], cwd=folder, capture_output=True, text=True, env=dict(os.environ, GIT_TERMINAL_PROMPT='0'))
    if ok and done.returncode:
        raise Stop(f'git {args[0]} did not work')
    return done.stdout.strip() if done.returncode == 0 else None


def gather(copy, folder):
    """The four files of one copy as {name: path}; pieces from the chat are put together in `folder`."""
    copy, names = Path(copy).expanduser(), (store.POINTER, store.DATABASE, store.ARCHIVE, memory_code.NAME)
    if all((copy / name).is_file() for name in names):
        return {name: copy / name for name in names}
    pieces = {}
    for path in sorted(copy.iterdir()):
        found = PIECE.search(path.name)
        if found:
            pieces.setdefault(found['set'], {}).setdefault(found['name'], []).append((int(found['number']), int(found['count']), path))
    if not pieces:
        raise Stop('this folder holds no whole copy')
    newest = max(pieces)
    answer = {}
    for name in (store.ARCHIVE, memory_code.NAME):
        rows = sorted(pieces[newest].get(name, []))
        if not rows or [number for number, _count, _path in rows] != list(range(1, rows[0][1] + 1)):
            raise Stop(f'a piece of {name} is missing (set {newest})')
        answer[name] = Path(folder) / name
        with answer[name].open('wb') as target:
            for _number, _count, path in rows:
                with path.open('rb') as stream:
                    shutil.copyfileobj(stream, target, store.CHUNK)
    for name in (store.POINTER, store.DATABASE):
        answer[name] = copy / f'{newest}-{name}'
        if not answer[name].is_file():
            raise Stop(f'{newest}-{name} is missing')
    return answer


def rebuild(copy, target, key, address=None, client=None, say=print, clock=time.monotonic):
    """{step: seconds}. `client`: the release of the new repository; without one the products go into git in parts."""
    target, times, start = Path(target).expanduser(), {}, [clock()]

    def done(step):
        times[step], start[0] = clock() - start[0], clock()
        say(f'{step}: {times[step]:.1f} s')
    if target.exists() and any(target.iterdir()):
        raise Stop('the target folder is not empty')
    if not key:
        raise Stop('no DB_KEY: without the key a copy is worthless')
    if address and git('.', 'ls-remote', address) != '':
        raise Stop('that repository cannot be reached or is not empty')
    target.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='memory-rebuild-', dir=target.parent) as temp:
        files = gather(copy, temp)
        pointer = store.validate(json.loads(files[store.POINTER].read_text()))
        if store.sha256(files[store.ARCHIVE]) != pointer['sha256']:
            raise Stop('the products are not the ones of this save')
        named = pointer.get('database')
        if named and not (pointer.get('database_saves') or {}).get('git') and store.sha256(files[store.DATABASE]) != named['sha256']:
            raise Stop('the database is not the one of this save')
        done('copy checked')
        try:
            opened = Path(temp) / 'opened.db'
            db_crypt.decrypt(str(files[store.DATABASE]), str(opened), environ={'DB_KEY': key})
            conn = sqlite3.connect(opened)
            try:
                if conn.execute('PRAGMA integrity_check').fetchall() != [('ok',)]:
                    raise Stop('the database is damaged inside')
            finally:
                conn.close()
            db_crypt.unpack_products(str(files[store.ARCHIVE]), str(Path(temp) / 'products'), environ={'DB_KEY': key})
        except (db_crypt.CryptError, sqlite3.Error):
            raise Stop('this key does not open this copy') from None
        done('key opens database and products')
        memory_code.unpack(files[memory_code.NAME], target)
        shutil.copyfile(files[store.DATABASE], target / store.DATABASE)
        shutil.copyfile(files[store.ARCHIVE], target / store.ARCHIVE)
    git(target, 'init', '-q', '-b', 'main')
    git(target, 'config', 'user.name', 'chilli-gavva-bot')
    git(target, 'config', 'user.email', 'chilli-gavva-bot@users.noreply.github.com')
    git(target, 'config', 'gc.auto', '0')
    git(target, 'config', 'core.compression', '1')            # packed files gain nothing from more; minutes count here
    done('code unpacked')
    fresh = store.prepare_save(target, client)                  # a new release (or parts); old names are not carried over
    store.save_database(target, client, mode='both' if client else 'git')
    git(target, 'add', '-A')
    git(target, 'add', '-f', store.DATABASE, store.POINTER, *([product_parts.PARTS_DIR] if fresh['dual'] else []))
    git(target, 'commit', '-qm', 'The robot is back from a copy [skip ci]')
    done('state placed and committed')
    if address:
        git(target, 'remote', 'add', 'origin', address)
        git(target, 'push', '-q', '-u', 'origin', 'main')
        done('sent')
    return times


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--copy', required=True, type=Path)
    parser.add_argument('--to', required=True, type=Path)
    parser.add_argument('--send')
    args = parser.parse_args(argv)
    from tools.plan_b import keychain
    client, repo = None, re.search(r'github\.com[/:]([\w.-]+/[\w.-]+?)(?:\.git)?$', args.send or '')
    if repo and keychain('GITHUB_TOKEN'):
        client = store.GitHub(repo[1], keychain('GITHUB_TOKEN'))
    try:
        rebuild(args.copy, args.to, keychain('DB_KEY'), args.send, client)
    except (Stop, store.StoreError, OSError, ValueError, EOFError, tarfile.TarError) as why:
        print(f'Stopped: {why}.' if isinstance(why, (Stop, store.StoreError)) else f'Stopped: {type(why).__name__}.')
        return 2
    print('Ready. Now docs/Y1-NOT-IN-THE-COPY.md: keys, Pages, Actions rights, alarm clock.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
