#!/usr/bin/env python3
"""safety_shape_trial.py - what does the robot do when a service answers in another form? (Y5-G-1)

  python3 tools/safety_shape_trial.py [--json FILE]

The real code of the robot runs, only the answer of the service is changed. Good = the result is still right, or nothing wrong was written,
somebody is told, and with the old form everything is right again. Bad = a wrong or missing fact that nobody hears about.
"""
import argparse
import contextlib
import copy
import datetime as dt
import io
import json
from pathlib import Path
import sys
import tempfile
from unittest import mock
import urllib.error
import urllib.parse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import guardrails
import gumroad_api
import gumroad_autolist as auto
import gumroad_sales
import pinterest_api

DAY = dt.datetime(2026, 11, 26, 12, tzinfo=dt.timezone.utc)


class Reply(io.BytesIO):
    headers = {}
    status = 200


def opener(answer):
    """answer(method, path, query, body) -> (status, data)"""
    def open_(request, timeout=0):
        url = urllib.parse.urlsplit(request.full_url)
        status, data = answer(request.get_method(), url.path, dict(urllib.parse.parse_qsl(url.query)), json.loads(request.data or b'null'))
        if status >= 400:
            raise urllib.error.HTTPError(request.full_url, status, 'x', {}, io.BytesIO(b'{}'))
        return Reply(json.dumps(data).encode())
    return open_


@contextlib.contextmanager
def memory():
    with tempfile.TemporaryDirectory() as folder:
        db = str(Path(folder) / 'robot.db')
        with mock.patch.object(guardrails, 'DB_PATH', db):
            guardrails.connect(db).close()
            yield db


# ---- changes ----------------------------------------------------------------------------------------------------------------
def each(field, value=None):
    """Every row: the field gone (value None) or changed by value(old)."""
    def change(answer, place):
        for row in answer.get(place, []) if place else [answer]:
            if field in row:
                old = row.pop(field)
                if value:
                    row[field] = value(old)
    return change


def top(old, new=None):
    def change(answer, _place):
        if old in answer:
            value = answer.pop(old)
            if new:
                answer[new] = value
    return change


def wrap(name):
    def change(answer, place):
        answer[place] = [{name: row} for row in answer.get(place, [])]
    return change


def group(answer, place):
    if place in answer:
        answer[place] = {str(number): row for number, row in enumerate(answer[place])}


def extra(answer, place):
    for row in answer.get(place, []):
        row['brand_new'] = {'a': [1]}


def several(*changes):
    def change(answer, place):
        for one in changes:
            one(answer, place)
    return change


def pages(rows, query, size, key='page_key', name='next_page_key'):
    start = int(query.get(key, '0') or 0)
    found = {name: str(start + size)} if start + size < len(rows) else {}
    return rows[start:start + size], found


