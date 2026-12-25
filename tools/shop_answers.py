#!/usr/bin/env python3
"""Random shop answers: does every shop call stop cleanly?

  python tools/shop_answers.py [--count 100] [--seed 6] [--table docs/V6-SHOP-ANSWERS.md]

A stand-in for the shop answers every kind of call with `count` random replies: right ones, wrong fields, broken text, cut
off in the middle, errors, a lost line. Good means: the call gives a value back or raises the robot's own APIError; the key
and the text of the answer never stand in the error; and a call that makes something new is never sent twice after an answer
that does not say "no" (the first one may have worked). Nothing leaves this computer.
"""
import argparse
from collections import Counter, defaultdict
import http.client
import io
import json
from pathlib import Path
import random
import sys
import tempfile
from urllib import error

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import gumroad_api  # noqa: E402

HIDDEN = 'fixture-that-must-stay-hidden'
MARK = 'words-of-the-answer'
ODD = [None, '', 0, 7, -1, True, [], {}, [None], [[]], [{}], {'id': None}, 'text', 'http://no.example.com/x', 'https://files.example.com/x', {'url': None}, MARK]
FIELDS = ('user', 'upload_id', 'key', 'parts', 'file_url', 'product', 'signed_id', 'direct_upload', 'offer_codes', 'offer_code', 'categories',
          'products', 'next_page_key', 'sales')
RIGHT = {'success': True, 'user': {'id': 'u'}, 'upload_id': 'up', 'key': 'k', 'parts': [{'part_number': 1, 'presigned_url': 'https://storage.example.com/zip'}],
         'file_url': 'https://files.example.com/zip', 'product': {'id': 'p1', 'files': [{'name': 'product.zip', 'size': 4}]}, 'signed_id': 's',
         'direct_upload': {'url': 'https://storage.example.com/image', 'headers': {'Content-Type': 'image/png'}}, 'offer_codes': [], 'offer_code': {'id': 'o'},
         'categories': [], 'products': [{'id': 'p1'}], 'next_page_key': None, 'sales': []}
MAKES_NEW = ('/products', '/covers', '/offer_codes')      # a second POST here can make a second thing


class Reply(io.BytesIO):
    def __init__(self, data, headers=None, cut=False):
        super().__init__(data)
        self.headers, self.cut = headers or {}, cut

    def read(self, *size):
        if self.cut:
            raise http.client.IncompleteRead(self.getvalue()[:5], 100)
        return super().read(*size)


def reply(rng):
    """(name of the kind, function that answers)"""
    kind = rng.choice(['right', 'field', 'field', 'field', 'two fields', 'no field', 'not json', 'cut off', 'success missing', 'refused', 'http', 'http', 'http', 'lost', 'bad line', 'list', 'deep'])
    body = dict(RIGHT)
    if kind in ('field', 'two fields'):
        for name in rng.sample(FIELDS, 2 if kind == 'two fields' else 1):
            body[name] = rng.choice(ODD)
    elif kind == 'no field':
        body.pop(rng.choice(FIELDS))
    elif kind == 'success missing':
        body.pop('success')
    elif kind == 'refused':
        body = {'success': False, 'message': MARK}
    code = rng.choice([301, 400, 401, 402, 403, 404, 409, 422, 429, 500, 502, 503, 504])
    deep = b'[' * 200000

    def answer(request):
        if kind == 'http':
            raise error.HTTPError(request.full_url, code, MARK, {}, io.BytesIO(MARK.encode()))
        if kind == 'lost':
            raise TimeoutError(MARK)
        if kind == 'bad line':
            raise http.client.BadStatusLine(MARK)
        if kind == 'not json':
            return Reply(b'<html>' + MARK.encode(), {'ETag': '"e"'})
        if kind == 'list':
            return Reply(b'[1]', {'ETag': '"e"'})
        if kind == 'deep':
            return Reply(deep, {'ETag': '"e"'})
        return Reply(json.dumps(body).encode(), {'ETag': '"e"'}, cut=kind == 'cut off')
    return kind + (f' {code}' if kind == 'http' else ''), answer


