#!/usr/bin/env python3
"""Y6-F-1: a second shop with other habits runs a whole month with the same robot (nothing real: no network, no account, no key).

    python3 tools/sell_second_shop.py                 the month in both shops, side by side
    python3 tools/sell_second_shop.py --packs 5       and five days of real packs: idea -> file -> pictures -> listed in the second shop

The other shop: ids are numbers, money is text ("5.00"), a product is 'open', 'closed' or 'draft', words are one line with commas, all pictures are one
list, a change is only 'accepted' and shows at the second look, sales come two at a time with the newest last, a returned sale has another word.
OtherShop below is that shop. OtherClient is the one class that speaks the robot's simple form (shop_plug.LIST) with it.
"""
import argparse
import collections.abc
import copy
import datetime as dt
import json
import os
from pathlib import Path
import sys
import tempfile
from unittest import mock

os.environ.setdefault('CHILLI_TEST', '1')
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools')]
import sell_shop_day as first       # noqa: E402  the shop, the products and the daily work of the first shop

UTC, DAYS = dt.timezone.utc, 31


def money(cents):
    return f'{cents // 100}.{cents % 100:02d}'


def cents(text):
    whole, part = str(text).split('.')
    return int(whole) * 100 + int(part)


class OtherShop:
    """The shop itself, with its own words. It knows nothing about the robot."""
    def __init__(self):
        self.goods, self.old, self.vouchers, self.orders, self.rules, self.closed, self.next = {}, {}, {}, [], {'money_back_days': 30}, False, 1000

    def _awake(self):
        if self.closed:
            raise ConnectionError('shop does not answer')

    def look(self, number):
        """After a change the first look still shows the old product."""
        self._awake()
        if number not in self.goods:
            raise LookupError(number)
        return copy.deepcopy(self.old.pop(number, self.goods[number]))

    def everything(self):
        self._awake()
        return [copy.deepcopy(self.goods[n]) for n in sorted(self.goods, reverse=True)]

    def change(self, number, **facts):
        self._awake()
        if number not in self.goods:
            raise LookupError(number)
        self.old[number] = copy.deepcopy(self.goods[number])
        self.goods[number].update(copy.deepcopy(facts), revision=self.goods[number]['revision'] + 1)
        return {'accepted': True, 'revision': self.goods[number]['revision']}

    def add(self, **facts):
        self._awake()
        self.next += 1
        self.goods[self.next] = dict({'number': self.next, 'headline': '', 'story': '', 'cost': '0.00', 'money': 'USD', 'state': 'draft', 'words': '', 'shelf': None,
                                      'pictures': [], 'small_picture': None, 'download': None, 'address': '', 'money_back_days': None, 'revision': 1}, **copy.deepcopy(facts))
        return self.next

    def remove(self, number):
        self._awake()
        self.goods.pop(number, None)

    def order_page(self, start):
        self._awake()
        return {'orders': copy.deepcopy(self.orders[start:start + 2]), 'more_from': start + 2 if start + 2 < len(self.orders) else None}


SHELVES = {7: ('Tables', 11, 'Business > Spreadsheets'), 9: ('Movies', 12, 'Films')}
TO_SIMPLE = {'draft': False, 'closed': False, 'open': True}


