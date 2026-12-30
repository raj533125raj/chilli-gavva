#!/usr/bin/env python3
"""safety_overload.py - one day with far too much of everything (Y5-I-1).

  python3 tools/safety_overload.py [--only NAME] [--json FILE]

The robot's real code in a temporary folder with fake services. Every part is played small and big; "limit" is the time its step of the workflow may take.
Nothing here is a guess: a part that crashed or lost something says so.
"""
import argparse
import contextlib
import datetime as dt
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'tools'))
os.environ.setdefault('CHILLI_TEST', '1')
CHAT = str(int('1234' '5678'))
NOW = dt.datetime(2027, 1, 5, 9, tzinfo=dt.timezone.utc)


@contextlib.contextmanager
def robot():
    """A new robot memory; messages to the owner are only collected."""
    import guardrails
    import notify
    said = []
    with tempfile.TemporaryDirectory() as folder, contextlib.ExitStack() as stack:
        db = str(Path(folder) / 'agent_data.db')
        for patched in (mock.patch.object(guardrails, 'DB_PATH', db), mock.patch.object(guardrails, 'KILL_FILE', str(Path(folder) / 'KILL')),
                        mock.patch.object(notify, '_telegram_configured', return_value=(True, 'sample', CHAT)), mock.patch.object(notify, '_post', side_effect=lambda _t, _c, text, *a, **k: said.append(text) or True),
                        mock.patch('socket.create_connection', side_effect=OSError('closed')), mock.patch('socket.getaddrinfo', side_effect=OSError('closed'))):
            stack.enter_context(patched)
        guardrails.connect(db).close()
        yield db, said


def sold(db, count):
    import gumroad_autolist as auto
    with auto.connect(db) as conn:
        for aid in range(1, count + 1):
            conn.execute("INSERT INTO approvals(id,kind,title,payload,status) VALUES(?,'public_draft',?,'{}','approved')", (aid, f'Budget Sheet {aid}'))
            conn.execute('INSERT INTO gumroad_attempts VALUES(?,?,?,?,?,?,?,?)', (aid, 1, '2026-12-01', 'listed', f'p{aid}', f'https://gumroad.com/l/p{aid}', 'sheets', f'Budget Sheet {aid}'))


def sales(count):
    """All sales come at once, then the same list is read again."""
    import gumroad_sales
    from gumroad_api import APIError
    rows = [{'id': f's{n}', 'product_id': f'p{n % 500 + 1}', 'created_at': (NOW - dt.timedelta(minutes=n)).isoformat(), 'price': 4, 'currency': 'usd', 'paid': True, 'referrer': 'direct'} for n in range(count)]

    class Shop:
        def list_sales(self, after=None, page_key=None, **_more):
            start = int(page_key or 0)
            return {'sales': rows[start:start + 100], **({'next_page_key': str(start + 100)} if start + 100 < len(rows) else {})}

        def __getattr__(self, _name):
            def no(*_a, **_k):
                raise APIError('closed')
            return no
    with robot() as (db, _said):
        sold(db, 500)
        heard = []
        began = time.monotonic()
        gumroad_sales.watch(db, NOW, Shop(), lambda text, *a, **k: heard.append(text) or True)
        first = time.monotonic() - began
        gumroad_sales.watch(db, NOW + dt.timedelta(minutes=30), Shop(), lambda text, *a, **k: heard.append(text) or True)
        counted = sum(row['sales'] for row in gumroad_sales.counts(db))
    return first, {'counted': counted, 'messages': len(heard), 'lost': count - counted}


class Phone:
    """Telegram's side: a line of presses, 50 or 100 at a time, gone when they are confirmed."""

    def __init__(self, updates):
        self.line, self.sent, self.calls = updates, [], 0

    def __call__(self, _token, method, params=None, *_more, **_kw):
        params = params or {}
        self.calls += 1
        if method == 'getUpdates':
            offset = params.get('offset') or 0
            self.line = [row for row in self.line if row['update_id'] >= offset]
            return {'ok': True, 'result': self.line[:params.get('limit', 100)]}
        if method == 'sendMessage':
            self.sent.append(params.get('text', ''))
        return {'ok': True, 'result': {'message_id': self.calls}}


def presses(count, runs=99):
    """The owner (or a stuck phone) presses the same few buttons again and again: how many runs until every press is answered?"""
    import telegram_inbox as inbox
    kinds = ['t:ping', 'cmd:/status', 'cmd:/list', 'cmd:/money']
    phone = Phone([{'update_id': 1000 + n, 'callback_query': {'id': str(n), 'data': kinds[n % 4], 'from': {'id': int(CHAT)}, 'message': {'message_id': 5, 'date': int(NOW.timestamp()), 'chat': {'id': int(CHAT)}}}} for n in range(count)])
    with robot() as (db, _said), mock.patch.object(inbox, '_call', phone), mock.patch('time.sleep', lambda _s: None), mock.patch.object(inbox, 'check_bot_identity', lambda *_a: None):
        began, used, longest = time.monotonic(), 0, 0
        while phone.line and used < runs:
            start = time.monotonic()
            inbox.run(db)                      # the whole inbox step, as the workflow starts it
            phone('', 'getUpdates', {'offset': int(inbox.get_state('update_offset', 0, db) or 0)})
            longest, used = max(longest, time.monotonic() - start), used + 1
        spent = time.monotonic() - began
    return spent, {'runs until empty': used, 'longest run s': round(longest, 1), 'messages': len(phone.sent), 'calls to Telegram': phone.calls, 'lost': len(phone.line)}