def calls(folder):
    """{name: call(client)}: every public call of the shop client."""
    archive, picture = folder / 'product.zip', folder / 'cover.png'
    archive.write_bytes(b'PK34')
    from PIL import Image
    Image.new('RGB', (600, 600), 'white').save(picture)
    return {
        'check_token': lambda c: c.check_token(), 'upload_file': lambda c: c.upload_file(archive),
        'create_product': lambda c: c.create_product(name='Plan', description='A plan.', price=0, file_url='https://files.example.com/zip'),
        'get_product': lambda c: c.get_product('p1'), 'update_product': lambda c: c.update_product('p1', name='Plan', description='A plan.'),
        'update_listing': lambda c: c.update_listing('p1', name='Plan'), 'upload_image': lambda c: c.upload_image('p1', picture),
        'replace_files': lambda c: c.replace_files('p1', archive, 'product.zip'), 'add_cover': lambda c: c.add_cover('p1', 'https://files.example.com/c.png'),
        'list_offer_codes': lambda c: c.list_offer_codes('p1'), 'delete_offer_code': lambda c: c.delete_offer_code('p1', 'o'),
        'create_offer_code': lambda c: c.create_offer_code('p1', 'START', 20, '2027-01-01T00:00:00Z', '2027-01-08T00:00:00Z'),
        'enable': lambda c: c.enable('p1'), 'disable': lambda c: c.disable('p1'), 'delete': lambda c: c.delete('p1'),
        'list_categories': lambda c: c.list_categories(), 'list_products': lambda c: c.list_products(), 'list_sales': lambda c: c.list_sales()}


def once(call, rng):
    """(kinds of the answers, problem or '') of one call; the first answers are often right, so the later steps are reached too."""
    kinds, sent = [], []
    good = rng.randint(0, 3)

    def opener(request, timeout=None):
        sent.append((request.get_method(), request.full_url))
        kind, answer = ('right', lambda _r: Reply(json.dumps(RIGHT).encode(), {'ETag': '"e"'})) if len(sent) <= good else reply(rng)
        kinds.append(kind)
        return answer(request)
    client = gumroad_api.Client(HIDDEN, opener=opener, sleep=lambda _s: None)
    problem = ''
    try:
        call(client)
    except gumroad_api.APIError as exc:
        words = str(exc) + str(exc.reason)
        if HIDDEN in words or MARK in words:
            problem = 'the error shows the key or the text of the answer'
    except Exception as exc:       # noqa: BLE001 - this is what we look for
        problem = f'not a clean stop: {type(exc).__name__}'
    for index in range(1, len(sent)):
        method, url = sent[index]
        if method == 'POST' and url.endswith(MAKES_NEW) and sent[index - 1] == sent[index] and kinds[index - 1].startswith('http 5'):
            problem = problem or 'sent again although the first one may have worked'
    return kinds, problem


def play(count=100, seed=6):
    found, examples, total = defaultdict(Counter), {}, 0
    with tempfile.TemporaryDirectory() as folder:
        for name, call in calls(Path(folder)).items():
            rng = random.Random(f'{seed}-{name}')
            for _ in range(count):
                total += 1
                kinds, problem = once(call, rng)
                if problem:
                    found[name][problem] += 1
                    examples.setdefault((name, problem), kinds[-1] if 'clean' in problem else kinds[-2])
    return {'total': total, 'found': found, 'examples': examples}


def table(result):
    bad = sum(sum(row.values()) for row in result['found'].values())
    lines = ['# Random shop answers', '', f"{result['total']} calls to a stand-in shop with random answers. Not a clean stop: {bad}.", '',
             '| Call | Problem | Times | An answer that does it |', '|---|---|---|---|']
    for name, row in sorted(result['found'].items()):
        lines += [f"| {name} | {problem} | {times} | {result['examples'][name, problem]} |" for problem, times in row.most_common()]
    return '\n'.join(lines + ([] if bad else ['| - | none | 0 | - |'])) + '\n'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--count', type=int, default=100)
    parser.add_argument('--seed', type=int, default=6)
    parser.add_argument('--table')
    args = parser.parse_args(argv)
    text = table(play(args.count, args.seed))
    if args.table:
        Path(args.table).write_text(text)
    print(text)
    return 0


if __name__ == '__main__':
    sys.exit(main())