class OtherClient:
    """The plug for OtherShop: every function of shop_plug.LIST, nothing more."""
    def __init__(self, shop=None):
        self.shop, self.files, self.changed, self.page = shop or OtherShop(), {}, {}, None
        self.asked = set()

    def _say(self, function, *args, **more):
        from gumroad_api import APIError
        try:
            return function(*args, **more)
        except LookupError:
            raise APIError('Product ledu', 404) from None
        except ConnectionError:
            raise APIError('API timeout leda network ledu') from None

    def _simple(self, raw):
        shelf = SHELVES.get(raw['shelf'])
        return dict(id=str(raw['number']), name=raw['headline'], description=raw['story'], price=cents(raw['cost']), currency=raw['money'].lower(), published=TO_SIMPLE[raw['state']],
                    short_url=raw['address'], custom_permalink=raw['address'].rsplit('/', 1)[-1], tags=[w.strip() for w in raw['words'].split(',') if w.strip()],
                    category=shelf[2] if shelf else None, taxonomy_id=shelf[1] if shelf else None, covers=[dict(p, type='image') for p in raw['pictures']],
                    thumbnail_url=raw['small_picture'], files=[dict(raw['download'], id='f', filetype='zip')] if raw['download'] else [],
                    refund_policy={'refund_period': str(raw['money_back_days'])} if raw['money_back_days'] is not None else None, custom_summary=raw.get('short', ''))

    def _raw(self, fields):
        out, shelf = {}, {simple: n for n, (_w, simple, _p) in SHELVES.items()}
        change = {'name': ('headline', str), 'description': ('story', str), 'price': ('cost', money), 'currency': ('money', str.upper), 'tags': ('words', ', '.join),
                  'custom_summary': ('short', str), 'taxonomy_id': ('shelf', shelf.get), 'refund_period': ('money_back_days', int), 'short_url': ('address', str),
                  'published': ('state', lambda on: 'open' if on else 'closed'), 'thumbnail_url': ('small_picture', lambda v: v),
                  'covers': ('pictures', lambda rows: [dict(original_url=r.get('original_url') or r.get('url'), id=r.get('id') or f'k{n}') for n, r in enumerate(rows)]),
                  'files': ('download', lambda rows: dict(name=rows[0]['name'], size=rows[0]['size']) if rows else None)}
        for key, value in fields.items():
            if key in change:
                name, turn = change[key]
                out[name] = turn(value)
        return out

    def _write(self, pid, **raw):
        self.changed[int(pid)] = self._say(self.shop.change, int(pid), **raw)['revision']

    # -- the list ----------------------------------------------------------------------------------------------
    def check_token(self):
        return {'id': 'me'}

    def get_product(self, pid):
        for _look in range(3):                                         # this shop shows a change only at the second look
            raw = self._say(self.shop.look, int(pid))
            if raw['revision'] >= self.changed.get(int(pid), 0):
                break
        return self._simple(raw)

    def list_products(self):
        return [self._simple(raw) for raw in self._say(self.shop.everything)]

    def list_categories(self):
        return [{'id': simple, 'path': path} for _word, simple, path in SHELVES.values()]

    def list_sales(self, after=None, page_key=None, product_id=None):
        page = self._say(self.shop.order_page, int(page_key or 0))
        rows = []
        for o in page['orders']:
            when = dt.datetime.fromtimestamp(o['at'], UTC)
            if after and when.date().isoformat() < after or product_id and str(o['number']) != product_id:
                continue
            rows.append(dict(id='o' + str(o['receipt']), order_id=o['receipt'], product_id=str(o['number']), product_name=o['headline'], created_at=when.strftime('%Y-%m-%dT%H:%M:%SZ'),
                             price=cents(o['paid']), currency=o['money'].lower(), refunded=o['status'] == 'returned', referrer=o['from'], email=o['who']))
        return {'sales': rows, 'next_page_key': str(page['more_from']) if page['more_from'] is not None else None}

    def upload_file(self, path):
        address = f'https://files.example/{len(self.files)}'
        self.files[address] = Path(path).stat().st_size
        return address

    def create_product(self, *, name, description, price, file_url, display_name='product.zip', tags=(), currency='usd', permalink='', summary='', taxonomy_id=None,
                       published=False, customizable_price=False):
        from gumroad_api import APIError
        if published is not False:
            raise APIError('Create draft maatrame')
        number = self._say(self.shop.add, **self._raw(dict(name=name, description=description, price=price, currency=currency, tags=list(tags)[:5], custom_summary=summary, taxonomy_id=taxonomy_id,
                                                      files=[dict(name=display_name, size=self.files[file_url])], short_url='https://gumroad.com/l/' + permalink)))
        return self.get_product(str(number))

    def update_listing(self, pid, **fields):
        self._write(pid, **self._raw(fields))
        return self.get_product(pid)

    update_product = update_listing

    def set_fields(self, pid, fields):
        self._write(pid, **self._raw(fields))

    def set_price(self, pid, whole):
        self._write(pid, cost=money(whole))

    def replace_files(self, pid, path, name):
        self._write(pid, download=dict(name=name, size=Path(path).stat().st_size))
        return self.get_product(pid)

    def _pictures(self, pid):
        return copy.deepcopy(self._say(lambda: self.shop.goods[int(pid)]['pictures']))

    def upload_image(self, pid, path, *, thumbnail=False):
        address = f'https://files.example/{pid}-{self.shop.goods[int(pid)]["revision"]}.png'
        if thumbnail:
            self._write(pid, small_picture=address)
        else:
            self._write(pid, pictures=self._pictures(pid) + [dict(id=f'k{self.shop.goods[int(pid)]["revision"]}', original_url=address)])

    def add_cover(self, pid, url):
        self._write(pid, pictures=self._pictures(pid) + [dict(id='u', original_url=url)])

    def order_pictures(self, pid, ids):
        self._write(pid, pictures=sorted(self._pictures(pid), key=lambda p: ids.index(p['id']) if p['id'] in ids else 99))

    def remove_picture(self, pid, picture):
        self._write(pid, pictures=[p for p in self._pictures(pid) if p['id'] != picture])

    def remove_square(self, pid):
        self._write(pid, small_picture=None)

    def enable(self, pid):
        self._write(pid, state='open')

    def disable(self, pid):
        self._write(pid, state='closed')

    def delete(self, pid):
        self._say(self.shop.remove, int(pid))

    def list_offer_codes(self, pid):
        self._say(self.shop._awake)
        return [dict(id=k, name=v['word'], percent_off=v['less'], universal=v['all'], valid_at=v['from'], expires_at=v['until'], max_purchase_count=v['times'])
                for k, v in self.shop.vouchers.items() if v['all'] or v['number'] == int(pid)]

    def make_code(self, pid, fields):
        self._say(self.shop._awake)
        key = f'v{len(self.shop.vouchers) + 1}'
        self.shop.vouchers[key] = {'word': fields['name'], 'less': fields['amount_off'], 'all': fields.get('universal') == 'true', 'number': int(pid), 'from': fields['valid_at'],
                                   'until': fields['expires_at'], 'times': fields.get('max_purchase_count')}

    def create_offer_code(self, pid, name, percent, valid_at, expires_at):
        self.make_code(pid, dict(name=name, amount_off=percent, universal='false', valid_at=valid_at, expires_at=expires_at))
        return self.list_offer_codes(pid)[-1]

    def change_code(self, offer_id, fields):
        self.shop.vouchers[offer_id].update(fields)

    def delete_offer_code(self, pid, offer_id):
        self._say(self.shop._awake)
        self.shop.vouchers.pop(offer_id, None)

    def refund_policy(self):
        self._say(self.shop._awake)
        return {'refund_period': str(self.shop.rules['money_back_days']), 'in_effect': False}

    def set_refund_policy(self, period):
        self.shop.rules['money_back_days'] = int(period)

    def shop_page(self):
        return self.page

    def check_shop_page(self, text, path=''):
        return {'sanitization_report': {}}

    def set_shop_page(self, text):
        self.page = text


