#!/usr/bin/env python3
"""V6-H-1: sixty bad days. Shop, Telegram, AI, GitHub and Pinterest each fail in six ways, for one hour or three days.

  python tools/bad_days.py [--only REGEX] [--jobs 3] [--out FILE.json] [--table docs/V6-BAD-DAYS.md]

Each case plays six robot days (three runs a day) with the robot's own code against fakes that remember what they
were given. The trouble starts on the second day. Afterwards everything must be there exactly once: every pack
listed, the sale told (a second time only when the answer got lost, and marked) and counted, the pins posted, the
files saved, the AI answering. The network is closed.
"""
import argparse
import collections
import contextlib
import datetime as dt
import io
import json
import multiprocessing
import os
import pickle
from pathlib import Path
import re
import shutil
import sqlite3
import sys
import tempfile
import time
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[1]
for folder in (ROOT, ROOT / 'tools'):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))
import month_rehearsal as month  # noqa: E402

SERVICES = ('shop', 'telegram', 'ai', 'github', 'pinterest')
TROUBLES = {'down': 'no connection', 'slow': 'does the work, but the answer comes too late', 'half': 'the answer is cut in the middle',
            'strange': 'an answer that is not from this service', 'limit': 'too many requests (429)', 'broken': 'server error (500)'}
LENGTHS = {'hour': 'one hour', 'days': 'three days'}
RUNS = ((3, 30), (9, 0), (14, 15))     # 09:00, 14:30 and 19:45 in India
DAYS = 6
PACKS = 3
HOSTS = {'api.gumroad.com': 'shop', 'storage.example.com': 'shop', 'api.telegram.org': 'telegram', 'api.groq.com': 'ai',
         'generativelanguage.googleapis.com': 'ai', 'api.github.com': 'github', 'uploads.github.com': 'github', 'api.pinterest.com': 'pinterest'}


class Body(io.BytesIO):
    status, headers = 200, {'ETag': '"part"'}


def answer(data):
    body = Body(json.dumps(data).encode())
    body.headers = {'ETag': '"part"'}
    return body