# ---- the parts --------------------------------------------------------------------------------------------------------------
def sales(change, size=2):
    """Two known sales, then the changed answer brings a refund and a third sale; then the old form is back."""
    def sale(number, refunded=False):
        return {'id': f'sale-{number}', 'product_id': 'p', 'created_at': f'2026-11-2{number}T09:00:00Z', 'price': int('4' + '00'), 'currency': 'usd', 'refunded': refunded,
                'chargedback': False, 'disputed': False, 'dispute_won': False, 'paid': True, 'purchase_email': 'name@example.com'}
    world, said = {'rows': [sale(5), sale(4)], 'change': None}, []

    def answer(_method, _path, query, _body):
        rows, found = pages(copy.deepcopy(world['rows']), query, size)
        data = {'success': True, 'sales': rows, **found}
        if world['change']:
            world['change'](data, 'sales')
        return 200, data

    def state(db):
        with auto.connect(db) as conn:
            return conn.execute('SELECT g.sale_id,g.active,s.count,s.amount,s.currency FROM gumroad_sales g JOIN sales s ON s.id=g.ledger_id ORDER BY g.sale_id').fetchall()

    with memory() as db:
        with auto.connect(db) as conn:
            conn.execute("INSERT INTO gumroad_attempts VALUES(1,1,'2026-11-20','disabled','p','https://gumroad.com/l/p','sheets','Families Budget Spreadsheet Records')")

        def run(day):
            client = gumroad_api.Client('sample', opener=opener(answer), sleep=lambda _s: None)
            gumroad_sales.watch(db, now=DAY + dt.timedelta(days=day), client=client, send=lambda text, *a, **k: said.append(text) or True)
        for day in range(3):
            with mock.patch('safety_shapes._utc', lambda now=None, day=day: now or DAY + dt.timedelta(days=day)):
                run(day)
        before = state(db)
        world.update(rows=[sale(6), sale(5, True), sale(4)], change=change)
        said.clear()
        with mock.patch('safety_shapes._utc', lambda now=None: now or DAY + dt.timedelta(days=3)):
            run(3)
        after, told = state(db), any('Sale vachindi' not in text for text in said)
        world['change'] = None
        with mock.patch('safety_shapes._utc', lambda now=None: now or DAY + dt.timedelta(days=4)):
            run(4)
        right = state(db)
    truth = [('sale-4', 1, 1, 4.0, 'USD'), ('sale-5', 0, 0, None, 'USD'), ('sale-6', 1, 1, 4.0, 'USD')]
    if after == truth:
        return True, 'right all the same'
    if right != truth:
        return False, 'still wrong when the old form is back'
    return (True, 'waited, told, right again later') if after == before and told else (False, 'wrong or missing sale, ' + ('told' if told else 'nobody told'))


def products(change, size=5):
    """The draft of Pack 1 is there already, on the last page. Does the robot see it, or does it make a second one?"""
    world = {'change': None}
    everything = [{'id': f'p{n}', 'name': f'Pack {n}', 'custom_permalink': f'pack-{n}', 'short_url': f'https://x.gumroad.com/l/pack-{n}', 'published': False, 'price': 4, 'deleted': False} for n in range(12, 0, -1)]

    def answer(_method, _path, query, _body):
        rows, found = pages(copy.deepcopy(everything), query, size)
        data = {'success': True, 'products': rows, **found}
        if world['change']:
            world['change'](data, 'products')
        return 200, data
    with memory():
        client = gumroad_api.Client('sample', opener=opener(answer), sleep=lambda _s: None)
        for day in range(3):
            with mock.patch('safety_shapes._utc', lambda now=None, day=day: now or DAY + dt.timedelta(days=day)):
                client.list_products()
        world['change'] = change
        with mock.patch('safety_shapes._utc', lambda now=None: now or DAY + dt.timedelta(days=3)):
            made = client._made('pack-1', 'Pack 1')
        world['change'] = None
        again = client._made('pack-1', 'Pack 1')
    if made == {}:
        return False, 'would make the product a second time'
    if not again:
        return False, 'does not go on when the old form is back'
    return (True, 'right all the same') if made else (True, 'waited, right again later')


def create(kind):
    """A new product is made; the answer to that is new."""
    made, tries = [], []

    def answer(method, _path, _query, body):
        if method == 'GET':
            return 200, {'success': True, 'products': copy.deepcopy(made)}
        tries.append(body)
        if kind == 'must':
            return 400, {}
        made.append({'id': 'new', 'name': body['name'], 'custom_permalink': body['custom_permalink'], 'short_url': 'https://x.gumroad.com/l/pack-9', 'published': False, 'price': 4})
        product = dict(made[-1])
        if kind == 'id':
            product.pop('id')
        return 200, {'success': True, **({'item': product} if kind == 'product' else {'product': [product]} if kind == 'list' else {'product': product})}
    with memory():
        client = gumroad_api.Client('sample', opener=opener(answer), sleep=lambda _s: None)
        try:
            client.create_product(name='Pack 9', description='x', price=4, file_url='https://x.example/a.zip', permalink='pack-9')
        except gumroad_api.APIError:
            return (len(tries) == 1 and len(made) <= 1), 'asked once, said no, nothing twice'
    return False, 'took a wrong answer for a good one'


