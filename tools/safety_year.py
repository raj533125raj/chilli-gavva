#!/usr/bin/env python3
"""safety_year.py - 366 robot days with all parts on and trouble from the book (Y5-J-1).

  python3 tools/safety_year.py [--days 366] [--seed 1] [--json FILE]

From 1 June 2027: New Year and 29 February 2028 are inside. Five runs a day with the robot's own shop, sales, pins, save, AI, cards and team parts; the
world outside is the fake one of tools/bad_days.py. Real runs come about every 30 minutes; five a day keep the rehearsal short, so a lost run weighs more here.
Trouble: as often as in docs/Y5-FAILURES.md (72 in 76 days) a run does not start, dies in the middle, or can not save: then the robot's memory is the one of
the run before, while the world has moved on. Every week one service fails for one to nine runs. One week has no internet at all. The Pinterest key ends.
"""
import argparse
import collections
import contextlib
import datetime as dt
import io
import json
import os
from pathlib import Path
import random
import shutil
import sqlite3
import sys
import tempfile
import time
from unittest import mock
from urllib.error import HTTPError
from urllib.request import Request
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
for folder in (ROOT, ROOT / 'tools'):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))
os.environ.setdefault('CHILLI_TEST', '1')
import bad_days
import month_rehearsal as month

START = dt.datetime(2027, 6, 1, tzinfo=dt.timezone.utc)
HOURS = ((3, 15), (6, 0), (10, 0), (14, 15), (18, 0))
OFFLINE = (200, 207)                       # days without any internet
KEY_ENDS, KEY_NEW = 90, 93                 # days between which the Pinterest key is dead
# what the book of failures says a run can suffer, with its number of times (red tests are not here: then the last good code runs)
BOOK = (('not started', 12), ('died', 5), ('not saved', 9))


class Killed(BaseException):
    """The machine is gone in the middle of a run."""


class World(bad_days.World):
    def __init__(self):
        super().__init__()
        self.calls, self.kill_at, self.offline, self.key_dead = 0, 0, False, False

    def bad(self):
        return bool(self.service)

    def real(self, request, timeout=30):
        url = urlsplit(request.full_url)
        if url.path in ('/v2/user', '/v5/user_account'):
            return bad_days.answer({'success': True, 'user': {'user_id': 'x'}, 'username': 'x'})
        if url.hostname == 'api.pinterest.com' and url.path == '/v5/boards' and request.get_method() == 'GET':
            return bad_days.answer({'items': [{'id': 'board-fixture', 'name': 'Chilli Gavva'}]})
        return super().real(request, timeout)

    def open(self, request, timeout=30, **more):
        self.calls += 1
        if self.kill_at and self.calls >= self.kill_at:
            raise Killed()
        if self.offline:
            raise OSError('no internet')
        if self.key_dead and urlsplit(request.full_url).hostname == 'api.pinterest.com':
            raise HTTPError(request.full_url, 401, 'no', {}, io.BytesIO(b'{"code":2,"message":"Authentication failed."}'))
        return super().open(request, timeout, **more)


@contextlib.contextmanager
def draw_once():
    """The same pack gets the same pictures every time: draw them once. Everything that decides or sends stays real."""
    import pin_ready
    import PIL.Image
    import selltest_posts
    done, real_pins, real_save, real_posts, posts = set(), pin_ready.make_campaign_pins, PIL.Image.Image.save, selltest_posts._assets, {}

    def pins(pack, folder, *args, **kwargs):
        key = (str(pack), str(args[1:]), str(kwargs))
        if key not in done or not Path(folder).is_dir():
            real_pins(pack, folder, *args, **kwargs)
            done.add(key)

    def save(image, target, format=None, **params):
        return real_save(image, target, format, **({'compress_level': 1} if str(target).endswith('.png') or format == 'PNG' else {}), **{k: v for k, v in params.items() if k not in ('optimize', 'compress_level')})

    def assets(*args, **kwargs):
        key = str(args) + str(kwargs)
        found = posts.get(key)
        if found is None or not all(Path(path).exists() for path in _paths(found)):
            found = posts[key] = real_posts(*args, **kwargs)
        return found
    with mock.patch.object(pin_ready, 'make_campaign_pins', pins), mock.patch.object(PIL.Image.Image, 'save', save), mock.patch.object(selltest_posts, '_assets', assets):
        yield


def _paths(value):
    if isinstance(value, dict):
        value = list(value.values())
    if isinstance(value, (list, tuple)):
        return [path for item in value for path in _paths(item)]
    return [value] if isinstance(value, Path) or isinstance(value, str) and value.startswith('/') else []


