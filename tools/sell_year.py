#!/usr/bin/env python3
"""Y6-H-1 and I-1: a whole year of the money part with everything ON, on a stand-in shop, with made-up buyers (nothing real is called).

    python3 tools/sell_year.py --days 365                                   the year (small shop at first, two new products a day while the shelf grows)
    python3 tools/sell_year.py --days 8 --products 600 --sales 50           when it gets good (path I)
    python3 tools/sell_year.py --days 20 --profile                          which functions take the time

Buyers are quiet at first: a new shop gets a handful of visits a day, about one visit in a hundred buys, about one sale in thirty goes back; more in
January and from August to October, less in summer. These are the stand-in's numbers, not a forecast.
The shop is off for three days in May. Products here are small real files; building packs is measured by tools/sell_way.py, not here.
"""
import argparse
import collections
import contextlib
import copy
import datetime as dt
import io
import json
import math
import os
from pathlib import Path
import random
import sys
import tempfile
import time
from unittest import mock

os.environ.setdefault('CHILLI_TEST', '1')
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools')]
import sell_peak                    # noqa: E402
import sell_shop_day as base        # noqa: E402

UTC, CHAT = dt.timezone.utc, '12345'
START = dt.datetime(2026, 12, 26, 4, 30, tzinfo=UTC)
SEASON = {1: 1.6, 2: 1.1, 3: 1.0, 4: .9, 5: .8, 6: .7, 7: .8, 8: 1.3, 9: 1.3, 10: 1.1, 11: 1.0, 12: 1.2}
THINGS = ('Week', 'Month', 'Family', 'Studio', 'Weekend', 'Class', 'Team', 'Client', 'Season', 'Holiday', 'Morning', 'Evening', 'Kitchen', 'Office', 'Workshop', 'Market',
          'Festival', 'Balcony', 'Library', 'Orchard', 'Harbour', 'Museum', 'Village', 'Mountain')


class Shop(sell_peak.Shop):
    """Sales in pages of ten, newest first, as the shop gives them; every ask is counted."""
    def __init__(self):
        super().__init__()
        self.asks = collections.Counter()
        self.kept = {}

    def _up(self):
        super()._up()
        self.asks['all'] += 1

    def list_products(self):
        self._up()
        return [dict(p) for p in self.items.values()]

    def get_product(self, pid):
        return copy.copy(self._item(pid))

    def page(self, pid):
        """As gumroad_api.Client.page: read once per run unless something was sent for it."""
        if self.kept.get(pid) != (self.now, len([1 for w in self.writes if w[1] == pid])):
            self.kept[pid] = (self.now, len([1 for w in self.writes if w[1] == pid]))
            return self.get_product(pid)
        return copy.copy(self.items[pid])

    def list_sales(self, after=None, page_key=None, product_id=None):
        self._up()
        self.asks['sales pages'] += 1
        start, end = int(page_key or 0), len(self.sales)
        rows, place = [], end - 1 - start
        while place >= 0 and len(rows) < 10 and not (after and self.sales[place]['created_at'][:10] < after):
            rows.append(dict(self.sales[place]))
            place -= 1
        more = place >= 0 and not (after and self.sales[place]['created_at'][:10] < after)
        return {'sales': rows, 'next_page_key': str(end - 1 - place) if more else None}


def name_of(n):
    return f"{THINGS[n % len(THINGS)]} {sell_peak.TOPICS[n // len(THINGS) % len(sell_peak.TOPICS)]} Log {n // (len(THINGS) * len(sell_peak.TOPICS)) + 1} Sheet".replace(' 1 Sheet', ' Sheet')