class Goods(collections.abc.MutableMapping):
    """The stand-in month looks at products by the numbers of its own book (p1, p2 ...)."""
    def __init__(self, plug):
        self.plug, self.numbers = plug, {}

    def __getitem__(self, pid):
        return self.plug._simple(self.plug.shop.goods[int(self.numbers.get(pid, pid))])

    def __setitem__(self, pid, simple):
        self.numbers[pid] = self.plug.shop.add(**dict(self.plug._raw(simple), state='open', money_back_days=int(simple['refund_policy']['refund_period'])))

    def __delitem__(self, pid):
        del self.plug.shop.goods[int(self.numbers.get(pid, pid))]

    def __iter__(self):
        return iter(str(n) for n in self.plug.shop.goods)

    def __len__(self):
        return len(self.plug.shop.goods)


class Second(OtherClient):
    """What the month needs around the plug: the clock, the products to begin with, and a list of what the robot asked and wrote."""
    WRITES = {'update_listing', 'update_product', 'set_fields', 'set_price', 'replace_files', 'upload_image', 'order_pictures', 'remove_picture', 'enable', 'disable'}

    def __init__(self):
        super().__init__()
        self.now, self.writes, self.items, self.reads = first.START, [], Goods(self), 0

    down = property(lambda self: self.shop.closed, lambda self, value: setattr(self.shop, 'closed', value))

    def __getattribute__(self, name):
        found = object.__getattribute__(self, name)
        if name.startswith('_') or not callable(found) or name in ('hand', 'sale', 'back', 'asked'):
            return found
        object.__getattribute__(self, 'asked').add(name)
        if name in Second.WRITES:
            def noted(pid, *args, **more):
                self.writes.append(((self.now + dt.timedelta(hours=5, minutes=30)).date().isoformat(), pid, name))
                return found(pid, *args, **more)
            return noted
        return found

    # -- a person at the shop's own page, and buyers ------------------------------------------------------------
    def hand(self, aid, **simple):
        self.shop.goods[self.items.numbers[f'p{aid}']].update(self._raw(simple))

    def sale(self, n, aid, when):
        self.shop.orders.append(dict(receipt=n, number=self.items.numbers[f'p{aid}'], headline='x', at=when.timestamp(), paid=money(first.PRICE), money='USD', status='paid',
                                     who=f'b{n}@x.invalid', **{'from': 'direct'}))

    def back(self, n):
        self.shop.orders[n]['status'] = 'returned'