def boards(change, size=2, kind=''):
    everything, made = [{'id': f'b{n}', 'name': name} for n, name in enumerate(('A', 'B', 'C', 'Chilli Gavva - Sheets'))], []
    world = {'change': None}
    if kind:
        everything.pop()

    def answer(method, _path, query, body):
        if method == 'POST':
            made.append(body)
            return (400, {}) if kind == 'must' else (201, {'board_id': 'new'})
        rows, found = pages(copy.deepcopy(everything), query, size, 'bookmark', 'bookmark')
        data = {'items': rows, **found}
        if world['change']:
            world['change'](data, 'items')
        return 200, data
    with memory() as db:
        client = pinterest_api.Client('sample', '', opener=opener(answer))
        world['change'] = change
        try:
            board = client.ensure_board('sheets', db)
        except pinterest_api.APIError:
            if not kind:
                world['change'] = None
                return (not made and client.ensure_board('sheets', db) == 'b3'), 'waited, right again later'
            with contextlib.suppress(pinterest_api.APIError):
                client.ensure_board('sheets', db)          # the next run
            return len(made) <= (2 if kind == 'must' else 1), 'said no, no second board'
    return (True, 'right all the same') if board == 'b3' and not made else (False, 'made a second board')


def repairs(change):
    """An open pull request in a new form: is it merged by mistake, does the run stop?"""
    import autofix
    pull = {'number': 7, 'title': 'fix: a small thing', 'state': 'open', 'draft': False, 'user': {'login': 'github-actions[bot]'}, 'base': {'ref': 'main'}, 'mergeable_state': 'clean',
            'head': {'ref': 'opencode/x', 'sha': 'a' * 40, 'repo': {'full_name': 'owner/robot'}}, 'body': 'Robot auto-fix run: 12'}
    calls = []

    class Api:
        repository = 'owner/robot'

        def items(self, path, key=None):
            data = {'pulls': [copy.deepcopy(pull)]}
            change(data, 'pulls')
            if not isinstance(data.get('pulls'), list):
                raise autofix.ApiError('x')
            return data['pulls'] if path.startswith('/pulls?') else []

        def call(self, method, path, data=None):
            calls.append(method)
            found = {'pulls': [copy.deepcopy(pull)]}
            change(found, 'pulls')
            return found['pulls'][0] if isinstance(found.get('pulls'), list) else {}
    with memory(), contextlib.redirect_stdout(io.StringIO()):
        autofix.poll(lambda *_a: None, lambda *_a: None, lambda *_a: True, None, {}, Api())
    return set(calls) <= {'GET'}, 'nothing merged, the run goes on'


def clock(change):
    import deploy_worker
    sent = []

    class Client(deploy_worker.Cloudflare):
        def __init__(self):
            pass

        def request(self, method, suffix='', body=None, content_type=None):
            sent.append(method)
            data = {'success': True, 'result': {'bindings': [{'type': 'kv_namespace', 'name': 'STATE', 'namespace_id': 'n'}], 'main_module': 'w.js'}}
            change(data, '')
            return json.dumps(data).encode(), 'application/json'
    env = {'CF_API_TOKEN': 'x', 'CF_ACCOUNT_ID': 'y', 'ALWAYS_ON_URL': 'https://clock.example'}
    with memory() as db:
        try:
            result = deploy_worker.deploy(db, env=env, client=Client(), send=lambda *_a: True)
        except Exception as exc:
            return False, 'the step broke: ' + type(exc).__name__
    return 'PUT' not in sent, 'alarm clock left alone (' + str(result) + ')'


def words(answer, parse):
    """An AI answer in a new form counts as "no answer": the router asks the next AI."""
    import llm_router
    try:
        text = getattr(llm_router, parse)(answer)
        good = text == 'yes' or not text or not isinstance(text, str)
        if good and text and not isinstance(text, str):
            text.strip()
    except Exception:
        return True, 'no answer, the next AI is asked'       # caught one level higher, like a failed call
    return good, 'no answer, the next AI is asked' if text != 'yes' else 'right all the same'