@contextlib.contextmanager
def world(products):
    """(world, shop): a stand-in shop with this many products, nothing leaves this computer (used by sell_slow_shop.py)."""
    import file_upgrade
    import gumroad_autolist as auto
    import store_write
    packs = {n: name_of(n) for n in range(1, products + 1)}
    with tempfile.TemporaryDirectory(prefix='sell-slow-') as folder, contextlib.ExitStack() as stack:
        for patched in (mock.patch.multiple(base, PACKS=packs, SAMPLE=100000, BUNDLES={}, START=START), mock.patch.dict(os.environ, {'TELEGRAM_CHAT_ID': CHAT}),
                        mock.patch('socket.socket.connect', side_effect=OSError('no network in the rehearsal')), mock.patch('time.sleep', lambda _s: None),
                        mock.patch.object(file_upgrade, 'problems', lambda *a, **k: [])):
            stack.enter_context(patched)
        w = base.World(folder, Shop())
        w.prepare()
        stack.enter_context(mock.patch.object(store_write, 'client_for', lambda db_path=None: w.shop))
        stack.enter_context(mock.patch.dict(os.environ, {'CHILLI_PRODUCTS_DIR': str(w.products)}))
        auto.put(file_upgrade.SWITCH, True, w.db)
        yield w, w.shop