class First(first.Shop):
    """The same month at the first shop."""
    def __init__(self):
        super().__init__()
        self.sales = []

    def hand(self, aid, **simple):
        self.items[f'p{aid}'].update(simple)

    def sale(self, n, aid, when):
        self.sales.append(dict(id=f'o{n}', order_id=n, product_id=f'p{aid}', product_name='x', created_at=when.strftime('%Y-%m-%dT%H:%M:%SZ'), price=first.PRICE, currency='usd',
                               referrer='direct', email=f'b{n}@x.invalid'))

    def back(self, n):
        self.sales[n]['refunded'] = True

    def list_sales(self, after=None, page_key=None, product_id=None):
        self._up()
        return {'sales': copy.deepcopy([s for s in self.sales if not after or s['created_at'][:10] >= after]), 'next_page_key': None}

    def list_offer_codes(self, pid):
        self._item(pid)
        return copy.deepcopy([c for rows in self.codes.values() for c in rows if c.get('universal') or c['_pid'] == pid])

    def make_code(self, pid, fields):
        self._item(pid)
        self.codes.setdefault(pid, []).append(dict(fields, id=f'c{pid}', percent_off=fields['amount_off'], universal=fields['universal'] == 'true', _pid=pid))


def month(shop, days=DAYS):
    """{'book', 'told', 'shop', 'problems'} after a month in which people, buyers and the owner do things."""
    import gumroad_autolist as auto
    import gumroad_sales
    import money_card
    import newyear_offer
    import price_writer
    import refund_choice
    with tempfile.TemporaryDirectory(prefix='second-shop-') as folder:
        w = first.World(folder, shop)
        w.prepare()
        if isinstance(shop, Second):                       # the book holds the shop's own numbers
            with auto.connect(w.db) as conn:
                for pid, number in shop.items.numbers.items():
                    conn.execute('UPDATE gumroad_attempts SET product_id=? WHERE product_id=?', (str(number), pid))
        book_id = lambda aid: str(auto.records(w.db)[aid]['product_id'])
        messages = []
        for day in range(1, days + 1):
            now = first.START + dt.timedelta(days=day)
            if day == 2:
                refund_choice.choose('14', w.db, now)
            if day == 4:
                shop.hand(2, name='Weekly Meal Plan Sheet')                     # the owner renamed it by hand
            if day == 7:
                shop.hand(3, published=False)
            if day == 9:
                price_writer.say_yes({'4': [first.PRICE, first.PRICE + 100]}, w.db, now)
                price_writer.say_yes({'5': [first.PRICE, first.PRICE - 100]}, w.db, now)
            if day == 11:
                shop.hand(3, published=True)
            shop.down = day in (13, 14)
            if day == 19:                                                      # 26 December: the owner's yes for the New Year code
                newyear_offer.say_yes(20, w.db, now)
            if day == 23:
                del shop.items['p5' if not isinstance(shop, Second) else str(shop.items.numbers['p5'])]
            if day % 3 == 0:
                shop.sale(day // 3 - 1, (1, 2, 4)[day // 3 % 3], now - dt.timedelta(hours=1))
            if day == 20:
                shop.back(1)
            w.run()
            newyear_offer.run(w.db, now, shop)
            gumroad_sales.watch(w.db, now, shop, lambda text: messages.append(text) or True)
        w.same()
        last = first.START + dt.timedelta(days=days)
        since, until = (last - dt.timedelta(days=29)).date().isoformat(), last.date().isoformat()
        look = {aid: next(({k: p[k] for k in ('name', 'price', 'published', 'tags', 'refund_policy')} for p in shop.list_products() if p['id'] == book_id(aid)), None) for aid in auto.records(w.db)}
        return dict(book={aid: (r['state'], r['title'], r['url']) for aid, r in auto.records(w.db).items()}, told=w.told, shop=look, problems=w.problems,
                    sales=money_card.sales(since, until, w.db)['count'], code=newyear_offer.state(w.db).get('state'), refund=refund_choice.state(w.db).get('done'),
                    prices={aid: r['state'] for aid, r in price_writer.rows(w.db).items()}, messages=messages, changes=len(set((d, p) for d, p, _w in shop.writes)))


def played(which, days):
    shop = First() if which == 'first' else Second()
    return month(shop, days), set(getattr(shop, 'asked', ()))


def packs(days, seed=11):
    """Real packs from the idea to the second shop's counter: {'listed', 'open', 'problems'}."""
    import supply_sim
    shop, wrong = OtherClient(), []

    def second(titles=(), texts=()):
        for n, title in enumerate(titles):
            shop.shop.add(headline=title, story=texts[n] if texts else title, address=f'https://gumroad.com/l/old{n}', state='open')
        shop.products = {}
        return shop
    with mock.patch.object(supply_sim, 'FakeGumroad', second):
        before = None
        out = supply_sim.simulate(days, seed, down_days=())
    del before
    goods = [g for g in shop.shop.goods.values() if '/l/old' not in g['address']]
    for g in goods:
        if g['state'] == 'open' and not (g['download'] and g['pictures'] and g['small_picture'] and cents(g['cost']) >= 0 and g['words']):
            wrong.append(f"{g['headline']}: open without file, picture or words")
    return dict(listed=sum(d['listed'] for d in out['days']), open=sum(g['state'] == 'open' for g in goods), problems=wrong, days=[d['listed'] for d in out['days']])


def compare(one, two):
    """The two shops list their products in another order, so the days of the changes may differ; the end must not."""
    return [f'{key}: first shop {one[key]}, second shop {two[key]}' for key in one if key != 'changes' and json.dumps(one[key], sort_keys=True) != json.dumps(two[key], sort_keys=True)]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--packs', type=int, default=0, metavar='DAYS')
    parser.add_argument('--days', type=int, default=DAYS)
    args = parser.parse_args(argv)
    if args.packs:
        got = packs(args.packs)
        print(f"{args.packs} days of real packs: {got['listed']} listed, {got['open']} open at the second shop, a day {got['days']}; problems {got['problems']}")
        return 1 if got['problems'] or got['listed'] != got['open'] else 0
    import shop_plug
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(2) as both:                               # the two shops do not need each other
        (one, _asked), (two, asked) = both.map(played, ('first', 'second'), (args.days,) * 2)
    odd = sorted(asked - set(shop_plug.NAMES))
    faults = compare(one, two) + one['problems'] + two['problems'] + [f'asked something that is not on the list: {odd}'] * bool(odd)
    print(f"{args.days} days: {len(one['book'])} products, sales {one['sales']} and {two['sales']}, changes {one['changes']} and {two['changes']}, "
          f"code {two['code']}, refund days {two['refund']}, prices {two['prices']}")
    print(f'{len(asked & set(shop_plug.NAMES))} of {len(shop_plug.NAMES)} things on the list were asked in this month; {len(faults)} differences')
    for fault in faults:
        print('  ', fault[:600])
    return 1 if faults else 0


if __name__ == '__main__':
    raise SystemExit(main())