CASES = [
    *[('Gumroad sales', name, sales, args) for name, args in (
        ('list renamed', (top('sales', 'items'),)), ('id gone', (each('id'),)), ('product gone', (each('product_id'),)), ('time gone', (each('created_at'),)), ('price gone', (each('price'),)),
        ('currency gone', (each('currency'),)), ('refund mark gone', (each('refunded'),)), ('id is a number', (each('id', lambda v: int(v[-1])),)),
        ('time without zone', (each('created_at', lambda v: v[:-1]),)), ('time is a number', (each('created_at', lambda v: 1795770000),)), ('price is text', (each('price', lambda v: '4.00'),)),
        ('price with decimals', (each('price', lambda v: v / 100 + .5),)), ('refund mark is text', (each('refunded', lambda v: str(v).lower()),)), ('list is a group', (group,)),
        ('row inside a row', (wrap('sale'),)), ('page key renamed', (top('next_page_key', 'next_cursor'),)), ('pages of one', (lambda *_a: None, 1)), ('new field', (extra,)))],
    *[('Gumroad products', name, products, args) for name, args in (
        ('list renamed', (top('products', 'items'),)), ('id gone', (each('id'),)), ('name gone', (each('name'),)), ('address gone', (several(each('short_url'), each('custom_permalink')),)),
        ('address renamed', (several(each('short_url', lambda v: {'href': v}), each('custom_permalink')),)), ('published gone', (each('published'),)), ('published is text', (each('published', str),)),
        ('id is a number', (each('id', lambda v: int(v[1:])),)), ('page key gone', (top('next_page_key'),)), ('page key renamed', (top('next_page_key', 'cursor'),)),
        ('row inside a row', (wrap('product'),)), ('pages of two', (lambda *_a: None, 2)), ('new field', (extra,)))],
    *[('Gumroad new product', name, create, (kind,)) for name, kind in (('new must-field', 'must'), ('answer without id', 'id'), ('answer renamed', 'product'), ('answer is a list', 'list'))],
    *[('Pinterest', name, boards, args) for name, args in (
        ('list renamed', (top('items', 'boards'),)), ('name gone', (each('name'),)), ('name is a group', (each('name', lambda v: {'text': v}),)), ('bookmark renamed', (top('bookmark', 'next_cursor'),)),
        ('pages of one', (lambda *_a: None, 1)), ('new must-field', (None, 2, 'must')), ('new board without id', (None, 2, 'id')))],
    *[('GitHub repairs', name, repairs, (change,)) for name, change in (
        ('maker gone', each('user')), ('head gone', each('head')), ('title is a number', each('title', lambda v: 5)), ('state gone', each('state')), ('list is a group', group))],
    *[('Alarm clock', name, clock, (change,)) for name, change in (
        ('bindings gone', each('result', lambda v: {})), ('bindings are a group', each('result', lambda v: {'bindings': {'STATE': {}}})), ('answer is a list', each('result', lambda v: [v])))],
    *[('AI', name, words, args) for name, args in (
        ('answer list renamed', ({'outputs': [{'message': {'content': 'yes'}}]}, '_chat_parse')), ('text in parts', ({'choices': [{'message': {'content': [{'text': 'yes'}]}}]}, '_chat_parse')),
        ('text empty', ({'choices': [{'message': {'content': None}}]}, '_chat_parse')), ('candidates renamed', ({'answers': []}, '_native_parse')),
        ('part renamed', ({'candidates': [{'content': {'parts': [{'value': 'yes'}]}}]}, '_native_parse')))],
]


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('--json')
    args = parser.parse_args(argv)
    found = []
    for part, name, play, values in CASES:
        with contextlib.redirect_stdout(io.StringIO()):
            try:
                good, words_ = play(*values)
            except Exception as exc:
                good, words_ = False, f'crash {type(exc).__name__}: {str(exc)[:80]}'
        found.append({'part': part, 'change': name, 'good': bool(good), 'what': words_ if good or words_.startswith(('wrong', 'would', 'made', 'still', 'does', 'took', 'the step', 'crash')) else 'BAD ' + words_})
        print(('ok   ' if good else 'BAD  ') + f"{part}: {name} - {found[-1]['what']}")
    print(f"{len(found)} changes, {sum(row['good'] for row in found)} good")
    if args.json:
        Path(args.json).write_text(json.dumps(found, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