def play(days=365, products=26, sales=0.0, grow=2, most=240, seed=5, profile=False, ask=False, views=1.0, log=lambda text: None):
    import cowork_channel
    import file_upgrade
    import gumroad_autolist as auto
    import gumroad_retitle
    import gumroad_sales
    import listing_repairs
    import message_diet
    import newyear_offer
    import notification_hours
    import notify
    import refund_choice
    import shop_pictures
    import store_write
    from marketing import pack_numbers
    luck, slow, crashes, phone, runs, sizes, now = random.Random(seed), collections.Counter(), collections.Counter(), [], [], [], [START]
    packs = {n: name_of(n) for n in range(1, products + 1)}
    parts = [m for m, _f in cowork_channel.PARTS]
    with tempfile.TemporaryDirectory(prefix='sell-year-') as folder, contextlib.ExitStack() as stack:
        for patched in (mock.patch.multiple(base, PACKS=packs, SAMPLE=100000, BUNDLES={}, START=START), mock.patch.dict(os.environ, {'TELEGRAM_CHAT_ID': CHAT}),
                        mock.patch('socket.socket.connect', side_effect=OSError('no network in the rehearsal')), mock.patch('time.sleep', lambda _s: None),
                        mock.patch.object(notify, '_telegram_configured', return_value=(True, 'fixture', CHAT)),
                        mock.patch.object(notify, '_post', side_effect=lambda _t, _c, text, *_a, **_k: phone.append((now[0], str(text))) or True),
                        mock.patch.object(file_upgrade, 'problems', lambda *a, **k: [])):
            stack.enter_context(patched)
        w = base.World(folder, Shop())
        shop = w.shop
        w.prepare()
        stack.enter_context(mock.patch.object(store_write, 'client_for', lambda db_path=None: shop))
        stack.enter_context(mock.patch.dict(os.environ, {'CHILLI_PRODUCTS_DIR': str(w.products)}))
        import money_watch
        import switch_board
        stack.enter_context(mock.patch.object(switch_board, 'measure', lambda *a, **k: 0))   # a program of its own too (tools/sell_doors.py)
        # the first-sale check starts a program of its own and is measured by tools/sell_first_sale.py
        stack.enter_context(mock.patch.object(money_watch, 'STEPS', tuple(x for x in money_watch.STEPS if 'first_sale' not in str(x))))
        auto.put(file_upgrade.SWITCH, True, w.db)
        refund_choice.choose('14', w.db, START)
        newyear_offer.say_yes(20, w.db, START)
        visits, made, told, changed, new_on = {}, 0, 0, collections.defaultdict(set), collections.Counter()
        send = lambda text: notify.send(text, w.db, now[0])
        watched = None
        if profile:
            import cProfile
            watched = cProfile.Profile()

        def step(name, call, *args):
            began, quiet = time.process_time(), io.StringIO()
            try:
                with contextlib.redirect_stdout(quiet):
                    return call(*args)
            except Exception as problem:
                crashes[f'{name}: {type(problem).__name__}: {str(problem)[:100]}'] += 1
            finally:
                slow[name] += time.process_time() - began
                for line in quiet.getvalue().splitlines():
                    if 'skipped' in line:
                        crashes[line.strip()[:110]] += 1
        for name in parts:                                              # every part is timed by its own name
            with contextlib.suppress(ImportError):
                module = __import__(name)
                call = dict(cowork_channel.PARTS)[name]
                old = getattr(module, call)

                def timed(*args, _old=old, _name=name, **more):
                    began = time.process_time()
                    try:
                        return _old(*args, **more)
                    finally:
                        slow['part ' + _name] += time.process_time() - began
                stack.enter_context(mock.patch.object(module, call, timed))
        for day in range(days):
            morning = START + dt.timedelta(days=day)
            date = auto.local_day(morning)
            # new products: two a day while the shelf still grows
            for _ in range(grow if len(shop.items) < most and day else 0):
                n = max(packs) + 1
                packs[n] = name_of(n)
                _add(w, n, packs[n], date)
                new_on[date] += 1
            live = [int(pid[1:]) for pid, item in shop.items.items() if item['published'] and pid[1:].isdigit() and int(pid[1:]) < 100000]
            # people
            season = SEASON[morning.month]
            looked = collections.Counter(luck.choices(live, k=int(len(live) * .15 * views * season * luck.uniform(.5, 1.5) + luck.random()))) if live else {}
            for aid, count in looked.items():
                visits[aid] = visits.get(aid, 0) + count
            many = int(sales * season * luck.uniform(.7, 1.3)) if sales else sum(luck.random() < .01 for _ in range(sum(looked.values())))
            for k in range(many):
                when = morning + dt.timedelta(minutes=luck.randrange(-600, 700))
                made += 1
                shop.sales.append(dict(id=f'o{made}', order_id=made, product_id=f'p{luck.choice(live)}', product_name='x', created_at=when.strftime('%Y-%m-%dT%H:%M:%SZ'), price=base.PRICE,
                                       currency='usd', referrer=luck.choice(('direct', 'https://t.me/x', 'https://www.pinterest.com', 'https://gumroad.com/discover')), email=f'b{made}@x.invalid', gumroad_fee=100))
            shop.sales.sort(key=lambda r: r['created_at'])
            if shop.sales and luck.random() < many / 30:
                luck.choice(shop.sales[-60:])['refunded'] = True
            shop.down = dt.date(2027, 5, 11) <= morning.date() <= dt.date(2027, 5, 13)
            with auto.connect(w.db) as conn:
                pack_numbers.schema(conn)
                conn.executemany('INSERT OR REPLACE INTO pack_numbers VALUES(?,?,?,0)', [(aid, date, count) for aid, count in visits.items()] if not shop.down else [])
            if watched and day == days - min(days, 6):
                watched.enable()
            for hour in (0, 10):                                         # a morning run and an evening run
                now[0] = shop.now = morning + dt.timedelta(hours=hour)
                began, before = time.process_time(), len(shop.writes)
                step('sales', gumroad_sales.watch, w.db, now[0], shop, send)
                step('files', file_upgrade.run, w.db, w.products, now[0], shop)
                step('names', gumroad_retitle.run, w.db, w.products, now[0], shop)
                step('page repairs', listing_repairs.run, w.db, w.products, now[0], shop)
                step('pictures', shop_pictures.run, w.db, w.products, now[0], shop)
                step('team parts', cowork_channel.robot_day, w.db, now[0])
                step('cards', message_diet.scheduled, send, w.db, now[0])
                runs.append(time.process_time() - began)
                for written, pid, _what in shop.writes[before:]:
                    changed[written].add(pid)
            sizes.append(os.path.getsize(w.db) // 1024)
            if day % 30 == 0 or day == days - 1:
                log(f"day {day + 1}: {len(shop.items)} products, {made} sales, run {sum(runs[-2:]) / 2:.1f} s, book {sizes[-1]} KB, messages {len(phone)}")
        if watched:
            watched.disable()
            import pstats
            text = io.StringIO()
            pstats.Stats(watched, stream=text).sort_stats('tottime').print_stats(28)
            pstats.Stats(watched, stream=text).sort_stats('cumulative').print_stats(60)
            pstats.Stats(watched, stream=text).sort_stats('ncalls').print_callers(r'guardrails.py.*\(connect\)|sqlite3.connect|autolist.py.*\((get|one|connect)\)')
            log(text.getvalue().replace(str(ROOT) + '/', ''))
        problems = [f'crash {count} times: {what}' for what, count in crashes.items()]
        problems += [f'{len(p)} products changed on {d}' for d, p in changed.items() if len(p) > 3]
        per_day = collections.Counter(notification_hours.local_now(m).date().isoformat() for m, _t in phone)
        double = [t for (_d, t), n in collections.Counter((m.date(), t) for m, t in phone).items() if n > 1]
        problems += [f'told twice on one day: {t[:70]!r}' for t in double]
        problems += [f'message in the quiet hours: {t[:70]!r}' for m, t in phone if notification_hours.quiet(m) and not t.startswith('Sale')]
        counted = sum(int(r['sales'] or 0) for r in gumroad_sales.counts(w.db))
        true = sum(not s.get('refunded') for s in shop.sales)
        if counted != true:
            problems.append(f'{counted} sales in the book, {true} in the shop')
        names = collections.Counter(i['name'] for i in shop.items.values())
        problems += [f'two products with one name: {n}' for n, c in names.items() if c > 1]
        import keep_or_stop
        steps = keep_or_stop.rows(w.db) if hasattr(keep_or_stop, 'rows') else None
        pages = _pages(w, now[0]) if ask else {}
        problems += [f'owner page {text}: {what}' for text, (size, lines, took, what) in pages.items() if what]
        with contextlib.closing(__import__('sqlite3').connect(w.db)) as conn:
            tables = sorted(((conn.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0], t) for (t,) in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")), reverse=True)[:8]
        return {'days': days, 'products': len(shop.items), 'sales': made, 'went back': made - true, 'seconds per run first': round(sum(runs[:6]) / 6, 2), 'seconds per run last': round(sum(runs[-6:]) / 6, 2),
                'slowest run': round(max(runs), 2), 'seconds by part': {k: round(v, 1) for k, v in slow.most_common(16)}, 'book KB': [sizes[0], sizes[-1]], 'biggest tables': tables,
                'messages': len(phone), 'most messages in a day': max(per_day.values(), default=0), 'longest message': max((len(t) for _m, t in phone), default=0),
                'most lines': max((t.count('\n') + 1 for _m, t in phone), default=0), 'asks': dict(shop.asks), 'most changed in a day': max(map(len, changed.values()), default=0),
                'weekly decisions': len(steps) if steps is not None else None, 'owner pages (letters, lines, seconds)': {k: v[:3] for k, v in pages.items()}, 'problems': problems, 'last messages': [t for _m, t in phone[-3:]]}


PAGES = ('/prices', '/shopday', '/keep', '/shelf', '/money', '/sales', '/golive', '/golive doors', '/receipt', '/refund', '/salesfile', '/second', '/growth', '/samples', '/bundles', '/selltest list',
         '/autolist status', '/fixes', '/orders', '/pics', '/extras', '/todo')


def _pages(w, now):
    """{page: (letters, lines, seconds, what is wrong)}. A Telegram message holds 4,096 letters; a picture at most 10,000 points wide plus high."""
    import importlib
    from PIL import Image
    found = {}
    modules = [importlib.import_module(p.stem) for p in sorted(ROOT.glob('tg_*.py'))]
    for text in PAGES:
        said, wrong, began = [], [], time.process_time()

        def photo(path, *_a, **_k):
            with Image.open(path) as image:
                if sum(image.size) > 10000 or max(image.size) > 20 * min(image.size):
                    wrong.append(f'picture {image.size[0]}x{image.size[1]} is too big for Telegram')
            return True
        ctx = dict(chat_id=CHAT, db_path=w.db, now=now, products_dir=str(w.products), send_text=lambda t, *a, **k: said.append(str(t)) or True, send_photo=photo,
                   send_document=lambda *a, **k: True)
        answer = None
        for module in modules:
            try:
                answer = module.handle(text, ctx) if hasattr(module, 'handle') else None
            except Exception as problem:
                wrong.append(f'{module.__name__}: {type(problem).__name__}: {str(problem)[:80]}')
            if answer:
                break
        if isinstance(answer, dict) and answer.get('text'):
            said.append(str(answer['text']))
        size, lines = max(map(len, said), default=0), max((t.count('\n') + 1 for t in said), default=0)
        if size > 4096:
            wrong.append(f'{size} letters')
        found[text] = (size, lines, round(time.process_time() - began, 1), '; '.join(wrong) or ('' if answer else 'no answer'))
    return found


def _add(w, aid, title, date):
    """One more product, with its small file, as the listing step leaves it."""
    import gumroad_autolist as auto
    import shutil
    import tg_listed
    source, target = w.products / 'upload' / '1-pack', w.products / 'upload' / f'{aid}-pack'
    shutil.copytree(source, target, ignore=shutil.ignore_patterns('premium'))
    with __import__('zipfile').ZipFile(target / 'product.zip', 'w') as z:
        z.writestr('workbook.xlsx', base.workbook(title.rsplit(' ', 1)[0]))
        z.writestr('README.md', f'# {title}\n\nOpen the workbook and type in it.\n')
    (target / 'listing.txt').write_text(f'TITLE: {title}\n\nDESCRIPTION:\n{title}\n')
    auto.put(f'upload_digest_{aid}', __import__('file_upgrade').digest(target / 'product.zip'), w.db)
    first = next(iter(w.shop.items.values()))
    url = f'https://shop.gumroad.com/l/pack-{aid}'
    w.shop.items[f'p{aid}'] = dict(copy.deepcopy(first), id=f'p{aid}', name=title, description=base.TEXT.format(title), short_url=url, custom_permalink=f'pack-{aid}', published=True,
                                   files=[dict(id='f', name='product.zip', size=(target / 'product.zip').stat().st_size, filetype='zip')])
    with auto.connect(w.db) as conn:
        conn.execute("INSERT INTO approvals(id,kind,title,payload,status) VALUES(?,'public_draft',?,'{}','approved')", (aid, title))
        conn.execute("INSERT INTO gumroad_attempts VALUES(?,1,?,'listed',?,?,'sheets',?)", (aid, date, f'p{aid}', url, title))
    assert tg_listed.set_listed(aid, url, w.db, w.shop.now)['ok']


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--days', type=int, default=365)
    parser.add_argument('--products', type=int, default=26)
    parser.add_argument('--most', type=int, default=240)
    parser.add_argument('--grow', type=int, default=2)
    parser.add_argument('--sales', type=float, default=0, help='sales a day (0 = as the visits give)')
    parser.add_argument('--views', type=float, default=1.0, help='0.5 = half as many people open the pages')
    parser.add_argument('--profile', action='store_true')
    parser.add_argument('--ask', action='store_true', help='at the end open every owner page of the money part once')
    args = parser.parse_args(argv)
    out = play(args.days, args.products, args.sales, args.grow, args.most, views=args.views, profile=args.profile, ask=args.ask, log=lambda text: print(text, flush=True))
    for name, value in out.items():
        print(f'{name}: {value}')
    return 1 if out['problems'] else 0


if __name__ == '__main__':
    raise SystemExit(main())
