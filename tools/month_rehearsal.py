#!/usr/bin/env python3
"""V6-G-1: thirty robot days with every part switched on and a fake outside world.

  python tools/month_rehearsal.py [--days 30] [--packs 12] [--plugs] [--json FILE]

Real: the robot's own daily code, real product packs, the real shop client, database, message budget and limits.
Fake: the shop's answers (tools/sell_rehearsal.OfflineAPI refuses every unknown call), Telegram, the clock. The
network is closed: every try to leave the machine is counted. Runs in a temporary folder; the repository, the real
database and the owner's accounts are never touched.
"""
import argparse
import collections
import contextlib
import datetime as dt
import io
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import time
import types
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
for folder in (ROOT, ROOT / 'tools'):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

START = dt.datetime(2027, 1, 4, tzinfo=dt.timezone.utc)
# Hours of the robot runs that are played, in UTC: 08:45, 11:30, 15:30, 19:45 and 23:30 in India.
HOURS = ((3, 15), (6, 0), (10, 0), (14, 15), (18, 0))
SWITCHES = ('receipts_on', 'sample_plan_on', 'autofiles', 'buyer_ready_on', 'social_week_on', 'site_look_on')
# The five files of the second round that other chats write. Their stand-ins do what the plug points ask for.
PLUGS = ('app_desk', 'second_shelves', 'india_desk', 'today_card')
CHAT = '12345'


class World:
    """The fake shop with the calls the newer parts make as well; everything that changes the shop is written down."""

    def __init__(self):
        from sell_rehearsal import OfflineAPI
        self.api, self.changes, self.now, self.refund, self.codes = OfflineAPI(), [], START, 'none', []

    def open(self, request, timeout=30):
        from urllib.parse import urlsplit
        url, method = urlsplit(request.full_url), request.get_method()
        path, payload = url.path, {}
        if url.hostname == 'api.gumroad.com' and request.data:
            payload = json.loads(request.data)
        if url.hostname == 'api.gumroad.com' and method != 'GET' and path.startswith('/v2/products'):
            parts = path.split('/')
            self.changes.append((self.now, method, parts[3] if len(parts) > 3 else 'new', '/'.join(parts[4:]), tuple(sorted(payload))))
        answer = None
        if path == '/v2/refund_policy':
            self.refund = payload.get('refund_period', self.refund)
            answer = {'refund_policy': {'in_effect': True, 'refund_period': self.refund}}
        elif path.endswith('/offer_codes') and method == 'GET':
            answer = {'offer_codes': self.codes}
        elif path.endswith('/offer_codes') and method == 'POST':
            self.codes.append(dict(payload, id=f'code-{len(self.codes)}', percent_off=payload.get('amount_off')))
            answer = {'offer_code': self.codes[-1]}
        if answer is None:
            return self.api.open(request, timeout)
        response = io.BytesIO(json.dumps(dict(answer, success=True)).encode())
        response.headers = {}
        return response


def stand_in(name, log):
    """A plug-in as the plug points describe it: run once per robot run, one short evening line, told once."""
    module, seen = types.ModuleType(name), {'days': set(), 'line': ''}

    def run(db_path=None, now=None):
        day = now.date().isoformat()
        log[name] += 1
        if day not in seen['days']:
            seen['days'].add(day)
            seen['line'] = f'{name.split("_")[0]}: kotha page ready {len(seen["days"])}'
    module.run = run
    module.evening_line = lambda db_path=None, now=None: seen['line']
    module.mark_reported = lambda db_path=None: seen.update(line='')
    return module


