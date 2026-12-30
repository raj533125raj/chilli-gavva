#!/usr/bin/env python3
"""A copy of the robot's memory on this Mac, outside GitHub (Y1-F-1). No key and no login needed; everything stays encrypted.

  python3 tools/memory_copy.py                 fetch the newest pair, check it, keep the last 8 in ~/ChilliBackup
  python3 tools/memory_copy.py --check         only look at the newest copy that is here

One copy = database + products + the small paper that names both + the code, all of one single save. A copy counts only after every
byte was compared with the check sums; until then it lies in a folder whose name begins with a dot.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import memory_code                               # noqa: E402
import state_store as store                      # noqa: E402
from tools.memory_back import reader             # noqa: E402

HOME, KEEP = '~/ChilliBackup', 8
FILES = (store.DATABASE, store.ARCHIVE, memory_code.NAME)


def fetch(client, address, target):
    """One public file, piece by piece; a line that breaks in the middle leaves nothing behind."""
    try:
        with client.request('GET', address, binary=True) as answer, Path(target).open('wb') as stream:
            for block in iter(lambda: answer.read(store.CHUNK), b''):
                stream.write(block)
    except (OSError, EOFError) as exc:
        raise store.StoreAway('the line broke') from exc


def code(client, commit, target):
    try:
        with client.request('GET', f'https://codeload.github.com/{client.repo}/tar.gz/{commit}', binary=True) as answer:
            memory_code.pack(answer, target)
    except (OSError, EOFError, tarfile.TarError) as exc:
        raise store.StoreAway('the line broke') from exc


def blob_mark(path):
    """The name git gives to this content; GitHub tells it for every file of a save."""
    mark = hashlib.sha1(f'blob {Path(path).stat().st_size}\0'.encode())
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(store.CHUNK), b''):
            mark.update(block)
    return mark.hexdigest()


def copies(home):
    return sorted(p for p in Path(home).expanduser().glob('20*') if (p / 'copy.json').is_file())


def whole(folder):
    """'' when the copy is still byte for byte what was fetched, else what is wrong."""
    try:
        paper = json.loads((Path(folder) / 'copy.json').read_text())
        for name in FILES:
            path = Path(folder) / name
            if path.stat().st_size != paper[name]['size'] or store.sha256(path) != paper[name]['sha256']:
                return f'{name} changed'
    except (OSError, ValueError, KeyError, TypeError):
        return 'incomplete'
    return ''


def take(client, home=HOME, keep=KEEP, now=None):
    """Fetch the newest pair. Returns (folder, new?)."""
    home, now = Path(home).expanduser(), now or dt.datetime.now(dt.timezone.utc)
    home.mkdir(parents=True, exist_ok=True)
    save = store.patiently(client.json, 'GET', '/commits/main')
    commit, made = save['sha'], save['commit']['committer']['date']
    old = copies(home)
    if old and json.loads((old[-1] / 'copy.json').read_text()).get('commit') == commit and not whole(old[-1]):
        return old[-1], False
    raw = f'https://raw.githubusercontent.com/{client.repo}/{commit}/'
    fresh = home / '.half'
    shutil.rmtree(fresh, ignore_errors=True)
    fresh.mkdir()
    try:
        store.patiently(fetch, client, raw + store.POINTER, fresh / store.POINTER)
        pointer = store.validate(json.loads((fresh / store.POINTER).read_text()))
        # The database: a file of this save wins; else the release file that the paper names.
        try:
            listed = store.patiently(client.json, 'GET', f'/contents/{store.DATABASE}?ref={commit}')
        except store.StoreAway:
            raise
        except store.StoreError:
            listed = None
        if listed:
            store.patiently(fetch, client, raw + store.DATABASE, fresh / store.DATABASE)
            if blob_mark(fresh / store.DATABASE) != listed['sha']:
                raise store.StoreError('the database arrived damaged')
        else:
            store.patiently(store.download_checked, store.validate_database(pointer.get('database')), client, fresh / store.DATABASE)
        twin = next((p / store.ARCHIVE for p in reversed(old) if store.sha256(p / store.ARCHIVE) == pointer['sha256']), None)
        if twin:
            os.link(twin, fresh / store.ARCHIVE)        # the same products again need no second place on the disk
        else:
            store.patiently(store.download_checked, pointer, client, fresh / store.ARCHIVE)
        packed = fresh / memory_code.NAME
        store.patiently(code, client, commit, packed)
        twin = next((p / memory_code.NAME for p in reversed(old) if (p / memory_code.NAME).is_file()
                     and store.sha256(p / memory_code.NAME) == store.sha256(packed)), None)
        if twin:
            packed.unlink()
            os.link(twin, packed)
        paper = {'commit': commit, 'saved': made, 'fetched': now.isoformat()}
        for name in FILES:
            paper[name] = {'size': (fresh / name).stat().st_size, 'sha256': store.sha256(fresh / name)}
        (fresh / 'copy.json').write_text(json.dumps(paper, indent=1))
        target = home / now.strftime('%Y-%m-%d_%H%M%S')
        os.replace(fresh, target)
    finally:
        shutil.rmtree(fresh, ignore_errors=True)
    for path in copies(home)[:-keep]:
        shutil.rmtree(path)
    return target, True


def line(folder):
    paper = json.loads((folder / 'copy.json').read_text())
    wrong = whole(folder)
    size = sum(paper[name]['size'] for name in FILES) / 1e6
    return f"Copy {paper['saved'][:16].replace('T', ' ')} UTC, {size:.0f} MB: " + ('NOT good, ' + wrong if wrong else 'good') + f' ({folder})'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--home', default=HOME)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args(argv)
    try:
        if args.check:
            here = copies(args.home)
            if not here:
                print('No copy here yet.')
                return 1
            folder = here[-1]
        else:
            folder, _new = take(reader(), args.home)
        text = line(folder)
        print(text)
        return int('NOT good' in text)
    except (store.StoreError, OSError, ValueError, KeyError, TypeError) as exc:
        print('No new copy: ' + (str(exc) if isinstance(exc, store.StoreError) else type(exc).__name__) + '. The older copies are untouched.')
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
