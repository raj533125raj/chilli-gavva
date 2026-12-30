#!/usr/bin/env python3
"""The great drill (Y1-G-1): everything is gone; one command brings the robot back and measures every step.

  python3 tools/memory_drill.py --work ~/th-drill                        three returns: Mac copy, chat copy, 30-day-old copy
  python3 tools/memory_drill.py --work ~/th-drill --day 24               and one full simulated day of the robot afterwards
  python3 tools/memory_drill.py --work ~/th-drill --workflow             and the real steps of agent.yml in the new repository

Only made-up data: --database takes the plain database of a simulated day, else one is made here. GitHub is the stand-in of
tools/memory_world.py, the owner's chat is a folder. Nothing real is read, nothing leaves this machine, so the minutes of the
network are not in the numbers.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import datetime as dt
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import time
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import memory_chat                               # noqa: E402
import memory_code                               # noqa: E402
import state_store as store                      # noqa: E402
from scripts import db_crypt                     # noqa: E402
from tools import memory_copy, memory_growth, memory_rebuild, robot_day_sim    # noqa: E402
from tools.memory_world import FakeGitHub        # noqa: E402

KEY = 'made up for the drill only'
NOW = dt.datetime(2026, 11, 16, 12, 5, tzinfo=dt.timezone.utc)


def git(folder, *args):
    return subprocess.run(['git', *args], cwd=folder, check=True, capture_output=True, text=True).stdout.strip()


def tables(path):
    """{table: rows} of a database that is only read."""
    conn = sqlite3.connect(Path(path).resolve().as_uri() + '?mode=ro', uri=True)
    try:
        names = [n for (n,) in conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
        return {n: conn.execute(f'SELECT COUNT(*) FROM "{n}"').fetchone()[0] for n in names}
    finally:
        conn.close()


def old_robot(work, database, products, products_mb):
    """The robot before the accident: its repository, its release, and the copies the owner has."""
    root, env = work / 'before', {'DB_KEY': KEY, 'DB_SQUEEZE': '1'}
    root.mkdir()
    with subprocess.Popen(['git', 'archive', 'HEAD', '--', '.', f':(exclude){store.ARCHIVE}.parts', f':(exclude){store.DATABASE}'],
                          cwd=ROOT, stdout=subprocess.PIPE) as source:
        subprocess.run(['tar', '-x', '-C', str(root)], stdin=source.stdout, check=True)
    (root / store.POINTER).unlink(missing_ok=True)
    git(root, 'init', '-q', '-b', 'main')
    git(root, 'config', 'user.name', 'drill')
    git(root, 'config', 'user.email', 'drill@example.invalid')
    hub = FakeGitHub(work / 'hub-before', repo=root)
    writer, public = store.GitHub('owner/repo', 'made-up', hub), store.GitHub('owner/repo', '', hub, reader=True)
    plain, goods = work / 'before.db', work / 'goods'
    shutil.copyfile(database, plain) if database else memory_growth.database(plain, 6)
    shutil.copytree(products, goods) if products else goods.mkdir()
    (goods / 'filler.bin').write_bytes(os.urandom(int(products_mb * 1e6)).replace(b'@', b'A'))      # no accidental e-mail address for the secret guard
    known, chat = {}, work / 'chat'
    chat.mkdir()

    def telegram(path, name, caption):
        shutil.copyfile(path, chat / name)
        return True
    for name, when in (('old', NOW - dt.timedelta(days=30)), ('new', NOW)):
        conn = sqlite3.connect(plain)
        with conn:
            conn.execute('CREATE TABLE IF NOT EXISTS drill_saves (name TEXT)')
            conn.execute('INSERT INTO drill_saves VALUES (?)', (name,))
        conn.close()
        db_crypt.encrypt(str(plain), str(root / store.DATABASE), environ=env)
        db_crypt.pack_products(str(goods), str(root / store.ARCHIVE), environ=env)
        store.prepare_save(root, writer)
        git(root, 'add', '-A')
        git(root, 'add', '-f', store.DATABASE, store.POINTER)
        git(root, 'commit', '-qm', f'save {name}')
        copy, _new = memory_copy.take(public, work / 'mac', now=when)
        known[name] = (copy, tables(plain))
    state = str(work / 'chat-state.db')
    memory_chat.switch(True, state)
    memory_chat.send_due(telegram, root, state, NOW, writer, seconds=9999, sleep=lambda s: None)
    known['chat'] = (chat, tables(plain))
    return known


def back(work, name, copy, expected):
    """One return into nothing, looked at from a fresh machine. {step: seconds}"""
    empty, place = work / f'{name}.git', work / f'{name}-machine'
    subprocess.run(['git', 'init', '-q', '--bare', '-b', 'main', str(empty)], check=True)
    client = store.GitHub('owner/new', 'made-up', FakeGitHub(work / f'hub-{name}'))
    times = memory_rebuild.rebuild(copy, work / f'{name}-back', KEY, str(empty), client, say=lambda words: None)
    start = time.monotonic()
    place.mkdir()
    repo = place / 'repo'
    git(work, 'clone', '-q', str(empty), str(repo))
    store.restore_archive(repo, client)
    db_crypt.decrypt(str(repo / store.DATABASE), str(repo / 'agent_data.db'), environ={'DB_KEY': KEY})
    db_crypt.unpack_products(str(repo / store.ARCHIVE), str(repo / 'exported_content/products'), environ={'DB_KEY': KEY})
    found = tables(repo / 'agent_data.db')
    wrong = [what for what, good in (
        ('state', found == expected), ('products', (repo / 'exported_content/products').is_dir()),
        ('schedule', 'cron' in (repo / '.github/workflows/agent.yml').read_text()),
        ('website data', json.loads((repo / 'web/data/status.json').read_text()))) if not good]
    times['a fresh machine opens everything'] = time.monotonic() - start
    if wrong:
        raise SystemExit(f'{name}: NOT back: {", ".join(wrong)}')
    return times, repo


def day(repo, hours, work):
    """A full simulated day that begins with the restored database and products (tools/robot_day_sim.py)."""
    made = robot_day_sim.make_sandbox

    def sandbox(base, *_more):
        paths = made(base, repo)
        shutil.copyfile(repo / 'agent_data.db', paths['code'] / 'agent_data.db')
        shutil.copytree(repo / 'exported_content/products', paths['code'] / 'exported_content/products', dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns('filler.bin'))
        return paths
    with mock.patch.object(robot_day_sim, 'make_sandbox', sandbox):
        return robot_day_sim.simulate(hours=hours, every=60, start=NOW.strftime('%Y-%m-%dT%H:%M:%SZ'), keep=str(work / 'day'))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--work', required=True, type=Path, help='a new folder outside the repository')
    parser.add_argument('--database', type=Path)
    parser.add_argument('--products', type=Path)
    parser.add_argument('--products-mb', type=float, default=300)
    parser.add_argument('--day', type=float, default=0, metavar='HOURS')
    parser.add_argument('--workflow', action='store_true')
    args = parser.parse_args(argv)
    work = args.work.expanduser().resolve()
    if work.exists() or ROOT in work.parents:
        parser.error('--work must be a new folder outside the repository')
    work.mkdir(parents=True)
    known, good, repo = old_robot(work, args.database, args.products, args.products_mb), True, None
    names = (('new', 'newest copy on the Mac'), ('chat', 'copy in the chat'), ('old', 'copy 30 days old'))
    with ThreadPoolExecutor(3) as pool:                 # side by side: the drill is shorter, each number rather too high
        jobs = {name: pool.submit(back, work, name, *known[name]) for name, _words in names}
    for name, words in names:
        times, repo_now = jobs[name].result()
        repo = repo or repo_now
        print(f'{words}: back in {sum(times.values()) / 60:.1f} minutes')
        for step, seconds in times.items():
            print(f'   {seconds:6.1f} s  {step}')
    if args.workflow:
        from tools import workflow_rehearsal
        (repo.parent / 'source.json').write_text(json.dumps(str(ROOT)))
        start = time.monotonic()
        rows = workflow_rehearsal.rehearse(repo, None, ('normal',), real_key=KEY)
        good = good and all(row['result'] == 'success' for row in rows)
        print(f'agent.yml in the new repository: {len(rows)} runs, {"all good" if good else "NOT good"}, {time.monotonic() - start:.0f} s')
    if args.day:
        start, report = time.monotonic(), day(repo, args.day, work)
        fresh = tables(work / 'day/robot/agent_data.db')
        lost = [n for n, rows in known['new'][1].items() if n.startswith('drill_') and fresh.get(n) != rows]
        errors = len(report.get('errors', []))
        good = good and not lost and not errors
        print(f'{args.day:.0f} hours of robot life after it: {report.get("runs")} runs, {errors} errors, memory kept: {not lost}, {time.monotonic() - start:.0f} s')
    return int(not good)


if __name__ == '__main__':
    raise SystemExit(main())