def add_packs(db, products, count):
    """Real, checked packs that wait to be listed: every kind once, then again under another number."""
    import guardrails
    import listing_builder
    import product_builder as builder
    import sell_proof
    try:
        import test_cache
        build = test_cache.build_product if os.environ.get('CHILLI_TEST') == '1' else builder.build_product
    except ImportError:
        build = builder.build_product
    made = []
    for index in range(count):
        kind, aid = sell_proof.FORMAT_ORDER[index % len(sell_proof.FORMAT_ORDER)], 201 + index
        spec = sell_proof.spec_for(kind)
        with guardrails.connect(db) as conn:
            conn.execute("INSERT INTO approvals(id,ts,kind,title,payload,status) VALUES(?,?,'public_draft',?,?,'approved')",
                         (aid, START.isoformat(), spec.get('name', kind), json.dumps(spec)))
        folder = build(spec, aid, out_dir=str(products))
        builder._record(db, aid, 'built', folder)
        if builder.truth_check_folder(aid, folder, db_path=db, out_dir=str(products), notify_fn=lambda text: True)['verdict'] == 'ready':
            (products / 'upload' / folder / listing_builder.PROFILE).write_text(json.dumps({'price_cents': 200, 'currency': 'usd'}))
            made.append(aid)
    return made