def plan(days, seed):
    """{(day, run): what happens to this run} and {(day, run): (service, trouble)}"""
    dice, runs, services = random.Random(seed), {}, {}
    kinds = [kind for kind, times in BOOK for _ in range(times)]
    for day in range(2, days):
        if dice.random() < 26 / 76:
            runs[(day, dice.randrange(len(HOURS)))] = dice.choice(kinds)
        if day % 7 == 3:
            service, trouble, first = dice.choice(bad_days.SERVICES), dice.choice(list(bad_days.TROUBLES)), dice.randrange(len(HOURS))
            for step in range(dice.choice((1, 1, 1, 2, 5, 9))):
                at = day * len(HOURS) + first + step
                services[divmod(at, len(HOURS))] = (service, trouble)
    return runs, services


def play(days=366, seed=1, log=lambda text: None):
    import cowork_channel
    import gumroad_autolist as auto
    import gumroad_sales
    import notification_hours
    import safety_keys
    began, runs, services = time.monotonic(), *plan(days, seed)
    world, crashes, lost, good_days, sold, longest, sizes = World(), collections.Counter(), [], set(), [], 0, []
    dice = random.Random(seed + 1)
    with tempfile.TemporaryDirectory(prefix='year_') as tmp, draw_once(), mock.patch.object(month, 'START', START), contextlib.ExitStack() as stack:
        root, spare = Path(tmp) / 'robot', Path(tmp) / 'before'
        (root / 'products').mkdir(parents=True)
        # One stage per service gives its extra step; the last one stays open around the year.
        extra = {}
        for service in ('pinterest', 'github', 'ai'):
            steps, _states = stack.enter_context(bad_days.stage(root, world, service))
            extra.update({name: call for name, call in steps.items() if name not in ('shop', 'sales', 'cards')})
            base = steps
        db = str(root / 'agent_data.db')
        for switch in month.SWITCHES:
            auto.put(switch, True, db)
        def keys():
            def ask(url, headers, data=None):
                try:
                    with world.open(Request(url, data=data, headers=headers)) as reply:
                        return 200, json.loads(reply.read() or b'{}')
                except HTTPError as problem:
                    return problem.code, {}
                except (OSError, ValueError):
                    return 0, {}
            safety_keys.check(db, world.now, {'PINTEREST_ACCESS_TOKEN': 'fixture-pin'}, ask, only=['pinterest'])
        order = [('sales', base['sales']), ('shop', base['shop']), *extra.items(), ('parts', lambda: cowork_channel.queue(db, world.now)), ('keys', keys), ('cards', base['cards'])]
        for day in range(days):
            world.offline, world.key_dead = OFFLINE[0] <= day < OFFLINE[1], KEY_ENDS <= day < KEY_NEW
            for number, (hour, minute) in enumerate(HOURS):
                world.now = START + dt.timedelta(days=day, hours=hour, minutes=minute)
                if day % 9 == 5 and number == 2 and world.api.products and not world.offline:
                    pid = sorted(world.api.products)[len(sold) % len(world.api.products)]
                    sold.append({'id': f'sale-{day}', 'product_id': pid, 'created_at': world.now.isoformat(), 'price': 200, 'currency': 'usd', 'paid': True, 'refunded': False})
                    world.api.sales.insert(0, sold[-1])
                if day % 90 == 50 and number == 1 and sold:
                    sold[-1]['refunded'] = True
                world.service, world.trouble = services.get((day, number), ('', ''))
                harm, world.calls, world.kill_at = runs.get((day, number), ''), 0, 0
                if harm == 'not started':
                    lost.append((day, number, harm))
                    continue
                if harm:
                    shutil.rmtree(spare, ignore_errors=True)
                    shutil.copytree(root, spare)
                    world.kill_at = dice.randrange(1, 12) if harm == 'died' else 0
                start, whole = time.monotonic(), True
                for name, call in order:
                    if name == 'pins' and number != 2:       # the posting part once a day
                        continue
                    try:
                        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                            call()
                    except Killed:
                        whole = False
                        break
                    except Exception as problem:
                        whole = False
                        if not (world.offline or world.service or name == 'save'):
                            crashes[f'{name}: {type(problem).__name__}: {str(problem)[:90]}'] += 1
                longest = max(longest, time.monotonic() - start)
                world.kill_at = 0
                if harm:
                    for old in ('agent_data.db', 'agent_data.db-wal', 'agent_data.db-shm'):
                        (root / old).unlink(missing_ok=True)
                        if (spare / old).exists():
                            shutil.copy2(spare / old, root / old)
                    shutil.rmtree(root / 'products')
                    shutil.copytree(spare / 'products', root / 'products')
                    lost.append((day, number, harm))
                elif whole or world.service:
                    good_days.add(day)
            if day % 30 == 29:
                sizes.append(round(os.path.getsize(db) / 1024))
                log(f'day {day + 1}: {len(world.phone)} messages, {len(world.api.products)} products, {len(lost)} lost runs, database {sizes[-1]} KB, {time.monotonic() - began:.0f} s')
        counted = sum(row['sales'] for row in gumroad_sales.counts(db))
        with contextlib.closing(sqlite3.connect(db)) as conn:
            seen = {sale for (sale,) in conn.execute('SELECT sale_id FROM gumroad_sales')}
            free = {str(pid) for (pid,) in conn.execute('SELECT a.product_id FROM gumroad_attempts a JOIN gumroad_samples s ON s.aid=a.aid')}
            tables = sorted(((conn.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0], name) for (name,) in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")), reverse=True)[:5]
    local = lambda moment: notification_hours.local_now(moment).date().isoformat()
    per_day = collections.Counter(local(moment) for moment, _text in world.phone)
    names = collections.Counter(row['name'] for row in world.api.products.values())
    listed = collections.Counter(local(moment) for moment, _m, _pid, rest, _f in world.changes if rest == 'enable')
    told = [text for _moment, text in world.phone if text.startswith('Sale vachindi')]
    twice = {text[:70]: count for (_day, text), count in collections.Counter((local(moment), text) for moment, text in world.phone).items() if count > 1}
    pins = collections.Counter((pin['title'], pin['link']) for pin in getattr(world.api, 'pins', []))
    online = [day for day in range(days) if not OFFLINE[0] <= day < OFFLINE[1]]
    slots = {(day, number) for day, number, _harm in lost}
    row = max((sum(1 for _ in run) for run in _runs(slots)), default=0)
    return {'days': days, 'runs planned': days * len(HOURS), 'runs lost': len(lost), 'lost by': dict(collections.Counter(harm for *_a, harm in lost)), 'most lost runs in a row': row,
            'days without a good run': [day for day in online if day not in good_days], 'week without internet': [day for day in range(*OFFLINE) if day < days], 'weeks with a broken service': len({day // 7 for day, _n in services}),
            'crashes': dict(crashes), 'products': len(world.api.products), 'products twice': {name: count for name, count in names.items() if count > 1}, 'most new listings a day': max(listed.values(), default=0),
            'sales': len(sold), 'refunded': sum(sale['refunded'] for sale in sold), 'sales the robot does not know': [sale['id'] for sale in sold if sale['id'] not in seen],
            'paid and not refunded': sum(sale['product_id'] not in free and not sale['refunded'] for sale in sold), 'counted by the robot': counted, 'sales told twice': len(told) - len(set(sale['id'] for sale in sold if sale['product_id'] not in free)), 'sale messages': len(told), 'pins twice': sum(count - 1 for count in pins.values() if count > 1),
            'messages': len(world.phone), 'most messages a day': max(per_day.values(), default=0), 'same message twice a day': twice,
            'message in quiet hours': sum(notification_hours.quiet(moment) and not text.startswith('Sale') for moment, text in world.phone), 'on 29 Feb 2028': per_day.get('2028-02-29', 0), 'on 1 Jan 2028': per_day.get('2028-01-01', 0),
            'key messages': [text[:400] for _moment, text in world.phone if 'Pinterest key' in text or 'Pinterest token' in text][:6], 'database KB each month': sizes, 'biggest tables': tables, 'longest run s': round(longest, 1), 'played in s': round(time.monotonic() - began)}


def _runs(slots):
    """Groups of runs that follow each other directly."""
    group, last = [], None
    for at in sorted(day * len(HOURS) + number for day, number in slots):
        if last is not None and at != last + 1:
            yield group
            group = []
        group.append(at)
        last = at
    if group:
        yield group


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('--days', type=int, default=366)
    parser.add_argument('--seed', type=int, default=1)
    parser.add_argument('--json')
    args = parser.parse_args(argv)
    found = play(args.days, args.seed, lambda text: print(text, flush=True))
    if args.json:
        Path(args.json).write_text(json.dumps(found, indent=1, ensure_ascii=False))
    for name, value in found.items():
        print(f'{name}: {value}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