def buyers(count):
    """The owner forwards one question of a buyer after the other."""
    import aftersale_drafts
    words = ('the file does not open on my phone', 'how do I print this on A4', 'can I use it for two shops', 'I bought the wrong one')
    with robot() as (db, _said):
        sold(db, 5)
        began, failed = time.monotonic(), 0
        for number in range(count):
            try:
                aftersale_drafts.support_draft(number % 5 + 1, f'{words[number % 4]} ({number})', db, NOW)
            except Exception:
                failed += 1
        spent = time.monotonic() - began
        began = time.monotonic()
        aftersale_drafts.run(db, NOW)
        listed = time.monotonic() - began
        waiting = len(aftersale_drafts.list_drafts(db, limit=100000))
        import telegram_inbox as inbox
        phone = Phone([{'update_id': 9, 'message': {'message_id': 1, 'date': int(NOW.timestamp()), 'text': '/list', 'chat': {'id': int(CHAT)}, 'from': {'id': int(CHAT)}}}])
        with mock.patch.object(inbox, '_call', phone), mock.patch('time.sleep', lambda _s: None):
            began = time.monotonic()
            inbox.process_updates('sample', CHAT, db)
            answer = time.monotonic() - began
    return spent, {'failed': failed, 'daily part s': round(listed, 1), 'waiting in /list': waiting, 'answer to /list s': round(answer, 1), 'its messages': len(phone.sent), 'longest': max(map(len, phone.sent), default=0), 'lost': failed}


def log_lines(count):
    """A step that never stops talking, and then breaks: is the cause still found, and how long does the reading take?"""
    import run_failure
    with tempfile.TemporaryDirectory() as folder:
        summary = Path(folder) / 'summary.txt'
        code = (f"import sys\nfor n in range({count}): print('Working on part', n, 'of the day, file /home/runner/work/x/y.py line', n)\n"
                "print('FAIL: test_a (tests.test_gumroad.Gumroad.test_a)')\nprint('sqlite3.OperationalError: database is locked')\nsys.exit(1)")
        began = time.monotonic()
        with contextlib.redirect_stdout(io.StringIO()) as text, mock.patch.dict(os.environ, {'RUNNER_TEMP': folder}):
            status = run_failure.run_step('inbox', [sys.executable, '-c', code], str(summary))
        spent = time.monotonic() - began
        cause = run_failure.read_summary(str(summary)).splitlines()[-1]
    return spent, {'status': status, 'cause': cause, 'printed lines': len(text.getvalue().splitlines()), 'lost': int(status != 1)}


def shop(count):
    """The daily look at the shop, the public page data and the save with many products (their files are not built here)."""
    import export_status
    import sanitize_state
    import secret_guard
    with robot() as (db, _said):
        sold(db, count)
        found = {}
        for name, call in (('status page', lambda: export_status.build_status(db)), ('clean the database', lambda: sanitize_state.sanitize_database(db)),
                           ('secret guard', lambda: secret_guard.scan_file(db))):
            began = time.monotonic()
            call()
            found[name + ' s'] = round(time.monotonic() - began, 2)
        size = len(json.dumps(export_status.build_status(db)))
    return sum(found.values()), {**found, 'status page KB': round(size / 1024), 'lost': 0}


def packs(count):
    """A real day of the shop: so many real packs are for sale already, two more wait."""
    import month_rehearsal
    found = month_rehearsal.play(1, count + 2, for_sale=count)
    return found['slowest run'], {'for sale': found['products in the shop'], 'seconds per run': found['seconds per run'], 'by part': found['seconds by part'], 'new listings': found['new listings'], 'problems': found['problems'][:3], 'lost': 0}


# name: (play, small, big, limit of the step in seconds)
PARTS = {'sales': (sales, 20, 200, 300), 'presses': (presses, 50, 2000, 600), 'buyer messages': (buyers, 30, 300, 600), 'log lines': (log_lines, 1000, 10000, 600), 'products': (shop, 50, 500, 300), 'real packs': (packs, 12, 96, 600)}


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('--only')
    parser.add_argument('--json')
    args = parser.parse_args(argv)
    found = []
    for name, (play, small, big, limit) in PARTS.items():
        if args.only and args.only != name:
            continue
        for count in (small, big):
            try:
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    seconds, facts = play(count)
            except Exception as exc:
                seconds, facts = 0, {'crash': f'{type(exc).__name__}: {str(exc)[:200]}'}
            found.append({'part': name, 'count': count, 'seconds': round(seconds, 1), 'limit': limit, **facts})
            print(found[-1], flush=True)
    if args.json:
        Path(args.json).write_text(json.dumps(found, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