class World(month.World):
    """All five services behind one door."""

    def __init__(self):
        super().__init__()
        self.service = self.trouble = self.length = ''
        self.phone, self.saves, self.answers, self.assets, self.stored, self.hit = [], [], [], [], {}, 0

    def bad(self):
        """The trouble starts with the first run of the second day; 'an hour' is that one run."""
        first = month.START + dt.timedelta(days=1)
        if self.length == 'hour':
            return self.now == first + dt.timedelta(hours=RUNS[0][0], minutes=RUNS[0][1])
        return first <= self.now < first + dt.timedelta(days=3)

    def real(self, request, timeout=30):
        url, method = urlsplit(request.full_url), request.get_method()
        kind = HOSTS.get(url.hostname)
        if kind == 'telegram':
            data = json.loads(request.data or b'{}')
            if url.path.endswith('/sendMessage'):
                self.phone.append((self.now, str(data.get('text'))))
            return answer({'ok': True, 'result': {'message_id': len(self.phone)}})
        if kind == 'ai':
            return answer({'choices': [{'message': {'content': 'A calm answer.'}}], 'candidates': [{'content': {'parts': [{'text': 'A calm answer.'}]}}]})
        if kind == 'github':
            if method == 'GET' and '/releases/tags/' in url.path:
                return answer({'id': 7})
            if method == 'GET' and url.path.endswith('/7/assets'):
                return answer(self.assets)
            if method == 'POST' and url.hostname == 'uploads.github.com':
                raw = request.data.read() if hasattr(request.data, 'read') else request.data
                ask = parse_qs(url.query)
                self.assets.append({'id': len(self.stored) + 1, 'name': ask['name'][0], 'label': ask.get('label', [''])[0], 'size': len(raw),
                                    'state': 'uploaded', 'created_at': str(len(self.stored))})
                self.stored[len(self.stored) + 1] = raw
                return answer(self.assets[-1])
            if method == 'DELETE':
                gone = int(url.path.rsplit('/', 1)[1])
                self.assets = [row for row in self.assets if row['id'] != gone]
                return Body()
            raise AssertionError((method, url.path))
        return super().open(request, timeout)

    def open(self, request, timeout=30, **_more):
        kind = HOSTS.get(urlsplit(request.full_url).hostname)
        if kind is None:
            raise AssertionError('unknown host ' + str(urlsplit(request.full_url).hostname))
        if kind != self.service or not self.bad():
            return self.real(request, timeout)
        self.hit += 1
        if self.trouble == 'down':
            raise OSError('no route')
        if self.trouble == 'limit':
            raise HTTPError(request.full_url, 429, 'too many', {'Retry-After': '30'}, io.BytesIO(b'{"error":{"message":"rate limit"}}'))
        if self.trouble == 'broken':
            raise HTTPError(request.full_url, 500, 'oops', {}, io.BytesIO(b'oops'))
        if self.trouble == 'strange':
            return Body(b'<html>Please log in to this wifi</html>')
        good = self.real(request, timeout)       # 'slow' and 'half': the service did the work, the robot does not hear it well
        if self.trouble == 'slow':
            raise TimeoutError('too late')
        data = good.read()
        return Body(data[:len(data) // 2])


class Clock:
    """The time module, with the rehearsal's time of day."""

    def __init__(self, world):
        self.world = world

    def time(self):
        return self.world.now.timestamp()

    def __getattr__(self, name):
        return getattr(time, name)


@contextlib.contextmanager
def stage(root, world, service=''):
    """The robot in this folder, with the fake world around it: {name: step} of one robot run."""
    import guardrails
    import gumroad_api
    import gumroad_autolist as auto
    import gumroad_sales
    import llm_provider_state
    import llm_router
    import message_diet
    import notify
    import pin_ready
    import pinterest_api
    import product_builder as builder
    import state_store
    import tg_listed
    db, products = str(root / 'agent_data.db'), root / 'products'
    env = {'GUMROAD_ACCESS_TOKEN': 'fixture-gumroad', 'TELEGRAM_CHAT_ID': month.CHAT, 'TELEGRAM_BOT_TOKEN': '1:fixture',
           'GROQ_API_KEY': 'fixture-groq', 'CHILLI_PRODUCTS_DIR': str(products), 'CHILLI_MARKETING_DIR': str(products / 'marketing')}

    def shut(*_args, **_kwargs):
        raise AssertionError('left the rehearsal')
    client = gumroad_api.Client('fixture-gumroad', opener=world.open, sleep=lambda _seconds: None)
    github = state_store.GitHub('someone/something', 'fixture-github', world.open)

    def send(text):
        return notify.send(text, db, world.now)

    def pins():
        for row in tg_listed.all_listed(db):
            pack = next((products / 'upload').glob(f"{row['id']}-*"), None)
            if pack:
                pin_ready.make_campaign_pins(pack, products / 'marketing' / pack.name / 'pinterest', world.now, row['url'])
        tokens = {'PINTEREST_ACCESS_TOKEN': 'fixture-pin', 'PINTEREST_BOARD_ID': 'board-fixture'}
        return pinterest_api.run(db, products, world.now, tokens, pinterest_api.Client('fixture-pin', 'board-fixture', world.open), send)

    def save():
        (root / 'products.tar.gz.enc').write_bytes(b'packs ' + world.now.isoformat().encode())
        world.saves.append(state_store.prepare_save(root, github))

    def ask():
        world.answers.append(llm_router.chat(f'Say something calm for {world.now.isoformat()}', db_path=db, use_cache=False))
    steps = {'shop': lambda: auto.run(db, products, world.now, client, send), 'sales': lambda: gumroad_sales.watch(db, world.now, client, send)}
    steps.update({'pinterest': {'pins': pins}, 'github': {'save': save}, 'ai': {'ai': ask}}.get(service, {}))
    steps['cards'] = lambda: message_diet.scheduled(send, db, world.now)
    with contextlib.ExitStack() as stack:
        for patched in (patch.dict(os.environ, env), patch.object(builder, 'PRODUCTS_DIR', str(products)), patch.object(guardrails, 'DB_PATH', db),
                        patch.object(guardrails, 'KILL_FILE', str(root / 'KILL_SWITCH')),
                        patch.object(notify, '_telegram_configured', return_value=(True, '1:fixture', month.CHAT)),
                        patch('urllib.request.urlopen', side_effect=world.open), patch('time.sleep', lambda _seconds: None),
                        # A resting AI provider rests on the rehearsal's clock: a pretend day takes seconds here.
                        patch.object(llm_router, '_now', lambda: world.now.astimezone(dt.timezone.utc).replace(tzinfo=None)),
                        patch.object(llm_provider_state, 'time', Clock(world)),
                        patch('socket.socket.connect', side_effect=shut), patch('socket.create_connection', side_effect=shut)):
            stack.enter_context(patched)
        if not world.phone and not world.changes:
            made = month.add_packs(db, products, PACKS)
            if len(made) != PACKS:
                raise AssertionError('the packs for the rehearsal are not ready')
            world.now = month.START + dt.timedelta(hours=2)
            auto.maybe_start(db, products, world.now, client, send)
        yield steps, lambda: collections.Counter(row['state'] for row in auto.records(db).values())


def live_day(world, steps, day, crashes):
    for number, (hour, minute) in enumerate(RUNS):
        world.now = month.START + dt.timedelta(days=day, hours=hour, minutes=minute)
        if (day, number) == (1, 0) and world.api.products:       # a buyer, minutes before the trouble begins
            pid = sorted(world.api.products)[0]
            world.api.sales.insert(0, {'id': 'sale-1', 'product_id': pid, 'created_at': world.now.isoformat(), 'price': 200, 'currency': 'usd', 'paid': True})
        for name, call in steps.items():
            try:
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    call()
            except Exception as problem:
                crashes[f'{name}: {type(problem).__name__}: {str(problem)[:100]}'] += 1


def prepare(folder):
    """A small shop after one good day, played once and copied for every case (the good day is the same for all)."""
    root, world, crashes = folder / 'robot', World(), collections.Counter()
    (root / 'products').mkdir(parents=True)
    with stage(root, world) as (steps, _states):
        live_day(world, steps, 0, crashes)
    if crashes:
        raise AssertionError(f'the good day is not good: {dict(crashes)}')
    (folder / 'world.pickle').write_bytes(pickle.dumps(world))
    return folder


def play(case, prepared):
    """{'case', 'problems', ...} of one bad day; `prepared` is the folder prepare() filled."""
    service, trouble, length = case.split('/')
    world, crashes = pickle.loads((prepared / 'world.pickle').read_bytes()), collections.Counter()
    world.service, world.trouble, world.length = service, trouble, length
    with tempfile.TemporaryDirectory(prefix='bad_') as tmp:
        root = Path(tmp) / 'robot'
        shutil.copytree(prepared / 'robot', root)
        with stage(root, world, service) as (steps, states):
            for day in range(1, DAYS):
                live_day(world, steps, day, crashes)
            with contextlib.closing(sqlite3.connect(root / 'agent_data.db')) as conn:
                counted = conn.execute('SELECT COALESCE(SUM(count),0) FROM sales').fetchone()[0]
            return judge(case, world, crashes, world.saves, world.answers, counted, states())


def judge(case, world, crashes, ledger, answers, counted, states):
    import notification_hours
    service, trouble, length = case.split('/')
    problems = [f'crash ({count}x) {text}' for text, count in crashes.items()]
    if not world.hit:
        problems.append('the trouble never met the robot')
    names = collections.Counter(row['name'] for row in world.api.products.values())
    problems += [f'sold twice: {name}' for name, count in names.items() if count > 1]
    per_day = collections.Counter(notification_hours.local_now(moment).date() for moment, _method, pid, rest, _fields in world.changes if rest == 'enable')
    problems += [f'{count} new listings in one day' for count in per_day.values() if count > 2]
    live = sum(row.get('published') is True for row in world.api.products.values())
    if live < PACKS:
        problems.append(f'only {live} of {PACKS} packs are for sale at the end {dict(states)}')
    told = [text for _moment, text in world.phone if text.startswith('Sale vachindi')]
    from gumroad_sales import MAYBE
    marked = [text for text in told if MAYBE.strip() in text]        # "this may have come before": once, after a lost answer
    if not told or len(told) - len(marked) > 1 or len(marked) > 1:
        problems.append(f'the sale was told {len(told)} times')
    if counted != 1:
        problems.append(f'the sale was counted {counted} times')
    problems += [f'said twice on one day: {text[:70]!r}' for (_day, text), count in
                 collections.Counter((moment.date(), text) for moment, text in world.phone).items() if count > 1]
    if service == 'pinterest':
        pins = collections.Counter((pin['title'], pin['link']) for pin in world.api.pins)
        problems += [f'posted twice: {title}' for (title, _link), count in pins.items() if count > 1]
        if not pins:
            problems.append('no pin was posted at all')
    if service == 'github' and not (ledger and ledger[-1].get('release_ok') is True):
        problems.append('the files are not saved again after the trouble')
    if service == 'ai' and not (answers and answers[-1]):
        problems.append('the AI is not asked again after the trouble')
    return {'case': case, 'problems': problems, 'met': world.hit, 'live': live, 'messages': len(world.phone), 'unlisted': len(world.api.products) - live}


def cases():
    return [f'{service}/{trouble}/{length}' for service in SERVICES for trouble in TROUBLES for length in LENGTHS]


def _one(args):
    try:
        return play(*args)
    except Exception as problem:
        return {'case': args[0], 'problems': [f'the case itself broke: {type(problem).__name__}: {problem}'], 'met': 0, 'live': 0, 'messages': 0, 'unlisted': 0}


def table(rows):
    good = sum(not row['problems'] for row in rows)
    lines = ['# Sixty bad days', '', f'{good} of {len(rows)} cases end well: nothing sold, posted, counted or told twice, limits kept, and everything works again afterwards.', '',
             '| Service | Trouble | How long | Bad answers met | For sale at the end (packs, free samples, sets) | Messages in 6 days | Result |', '|---|---|---|---|---|---|---|']
    for row in rows:
        service, trouble, length = row['case'].split('/')
        lines.append(f"| {service} | {TROUBLES[trouble]} | {LENGTHS[length]} | {row['met']} | {row['live']} | {row['messages']} | "
                     + ('good' if not row['problems'] else '; '.join(row['problems']).replace('|', '/')[:300]) + ' |')
    return '\n'.join(lines) + '\n'


def run(only='', jobs=3, out=None):
    os.environ.setdefault('CHILLI_TEST', '1')
    rows = {row['case']: row for row in json.loads(out.read_text())} if out and out.exists() else {}
    wanted = [case for case in cases() if re.search(only, case)]
    todo = [case for case in wanted if case not in rows]
    with tempfile.TemporaryDirectory(prefix='bad_shop_') as folder:
        prepared = prepare(Path(folder))
        with multiprocessing.get_context('spawn').Pool(jobs, maxtasksperchild=6) as pool:
            for row in pool.imap_unordered(_one, [(case, prepared) for case in todo]):
                rows[row['case']] = row
                if out:
                    out.write_text(json.dumps(list(rows.values()), indent=1))
    return [rows[case] for case in wanted]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--only', default='')
    parser.add_argument('--jobs', type=int, default=3)
    parser.add_argument('--table')
    parser.add_argument('--out', type=Path, help='keeps finished cases; a second start goes on with the others')
    args = parser.parse_args(argv)
    rows = run(args.only, args.jobs, args.out)
    if args.table:
        Path(args.table).write_text(table(rows))
    for row in rows:
        print(('good ' if not row['problems'] else 'BAD  ') + row['case'], row['met'], row['live'], row['messages'], *row['problems'], sep=' | ')
    return int(any(row['problems'] for row in rows))


if __name__ == '__main__':
    raise SystemExit(main())
