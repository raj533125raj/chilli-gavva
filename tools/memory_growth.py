#!/usr/bin/env python3
"""How much does one save add to git, before and after? A made-up database, a stand-in GitHub, the real save code (Y1-A-4).

  python tools/memory_growth.py [--saves 24] [--mb 6.4] [--a-day 102]

The text in the made-up database comes from docs/, so it squeezes like text; how well the real one squeezes is not known here.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
KEY = {'DB_KEY': 'made up key for the rehearsal'}


def database(path, mb):
    """A database of about `mb` megabytes: rows of real text, times and counters."""
    words = ' '.join(p.read_text(errors='replace') for p in sorted((ROOT / 'docs').glob('*.md'))).split()
    with sqlite3.connect(path) as conn:
        conn.execute('CREATE TABLE log (id INTEGER PRIMARY KEY, ts TEXT, kind TEXT, words TEXT)')
        number = 0
        while os.path.getsize(path) < mb * 1e6:
            rows = []
            for number in range(number + 1, number + 201):
                start = number * 7919 % (len(words) - 60)
                rows.append((f'2026-12-{number % 28 + 1:02}T{number % 24:02}:{number % 60:02}:00', f'kind{number % 40}', ' '.join(words[start:start + 60])))
            conn.executemany('INSERT INTO log (ts, kind, words) VALUES (?,?,?)', rows)
            conn.commit()


def measure(mode, saves, mb, folder):
    """{'git_mb', 'seconds', 'file_mb'} per save, counted after the way is proven (six saves first)."""
    from scripts import db_crypt
    import state_store as store
    from tools.memory_world import FakeGitHub
    root = Path(folder) / mode
    root.mkdir()

    def git(*args):
        return subprocess.check_output(['git', *args], cwd=root, stderr=subprocess.DEVNULL, env=dict(os.environ, GIT_CONFIG_GLOBAL='/dev/null')).decode()

    def size():
        rows = dict(line.split(': ') for line in git('count-objects', '-v').splitlines())
        return (int(rows['size']) + int(rows['size-pack'])) / 1024
    git('init', '-q')
    git('config', 'user.name', 'Test')
    git('config', 'user.email', 'name@example.com')
    git('config', 'gc.auto', '0')
    live, client = root / 'agent_data.db', store.GitHub('made/up', 'sample', FakeGitHub(Path(folder) / f'{mode}-hub'))
    database(live, mb)
    (root / store.ARCHIVE).write_bytes(os.urandom(1000))
    seconds, before = 0, 0
    for number in range(saves + 6):
        if number == 6:
            before, seconds = size(), 0
        with sqlite3.connect(live) as conn:
            conn.execute("INSERT INTO log (ts, kind, words) VALUES ('now', 'save', ?)", (f'save {number}',))
        start = time.perf_counter()
        pointer = store.prepare_save(root, client)
        db_crypt.encrypt(str(live), str(root / store.DATABASE), environ=dict(KEY, DATABASE_MODE=mode))
        in_git = store.save_database(root, client, mode=mode)
        git('add', '-f', store.POINTER, *([store.DATABASE] if in_git else []), *([store.ARCHIVE + '.parts'] if pointer['dual'] else []))
        if not in_git:
            git('rm', '-q', '--cached', '--ignore-unmatch', store.DATABASE)
        git('commit', '-qm', 'save')
        store.prune_all(client, json.loads((root / store.POINTER).read_text())) if mode != 'git' else store.prune(client)
        seconds += time.perf_counter() - start
    return {'git_mb': (size() - before) / saves, 'seconds': seconds / saves, 'file_mb': (root / store.DATABASE).stat().st_size / 1e6}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--saves', type=int, default=24)
    parser.add_argument('--mb', type=float, default=6.4)
    parser.add_argument('--a-day', type=int, default=102)
    args = parser.parse_args(argv)
    modes = ('git', 'both', 'release')
    with tempfile.TemporaryDirectory(prefix='memory-growth-') as folder, ThreadPoolExecutor(3) as pool:
        found = dict(zip(modes, pool.map(lambda mode: measure(mode, args.saves, args.mb, folder), modes)))
    print(f'{args.saves} saves of a made-up database of {args.mb} MB, stand-in GitHub, {args.a_day} saves a day')
    print('| Way | Encrypted file | New in git per save | New in git per day | Seconds per save (without the network) |\n|---|---|---|---|---|')
    for mode in modes:
        row = found[mode]
        weekly = row['file_mb'] / 7 if mode == 'release' else 0
        print(f"| {mode} | {row['file_mb']:.2f} MB | {row['git_mb']:.4f} MB | {row['git_mb'] * args.a_day + weekly:.1f} MB | {row['seconds']:.2f} |")
    return found


if __name__ == '__main__':
    main()