def put_on_sale(world, db, products, ready):
    """A shop that sells these packs since weeks, two new ones a day, as the robot itself would have written it down."""
    import gumroad_autolist as auto
    import listing_builder
    import tg_listed
    folders = {int(path.name.split('-')[0]): path for path in (products / 'upload').iterdir()}
    for index, aid in enumerate(ready):
        when = START - dt.timedelta(days=20 + (len(ready) - index) // 2)
        try:
            pack = listing_builder.build(folders[aid], db, products)
        except ValueError:      # the robot holds this pack back, so it is not for sale
            continue
        pid, url = f'product-old-{aid}', f'https://gumroad.com/l/pack-{aid}'
        fields = {key: value for key, value in pack.create_args('https://files.example.com/zip').items() if value is not None}
        world.api.products[pid] = dict(fields, id=pid, published=True, url=url, short_url=url)
        tg_listed.set_listed(aid, url, db, when)
        with auto.connect(db) as conn:
            conn.execute("INSERT OR REPLACE INTO gumroad_attempts VALUES(?,1,?,'listed',?,?,?,?)", (aid, auto.local_day(when), pid, url, pack.kind, pack.name))
            conn.execute('INSERT OR IGNORE INTO gumroad_success VALUES(?,?)', (auto.local_day(when), aid))


def play(days=30, packs=12, plugs=False, log=lambda text: None, for_sale=0):
    """The month. Returns the measured numbers and 'problems' (empty = good). for_sale: so many packs are sold already."""
    import cowork_channel
    import guardrails
    import gumroad_api
    import gumroad_autolist as auto
    import gumroad_sales
    import message_diet
    import notify
    import product_builder as builder
    world, phone, out, calls = World(), [], [], collections.Counter()
    slow, crashes, runs, plugged = collections.Counter(), collections.Counter(), [], collections.Counter()
    now = [START]

    def shut(*_args, **_kwargs):
        frame = sys._getframe(1)
        while frame and not str(Path(frame.f_code.co_filename).parent) == str(ROOT):
            frame = frame.f_back
        calls[Path(frame.f_code.co_filename).stem if frame else '?'] += 1
        raise OSError('the rehearsal has no network')

    def post(_token, chat, text, *_rest, **_more):
        phone.append((now[0], str(text)))
        return True

    def timed(name, call, *args):
        began, buffer = time.process_time(), io.StringIO()
        try:
            with contextlib.redirect_stdout(buffer):
                return call(*args)
        except Exception as problem:   # the rehearsal reports a crash; the month goes on like the robot does
            crashes[f'{name}: {type(problem).__name__}: {str(problem)[:120]}'] += 1
        finally:
            slow[name] += time.process_time() - began
            for line in buffer.getvalue().splitlines():
                if 'skipped' in line or 'Error' in line:
                    out.append(line.strip()[:160])

    with tempfile.TemporaryDirectory(prefix='month_') as tmp, contextlib.ExitStack() as stack:
        root = Path(tmp)
        db, products = str(root / 'agent_data.db'), root / 'products'
        products.mkdir()
        env = {'GUMROAD_ACCESS_TOKEN': 'fixture-gumroad', 'TELEGRAM_CHAT_ID': CHAT, 'CHILLI_PRODUCTS_DIR': str(products),
               'CHILLI_MARKETING_DIR': str(products / 'marketing')}
        for patched in (patch.dict(os.environ, env), patch.object(builder, 'PRODUCTS_DIR', str(products)),
                        patch.object(guardrails, 'DB_PATH', db), patch.object(guardrails, 'KILL_FILE', str(root / 'KILL_SWITCH')),
                        patch.object(notify, '_telegram_configured', return_value=(True, 'fixture', CHAT)),
                        patch.object(notify, '_post', side_effect=post),
                        patch('socket.socket.connect', side_effect=shut), patch('socket.create_connection', side_effect=shut),
                        patch('socket.getaddrinfo', side_effect=shut), patch('time.sleep', lambda _seconds: None)):
            stack.enter_context(patched)
        real_client = gumroad_api.Client
        stack.enter_context(patch.object(gumroad_api, 'Client', side_effect=lambda token, **kw: real_client('fixture-gumroad', opener=world.open)))
        stack.enter_context(patch.object(auto, 'Client', side_effect=lambda token, **kw: real_client('fixture-gumroad', opener=world.open)))
        if plugs:
            stack.enter_context(patch.dict(sys.modules, {name: stand_in(name, plugged) for name in PLUGS}))
            found = __import__('importlib.util').util.find_spec
            stack.enter_context(patch('importlib.util.find_spec', side_effect=lambda name, *a: object() if name in PLUGS else found(name, *a)))
        send = lambda text: notify.send(text, db, now[0])
        ready = add_packs(db, products, packs)
        log(f'{len(ready)} of {packs} packs are ready for the shop')
        client = real_client('fixture-gumroad', opener=world.open)
        put_on_sale(world, db, products, ready[:for_sale])
        log(f'{len(world.api.products)} packs are for sale already')
        started = auto.maybe_start(db, products, START, client, send)
        for switch in SWITCHES:
            auto.put(switch, True, db)
        import newyear_offer
        import refund_choice
        refund_choice.choose(refund_choice.CHOICES[0] if not isinstance(refund_choice.CHOICES, dict) else next(iter(refund_choice.CHOICES)), db, START)
        world.changes.clear()
        phone.clear()
        sizes = []
        for day in range(days):
            for hour, minute in HOURS:
                now[0] = world.now = START + dt.timedelta(days=day, hours=hour, minutes=minute)
                began = time.process_time()
                if day in (9, 17) and (hour, minute) == HOURS[1] and world.api.products:
                    pid = sorted(world.api.products)[0]
                    world.api.sales.insert(0, {'id': f'sale-{day}', 'product_id': pid, 'created_at': now[0].isoformat(), 'price': 200, 'currency': 'usd', 'paid': True})
                timed('sales', gumroad_sales.watch, db, now[0], client, send)
                timed('shop', auto.run, db, products, now[0], client, send)
                timed('team parts', cowork_channel.queue, db, now[0])
                timed('cards', message_diet.scheduled, send, db, now[0])
                runs.append(time.process_time() - began)
            files = [path for path in root.rglob('*') if path.is_file()]
            sizes.append((os.path.getsize(db), sum(path.stat().st_size for path in files), len(files)))
        with sqlite3.connect(db) as conn:
            tables = sorted(((conn.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0], name)
                             for (name,) in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")), reverse=True)[:6]
        result = report(world, phone, runs, slow, crashes, out, calls, plugged, sizes, tables, ready, started, days, plugs)
        result['never for sale'] = never(db, ready)
        return result


def never(db, ready):
    """{pack number: the robot's own reason} for ready packs that no day of the month brought into the shop."""
    import gumroad_autolist as auto
    sold = {aid for aid, row in auto.records(db).items() if row['state'] == 'listed'}
    blocks = (auto.get('autolist_run', {}, db) or {}).get('blocks') or {}
    held = lambda aid: '; '.join((auto.get(f'truth_hold_{aid}', {}, db) or {}).get('reasons', []))
    return {str(aid): held(aid) or str(blocks.get(str(aid), 'not said')) for aid in ready if aid not in sold}


def report(world, phone, runs, slow, crashes, out, calls, plugged, sizes, tables, ready, started, days, plugs):
    import notification_hours
    problems = [f'crash ({count}x): {text}' for text, count in crashes.items()]
    local = lambda moment: notification_hours.local_now(moment).date().isoformat()
    per_day, new, touched = collections.Counter(local(m) for m, _t in phone), collections.Counter(), collections.defaultdict(set)
    double = [text for (key, text), count in collections.Counter((local(m), t) for m, t in phone).items() if count > 1]
    for moment, method, pid, rest, _fields in world.changes:
        if pid == 'new':
            new[local(moment)] += 1
    made_on = {}
    for moment, method, pid, rest, fields in world.changes:
        if rest == 'enable':
            made_on.setdefault(pid, local(moment))
    for moment, method, pid, rest, fields in world.changes:
        if pid != 'new' and made_on.get(pid) != local(moment):
            touched[local(moment)].add(pid)
    if not started:
        problems.append('the listing robot did not start')
    problems += [f'{count} new listings on {day}' for day, count in new.items() if count > 2]
    problems += [f'{len(pids)} products changed on {day}' for day, pids in touched.items() if len(pids) > 3]
    problems += [f'told twice on one day: {text[:80]!r}' for text in double]
    problems += [f'message in the quiet hours: {text[:80]!r}' for moment, text in phone if notification_hours.quiet(moment) and not text.startswith('Sale')]
    names = collections.Counter(p.get('name') for p in world.api.products.values())
    problems += [f'two listings with one name: {name}' for name, count in names.items() if count > 1]
    if plugs:
        problems += [f'{name} ran {plugged[name]} times, not {days * len(HOURS)}' for name in PLUGS if plugged[name] != days * len(HOURS)]
    if sizes[-1][0] > 3 * sizes[min(9, len(sizes) - 1)][0] + 1_000_000:
        problems.append('the database grows without end')
    return {'days': days, 'runs': len(runs), 'packs': len(ready), 'products in the shop': len(world.api.products), 'new listings': sum(new.values()),
            'most new listings in a day': max(new.values(), default=0), 'most products changed in a day': max(map(len, touched.values()), default=0),
            'messages': len(phone), 'most messages in a day': max(per_day.values(), default=0), 'longest message': max((len(t) for _m, t in phone), default=0),
            'seconds per run': round(sum(runs) / max(len(runs), 1), 2), 'slowest run': round(max(runs, default=0), 2),
            'seconds by part': {name: round(value, 1) for name, value in slow.most_common()},
            'database KB': [round(sizes[0][0] / 1024), round(sizes[-1][0] / 1024)], 'files MB': [round(sizes[0][1] / 1e6, 1), round(sizes[-1][1] / 1e6, 1)],
            'files': [sizes[0][2], sizes[-1][2]], 'biggest tables': tables, 'tries to leave the machine': dict(calls),
            'skipped lines': dict(collections.Counter(out).most_common(12)), 'problems': problems,
            'last messages': [text for _m, text in phone[-2:]]}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--days', type=int, default=30)
    parser.add_argument('--packs', type=int, default=12)
    parser.add_argument('--plugs', action='store_true', help='with stand-ins for the files of the other chats')
    parser.add_argument('--json')
    args = parser.parse_args(argv)
    os.environ.setdefault('CHILLI_TEST', '1')
    result = play(args.days, args.packs, args.plugs, lambda text: print(text, flush=True))
    if args.json:
        Path(args.json).write_text(json.dumps(result, indent=1, ensure_ascii=False))
    for name, value in result.items():
        print(f'{name}: {value}')
    return 1 if result['problems'] else 0


if __name__ == '__main__':
    raise SystemExit(main())
