#!/usr/bin/env python3
"""safety_deaths.py - the machine is gone in the middle of a run, at every possible place (Y5 list).

  python3 tools/safety_deaths.py [--count 0] [--part 1/3] [--json FILE] [--join FILE ...] [--table docs/Y5-DEATHS.md]

Four runs die at every one of their calls to the outside world: just before the call, or just after it did its work and before the robot heard the answer. The robot then has
the memory of the run before. The next run and the first two of the next day follow. Compared with the same days without a death: is a product there twice, unknown to the robot, with another
price or without pictures, is a sale lost, is something posted twice?
"""
import argparse
import collections
import contextlib
import copy
import datetime as dt
import io
import json
from pathlib import Path
import random
import re
import shutil
import sqlite3
import sys
import tempfile
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
for folder in (ROOT, ROOT / 'tools'):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))
import safety_year as year
import bad_days
import month_rehearsal as month

HOURS = (3, 9, 14)


class World(year.World):
    """Dies before call number kill_at, or after it did its work."""
    after, last = False, ''

    def open(self, request, timeout=30, **more):
        self.calls += 1
        if self.kill_at and self.calls == self.kill_at:
            path = re.sub(r'(?<=/)[\w-]*\d[\w-]*(?=/|$)', 'N', urlsplit(request.full_url).path)
            self.last = f'{request.get_method()} {urlsplit(request.full_url).hostname}{re.sub("/bot[^/]*", "/bot", path)}'
            if self.after:
                bad_days.World.open(self, request, timeout, **more)
            raise year.Killed()
        return bad_days.World.open(self, request, timeout, **more)

    def real(self, request, timeout=30):
        """The rehearsal's shop knows no change of a product's file; the real client can do it (replace_files)."""
        url = urlsplit(request.full_url)
        if request.get_method() == 'PUT' and re.fullmatch(r'/v2/products/[^/]+', url.path) and 'files' in json.loads(request.data):
            product, data = self.api.products[url.path.split('/')[3]], json.loads(request.data)
            assert product.get('published') is not True and set(data) == {'files'}
            product['files'] = [{'name': data['files'][0]['display_name'], 'size': len(self.api.uploads[-1])}]
            self.changes.append((self.now, 'PUT', product['id'], '', ('files',)))
            return bad_days.answer({'success': True, 'product': product})
        before = len(self.api.pins)
        result = bad_days.World.real(self, request, timeout)
        for number, pin in enumerate(self.api.pins[before:], before):
            pin.update(id=f'pin-{number + 1}', created_at=self.now.isoformat())
        return result


def facts(world, db):
    """What the shop and the robot look like now."""
    import gumroad_autolist as auto
    with contextlib.closing(sqlite3.connect(db)) as conn:
        try:
            sales = {row[0] for row in conn.execute('SELECT sale_id FROM gumroad_sales')}
        except sqlite3.OperationalError:
            sales = set()
    known = {str(row['product_id']) for row in auto.records(db).values() if row['product_id']}
    shop = world.api.products
    return {'live': collections.Counter(row['name'] for row in shop.values() if row.get('published')), 'prices': {row['name']: row.get('price') for row in shop.values() if row.get('published')},
            'unknown': sorted(row['name'] for pid, row in shop.items() if row.get('published') and str(pid) not in known), 'drafts': sum(not row.get('published') for row in shop.values()),
            'bare': sorted(row['name'] for row in shop.values() if row.get('published') and not (row.get('covers') or row.get('thumbnail_url'))), 'sales': sales,
            'pins': collections.Counter((pin['title'], pin['link']) for pin in getattr(world.api, 'pins', []))}


def judge(found, usual, sold):
    problems = [f'twice in the shop: {name}' for name, count in found['live'].items() if count > 1]
    problems += [f'live, but the robot does not know it: {name}' for name in found['unknown'] if name not in usual['unknown']]
    problems += [f'other price: {name} {price} instead of {usual["prices"][name]}' for name, price in found['prices'].items() if usual['prices'].get(name, price) != price]
    problems += [f'without pictures: {name}' for name in found['bare'] if name not in usual['bare']]
    problems += [f'sale lost: {sale}' for sale in sold if sale not in found['sales']]
    problems += [f'posted twice: {title}' for (title, _link), count in found['pins'].items() if count > max(1, usual['pins'].get((title, _link), 0))]
    if found['drafts'] > usual['drafts']:
        problems.append(f"{found['drafts'] - usual['drafts']} half-made drafts stay in the shop (buyers do not see them)")
    missing = sum(usual['live'].values()) - sum(found['live'].values())
    if missing > 0:
        problems.append(f'{missing} products fewer than without a death')
    return problems


