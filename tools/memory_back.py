#!/usr/bin/env python3
"""Bring back what the robot knew on one day: the encrypted database and the products that belong to it (Y1-B-2).

  python3 tools/memory_back.py --date 2026-11-03 --to ~/ChilliBack      the last pair of that day (or the last one before it)
  python3 tools/memory_back.py --list                                   which days can come back

It looks in the GitHub release first, then in the git history of this folder. It only reads; the running robot is not
touched, and the target must be a new or empty folder. No key is needed; the files stay encrypted. To open them afterwards:
  DB_KEY=... python3 scripts/db_crypt.py decrypt     (inside a copy of the code, beside the two files)
"""
import argparse
import datetime as dt
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import state_store as store                      # noqa: E402

REPOSITORY = 'raj533125raj/chilli-gavva'


def reader(repo=None):
    return store.GitHub(repo or os.environ.get('GITHUB_REPOSITORY') or REPOSITORY, os.environ.get('GITHUB_TOKEN', ''), reader=True)


def in_release(client):
    """{day: (database file, products file)} of the whole pairs in the release; the last one of each day."""
    assets = [a for a in client.assets(client.release()['id']) if a.get('state') == 'uploaded' and store.ASSET_NAME.fullmatch(str(a.get('name')))]
    products, days = {a['name']: a for a in assets if a['name'].startswith('products-')}, {}
    for asset in sorted(assets, key=lambda a: (str(a.get('created_at')), int(a['id']))):
        belongs = next((word for word in str(asset.get('label') or '').split() if word in products), None)
        if asset['name'].startswith('state-') and belongs and store._made(asset):
            days[store._made(asset).date()] = (asset, products[belongs])
    return days


def in_git(root=ROOT):
    """{day: commit} of the last save of each day that holds the database file itself."""
    days = {}
    rows = subprocess.run(['git', 'log', '--diff-filter=AM', '--format=%H %ct', '--', store.DATABASE], cwd=root, capture_output=True, text=True, check=True).stdout
    for line in rows.splitlines():
        commit, seconds = line.split()
        days.setdefault(dt.datetime.fromtimestamp(int(seconds), dt.timezone.utc).date(), commit)
    return days


def _fact(asset):
    """A checked reference from the release list: the check sum stands in the label."""
    return {'asset': asset['name'], 'size': asset['size'], 'sha256': str(asset['label']).split()[0].removeprefix('sha256:')}


def _products_of(commit, folder, client, root):
    """The products beside one commit: one file, parts, or a release file. Returns how they were found, or None."""
    def show(path):
        done = subprocess.run(['git', 'show', f'{commit}:{path}'], cwd=root, capture_output=True)
        return done.stdout if done.returncode == 0 else None
    target, pointer = folder / store.ARCHIVE, json.loads(show(store.POINTER) or b'{}')
    whole = show(store.ARCHIVE)
    if whole:
        target.write_bytes(whole)
        return 'git'
    if pointer.get('mode') == 'release' and client is not None:
        try:
            store.patiently(store.download_checked, pointer, client, target)
            return 'release'
        except store.StoreAway:
            raise
        except store.StoreError:
            pass                                    # already tidied away; the parts may still fit
    if not store.parts_of(root, commit, target):
        return None
    if pointer and store.sha256(target) != pointer.get('sha256'):
        target.unlink()                             # parts of another save: never a pair with this database
        return None
    return 'git'


def bring_back(day, folder, client=None, root=ROOT):
    """(the day that came back, words). Without a save on that day: the last one before it."""
    folder = Path(folder).expanduser()
    if folder.exists() and any(folder.iterdir()):
        raise store.StoreError('The target folder is not empty')
    folder.mkdir(parents=True, exist_ok=True)
    release = in_release(client) if client is not None else {}
    history = in_git(root)
    found = max((d for d in [*release, *history] if d <= day), default=None)
    if found is None:
        raise store.StoreError('No save on that day or before it')
    if found in release:
        for asset, name in zip(release[found], (store.DATABASE, store.ARCHIVE)):
            store.patiently(store.download_checked, _fact(asset), client, folder / name)
        return found, 'database and products from the release'
    commit = history[found]
    (folder / store.DATABASE).write_bytes(subprocess.run(['git', 'show', f'{commit}:{store.DATABASE}'], cwd=root, capture_output=True, check=True).stdout)
    how = _products_of(commit, folder, client, root)
    return found, f'database from git {commit[:9]}, products ' + (f'from {how}' if how else 'NOT there any more (only the database came back)')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--date', type=dt.date.fromisoformat)
    parser.add_argument('--to', type=Path)
    parser.add_argument('--list', action='store_true')
    parser.add_argument('--repo')
    args = parser.parse_args(argv)
    if not args.list and not (args.date and args.to):
        parser.error('say --date and --to, or --list')
    try:
        client = reader(args.repo)
        if args.list:
            release, history = in_release(client), in_git()
            for day in sorted({*release, *history}):
                print(day, 'pair in the release' if day in release else 'git ' + history[day][:9])
            return 0
        found, words = bring_back(args.date, args.to, client)
        print(f"{found}{'' if found == args.date else f' (nothing was saved on {args.date})'}: {words}")
        return 0
    except (store.StoreError, OSError, ValueError, subprocess.CalledProcessError) as exc:
        print('Nothing came back: ' + (str(exc) if isinstance(exc, store.StoreError) else type(exc).__name__))
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
