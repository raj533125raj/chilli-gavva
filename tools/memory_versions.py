#!/usr/bin/env python3
"""Does the newest code open what older versions of the code saved? (Y1 list)

  python3 tools/memory_versions.py [--count 12]

Every version of the saving code (scripts/db_crypt.py, state_store.py, scripts/product_parts.py) in the git history packs a
made-up database and a made-up product with its own scripts; the newest code brings it back on a fresh machine and compares.
"""
import argparse
import contextlib
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import state_store as store                      # noqa: E402
from scripts import db_crypt                     # noqa: E402
from tools.memory_world import FakeGitHub        # noqa: E402

FILES = ('scripts/db_crypt.py', 'state_store.py', 'scripts/product_parts.py')
BESIDE = ('atomic_state.py', 'state_paths.py', 'guardrails.py')
KEY = {'DB_KEY': 'made up for old versions'}
# What the Save state step of that time did, with the scripts of that time.
OLD = '''
import os, sys
from pathlib import Path
root, code, tools, hub = sys.argv[1:5]
sys.path[:0] = [code]
os.chdir(root)
import importlib.util
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); sys.modules[name] = m; spec.loader.exec_module(m); return m
crypt = load('old_crypt', code + '/scripts/db_crypt.py')
crypt.encrypt('agent_data.db', 'agent_data.db.enc')
if hasattr(crypt, 'pack_products'):
    crypt.pack_products('goods', 'products.tar.gz.enc')
store = os.path.exists(code + '/state_store.py') and load('state_store', code + '/state_store.py')
if store and hasattr(store, 'prepare_save'):            # its first version could only read and write files, nobody called it yet
    state_store = store
    world = load('memory_world', tools + '/memory_world.py')
    state_store.prepare_save(Path(root), state_store.GitHub('owner/repo', 'made-up', world.FakeGitHub(hub)))
elif os.path.exists(code + '/scripts/product_parts.py'):
    load('old_parts', code + '/scripts/product_parts.py').split('products.tar.gz.enc')
'''


def git(folder, *args):
    return subprocess.run(['git', *args], cwd=folder, check=True, capture_output=True, env=dict(os.environ, GIT_NO_LAZY_FETCH='1')).stdout


def versions(count):
    """The newest commit of every version, oldest first."""
    return [row.split(' ') for row in reversed(git(ROOT, 'log', '--format=%h %cs', f'-{count}', '--', *FILES).decode().splitlines())]


def one(commit, folder):
    """'' when the newest code opens the pair of that version, else why not."""
    code, root = Path(folder) / 'code', Path(folder) / 'robot'
    code.mkdir()
    root.mkdir()
    (code / 'scripts').mkdir()
    for name in FILES + BESIDE:
        with contextlib.suppress(subprocess.CalledProcessError):        # not there yet at that time
            (code / name).write_bytes(git(ROOT, 'show', f'{commit}:{name}'))
    (root / 'goods').mkdir()
    (root / 'goods/pack.txt').write_text('a pack')
    with contextlib.closing(sqlite3.connect(root / 'agent_data.db')) as conn, conn:
        conn.execute('CREATE TABLE known (n)')
        conn.execute('INSERT INTO known VALUES (7)')
    hub = Path(folder) / 'hub'
    done = subprocess.run([sys.executable, '-c', OLD, str(root), str(code), str(ROOT / 'tools'), str(hub)], capture_output=True, text=True, env={**os.environ, **KEY})
    if done.returncode:
        return 'the old save itself failed: ' + done.stderr.strip()[-160:]
    for words in (['init', '-q'], ['add', '-f', *[n for n in (store.DATABASE, store.POINTER, store.ARCHIVE + '.parts') if (root / n).exists()]],
                  ['-c', 'user.name=o', '-c', 'user.email=o@example.invalid', 'commit', '-qm', 'old save']):
        git(root, *words)
    alone = (root / store.ARCHIVE).read_bytes() if not (root / store.POINTER).exists() and not (root / (store.ARCHIVE + '.parts')).exists() and (root / store.ARCHIVE).exists() else None
    for name in (store.DATABASE, store.ARCHIVE, 'agent_data.db'):
        (root / name).unlink(missing_ok=True)
    git(root, 'checkout', '-q', '-f', 'HEAD')
    try:
        if alone is not None:
            (root / store.ARCHIVE).write_bytes(alone)          # at that time the archive itself was committed
        else:
            store.restore_archive(root, store.GitHub('owner/repo', 'made-up', FakeGitHub(hub)))
        db_crypt.decrypt(str(root / store.DATABASE), str(root / 'open.db'), environ=KEY)
        with contextlib.closing(sqlite3.connect(root / 'open.db')) as conn:
            if conn.execute('SELECT n FROM known').fetchall() != [(7,)]:
                return 'other rows'
        if (root / store.ARCHIVE).exists():
            db_crypt.unpack_products(str(root / store.ARCHIVE), str(root / 'back'), environ=KEY)
            if (root / 'back/pack.txt').read_text() != 'a pack':
                return 'other products'
    except (store.StoreError, db_crypt.CryptError, OSError) as exc:
        return f'{type(exc).__name__}: {exc}'
    return ''


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--count', type=int, default=12)
    bad = 0
    for commit, day in versions(parser.parse_args(argv).count):
        with tempfile.TemporaryDirectory(prefix='memory-versions-') as folder:
            wrong = one(commit, folder)
        bad += bool(wrong)
        print(f"{day} {commit}: {wrong or 'opens'}")
    return int(bool(bad))


if __name__ == '__main__':
    raise SystemExit(main())