def play(count=0, part=(1, 1), log=lambda text: None, only=None):
    import gumroad_autolist as auto
    rows, world, crashes = [], World(), collections.Counter()
    with tempfile.TemporaryDirectory(prefix='death_') as tmp, year.draw_once(), contextlib.ExitStack() as stack:
        root = Path(tmp) / 'robot'
        (root / 'products').mkdir(parents=True)
        steps = {}
        for service in ('pinterest', 'github', 'ai'):
            some, _states = stack.enter_context(bad_days.stage(root, world, service))
            steps.update(some)
        db = str(root / 'agent_data.db')
        for switch in month.SWITCHES:
            auto.put(switch, True, db)
        order = [name for name in ('sales', 'shop', 'pins', 'save', 'ai', 'cards') if name in steps]

        def run():
            for name in order:
                try:
                    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                        steps[name]()
                except year.Killed:
                    return False
                except Exception as problem:
                    crashes[f'{name}: {type(problem).__name__}: {str(problem)[:80]}'] += 1
            return True

        def at(day, number):
            world.now = month.START + dt.timedelta(days=day, hours=HOURS[number], minutes=30)
            if number == 0 and day and world.api.products:                   # one sale every morning
                pid = next(iter(sorted(pid for pid, row in world.api.products.items() if row.get('published'))), '')
                pid and world.api.sales.insert(0, {'id': f'sale-{day}', 'product_id': pid, 'created_at': world.now.isoformat(), 'price': 200, 'currency': 'usd', 'paid': True})

        def keep(name):
            target = Path(tmp) / name
            shutil.rmtree(target, ignore_errors=True)
            bad_days_copy(root, target)
            return target, copy.deepcopy(world.__dict__)

        def bring(kept, outside=True):
            shutil.rmtree(root)
            bad_days_copy(kept[0], root)
            if outside:
                world.__dict__.clear()
                world.__dict__.update(copy.deepcopy(kept[1]))

        def follow(day, number):
            """The next run of the same day, then the first two of the next day."""
            for more, turn in ((0, number + 1), (1, 0), (1, 1)):
                at(day + more, turn)
                run()
            return facts(world, db)
        starts = []
        for day in range(max(start for start, _call, _after in only) + 1 if only else 4):                    # three first runs of a day (listing, samples, prices, sales) and one quiet run
            number = 0 if day < 3 else 1
            for turn in range(number):
                at(day, turn)
                run()
            at(day, number)
            kept = keep(f'start{day}')
            world.calls = 0
            run()
            calls = world.calls
            after = keep('go on')
            usual, sold = follow(day, number), [sale['id'] for sale in world.api.sales]
            starts.append((day, number, kept, calls, usual, sold))
            log(f'start {day + 1}: a run makes {calls} calls')
            bring(after)
            for turn in range(number + 1, len(HOURS)):
                at(day, turn)
                run()
        every = [(start, call, after) for start in range(len(starts)) for call in range(1, starts[start][3] + 1) for after in (False, True)]
        random.Random(1).shuffle(every)
        every = only or every[part[0] - 1::part[1]]
        for case, (start, call, after) in enumerate(every[:count] if count else every):
            day, number, kept, calls, usual, sold = starts[start]
            bring(kept)
            world.calls, world.kill_at, world.after, world.last = 0, call, after, ''
            died = not run()
            world.kill_at = 0
            bring(kept, outside=False)          # the machine and its memory are gone, the world went on
            found = follow(day, number)
            rows.append({'day': day, 'call': call, 'at': world.last, 'after': world.after, 'died': died, 'problems': judge(found, usual, sold)})
            if rows[-1]['problems']:
                log(f'{start}:{call}:{int(after)} {world.last}: {rows[-1]["problems"]}')
            if case % 10 == 9:
                log(f'{case + 1}: {sum(bool(row["problems"]) for row in rows)} with a problem')
    return rows, dict(crashes)


def bad_days_copy(source, target):
    import safety_break_steps
    safety_break_steps.copy(source, target)


def table(rows, crashes):
    rows = [row for row in rows if row['died']]          # a run can need one call less than the first time; then nobody died
    good = sum(not row['problems'] for row in rows)
    kinds = collections.Counter(re.sub(r':.*| \d+ instead.*|^\d+ ', '', text) for row in rows for text in set(row['problems']))
    lines = ['# A run dies in the middle', '', f'Four runs, each dying at every one of its calls to the outside world: {len(rows)} deaths ({sum(row["after"] for row in rows)} of them after the call had done its work). {good} end as if nothing had happened.', '']
    lines += ['| What stays wrong on the next day | Times |', '|---|---|', *(f'| {kind} | {times} |' for kind, times in kinds.most_common())] if kinds else ['Nothing stays wrong on the next day.']
    lines += ['', '| Died at | Times | Not good |', '|---|---|---|']
    places = collections.defaultdict(lambda: [0, 0])
    for row in rows:
        places[row['at']][0] += 1
        places[row['at']][1] += bool(row['problems'])
    lines += [f'| {place} | {times} | {bad} |' for place, (times, bad) in sorted(places.items(), key=lambda pair: -pair[1][0])]
    return '\n'.join(lines) + '\n' + (f'\nCrashes of a step: {crashes}\n' if crashes else '')


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('--count', type=int, default=0, help='only so many; 0 = all')
    parser.add_argument('--part', default='1/1')
    parser.add_argument('--join', type=Path, nargs='*', help='make the table from finished parts')
    parser.add_argument('--json', type=Path)
    parser.add_argument('--table', type=Path)
    parser.add_argument('--only', nargs='*', default=[], help='START:CALL:0 or 1 (1 = after the call)')
    args = parser.parse_args(argv)
    only = [(int(start), int(call), after == '1') for start, call, after in (word.split(':') for word in args.only)]
    if args.join:
        rows, crashes = [row for path in args.join for row in json.loads(path.read_text())], {}
    else:
        rows, crashes = play(args.count, tuple(int(part) for part in args.part.split('/')), lambda text: print(text, flush=True), only)
    if args.json:
        args.json.write_text(json.dumps(rows, indent=1))
    text = table(rows, crashes)
    if args.table:
        args.table.write_text(text)
    print(text)
    return 0


if __name__ == '__main__':
    sys.exit(main())
