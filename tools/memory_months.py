#!/usr/bin/env python3
"""A restore drill for every month (Y1 list): a made-up history of encrypted saves, one every second day, cleaned up by the robot's own rule after
each; then every month is brought back with tools/memory_back.py, opened with the key, and asked what the robot knew.

  python3 tools/memory_months.py [--months 14]
"""
import argparse
import contextlib
import datetime as dt
import hashlib
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import state_store as store                      # noqa: E402
from scripts import db_crypt                     # noqa: E402
from tools import memory_back, memory_diff       # noqa: E402
from tools.memory_world import FakeGitHub        # noqa: E402

KEY, LAST = {'DB_KEY': 'made up for the months'}, dt.datetime(2027, 12, 20, 21, tzinfo=dt.timezone.utc)


def rehearse(months=14, say=print):
    """{month: '' or what is wrong}"""
    with tempfile.TemporaryDirectory(prefix='memory-months-') as folder:
        work = Path(folder)
        hub = FakeGitHub(work / 'hub', now=lambda: LAST)
        client = store.GitHub('owner/repo', 'made-up', hub)
        client.json('POST', '/releases', {'tag_name': 'robot-state'})
        for words in (['init', '-q'], ['-c', 'user.name=m', '-c', 'user.email=m@example.invalid', 'commit', '-q', '--allow-empty', '-m', 'no saves in git']):
            subprocess.run(['git', *words], cwd=work, check=True)
        live, goods = work / 'agent_data.db', work / 'goods'
        goods.mkdir()
        with contextlib.closing(sqlite3.connect(live)) as conn, conn:
            conn.execute('CREATE TABLE approvals (id INTEGER PRIMARY KEY, ts TEXT, status TEXT)')
        first = (LAST - dt.timedelta(days=30 * months)).replace(day=1)
        archive, days = '', (LAST - first).days + 1

        def put(kind, path, at, more=''):
            data = path.read_bytes()
            mark = hashlib.sha256(data).hexdigest()
            return hub.add(f'{kind}-{mark[:16]}' + ('.db.enc' if kind == 'state' else '.tar.gz.enc'), data, f'sha256:{mark}{more}', at)['name']

        for number in range(0, days, 2):
            at = first + dt.timedelta(days=number)
            with contextlib.closing(sqlite3.connect(live)) as conn, conn:
                conn.execute('INSERT INTO approvals (ts, status) VALUES (?,?)', (at.strftime('%Y-%m-%dT%H:%M'), 'approved'))
            if number % 6 == 0:
                (goods / 'pack.txt').write_text(f'pack of day {number}')
                db_crypt.pack_products(str(goods), str(work / 'p.enc'), environ=KEY)
                archive = put('products', work / 'p.enc', at)
            db_crypt.encrypt(str(live), str(work / 's.enc'), environ=KEY)
            newest = put('state', work / 's.enc', at + dt.timedelta(minutes=1), ' ' + archive)
            for gone in store.removable(hub.rows(), {newest, archive}, at + dt.timedelta(minutes=2)):
                hub.remove(gone['id'])
        kept = hub.rows()
        say(f'{len(range(0, days, 2))} saves over {days} days made, {len(kept)} files kept by the rule')
        answer, month = {}, first.date()
        while month <= LAST.date():
            ahead = (month.replace(day=28) + dt.timedelta(days=5)).replace(day=1)
            asked, start, wrong, words = min(ahead - dt.timedelta(days=1), LAST.date()), time.monotonic(), '', ''
            target = work / f'back-{month:%Y-%m}'
            try:
                found, _ = memory_back.bring_back(asked, target, client, work)
                db_crypt.decrypt(str(target / store.DATABASE), str(target / 'open.db'), environ=KEY)
                db_crypt.unpack_products(str(target / store.ARCHIVE), str(target / 'goods'), environ=KEY)
                number = (found - first.date()).days
                known = dict(memory_diff.then(target / 'open.db'))
                words = f"{known['approvals']}, newest approval {known['newest approval']}"
                if (found.year, found.month) != (month.year, month.month):
                    wrong = f'another month came back: {found}'
                elif known['approvals'] != f'approved {number // 2 + 1}':
                    wrong = f"knows {known['approvals']}, expected {number // 2 + 1}"
                elif (target / 'goods/pack.txt').read_text() != f'pack of day {number - number % 6}':
                    wrong = 'products of another day'
            except (store.StoreError, db_crypt.CryptError, OSError, KeyError) as exc:
                wrong = f'{type(exc).__name__}: {exc}'
            answer[f'{month:%Y-%m}'] = wrong
            say(f'{month:%Y-%m}: {wrong or "opens, " + words} ({time.monotonic() - start:.1f} s)')
            month = ahead
    return answer


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--months', type=int, default=14)
    return int(any(rehearse(parser.parse_args(argv).months).values()))


if __name__ == '__main__':
    raise SystemExit(main())
