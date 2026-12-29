"""Y6-B-2: sixty differences between the shop and the robot's book, played on a stand-in shop (no network, no key).

    python3 tools/sell_shop_day.py                    every case, 4 at a time
    python3 tools/sell_shop_day.py --cases 3,14       only these
    python3 tools/sell_shop_day.py --table docs/Y6-SHOP-DAY.md

Every case: a shop that is in order, one difference, then six days of the robot's real daily work (listing_repairs, gumroad_retitle, refund_choice,
price_writer, shop_day). Afterwards the book must say what the shop shows, the owner heard it exactly once, a person's own choice still stands,
what the robot may repair is repaired, and no day changed more than three products.
"""
import argparse
import copy
import datetime as dt
import io
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
from unittest import mock
import zipfile

os.environ.setdefault('CHILLI_TEST', '1')
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT)]
UTC = dt.timezone.utc
START = dt.datetime(2026, 12, 7, 6, tzinfo=UTC)
PRICE = int('5' + '00')
PACKS = {1: 'Monthly Budget Sheet', 2: 'Weekly Meal Sheet', 3: 'Reading Log Sheet', 4: 'Garden Season Sheet', 5: 'Travel Packing Sheet'}
SAMPLE, BUNDLES, DAYS = 6, {7: (1, 2, 3), 8: (3, 4, 5)}, 6
TREE = [{'id': 11, 'path': 'Business > Spreadsheets'}, {'id': 12, 'path': 'Films'}]
TEXT = ('<p>{0}: a workbook for your own notes.</p><p>What you get: one Excel workbook and a README.</p><p>Who it is for: people who keep their own lists.</p>'
        '<p>How to use: open the workbook and type.</p><p>Format: XLSX.</p><p>Licence: personal use.</p><p>FAQ: Can I print it? Yes.</p>')
FULL = '<p>Full version: <a href="https://shop.gumroad.com/l/pack-1">Monthly Budget Sheet</a></p>'


def workbook(topic, tabs=4, rows=6):
    out = io.BytesIO()
    with zipfile.ZipFile(out, 'w') as z:
        z.writestr('xl/workbook.xml', '<workbook><sheets>' + ''.join(f'<sheet name="{topic} {n + 1}" r:id="r{n}"/>' for n in range(tabs)) + '</sheets></workbook>')
        z.writestr('xl/_rels/workbook.xml.rels', '<x>' + ''.join(f'<Relationship Id="r{n}" Target="worksheets/s{n}.xml"/>' for n in range(tabs)) + '</x>')
        for n in range(tabs):
            z.writestr(f'xl/worksheets/s{n}.xml', '<s>' + '<row/>' * rows + '</s>')
    return out.getvalue()


class Shop:
    """The product part of the shop's /v2: what is sent is kept, every write is counted per day."""
    def __init__(self):
        self.items, self.codes, self.now, self.writes, self.down, self.reads = {}, {}, START, [], False, 0

    def _up(self):
        from gumroad_api import APIError
        self.reads += 1
        if self.down:
            raise APIError('API timeout leda network ledu')

    def _item(self, pid):
        from gumroad_api import APIError
        self._up()
        if pid not in self.items:
            raise APIError('Product ledu', 404)
        return self.items[pid]

    def list_products(self):
        self._up()
        return copy.deepcopy([p for p in self.items.values() if not p.get('_unlisted')])

    def get_product(self, pid):
        return copy.deepcopy(self._item(pid))

    def list_categories(self):
        return copy.deepcopy(TREE)

    def list_offer_codes(self, pid):
        self._item(pid)
        return copy.deepcopy(self.codes.get(pid, []))

    def delete_offer_code(self, pid, cid):
        self.codes[pid] = [c for c in self.codes.get(pid, []) if c['id'] != cid]

    def _wrote(self, pid, what):
        self.writes.append(((self.now + dt.timedelta(hours=5, minutes=30)).date().isoformat(), pid, what))

    def update_listing(self, pid, **fields):
        item = self._item(pid)
        item.update(copy.deepcopy(fields))
        if 'taxonomy_id' in fields:
            item['category'] = next(row['path'] for row in TREE if row['id'] == fields['taxonomy_id'])
        self._wrote(pid, sorted(fields))
        return copy.deepcopy(item)

    def upload_image(self, pid, path, *, thumbnail=False):
        item = self._item(pid)
        url = f'https://files.example/{pid}-{len(self.writes)}.png'
        if thumbnail:
            item['thumbnail_url'] = url
        else:
            item['covers'].append({'type': 'image', 'original_url': url})
        self._wrote(pid, 'image')

    def replace_files(self, pid, path, name):
        self._item(pid)['files'] = [dict(id=f'f{len(self.writes)}', name=name, size=Path(path).stat().st_size, filetype='zip')]
        self._wrote(pid, 'files')
        return self.get_product(pid)

    def disable(self, pid):
        self._item(pid)['published'] = False
        self._wrote(pid, 'off')

    def enable(self, pid):
        self._item(pid)['published'] = True
        self._wrote(pid, 'on')

    def _request(self, method, endpoint, data=None, retry=True):
        self._up()
        if endpoint == '/refund_policy':
            return {'refund_policy': {'refund_period': '30', 'in_effect': False}}
        pid = endpoint.split('/')[2]
        item = self._item(pid)
        if method == 'PUT':
            for key, value in data.items():
                if key == 'refund_period':
                    item['refund_policy'] = {'refund_period': value}
                else:
                    item[key] = copy.deepcopy(value)
            self._wrote(pid, sorted(data))
        return {'product': copy.deepcopy(item)}


class World:
    def __init__(self, folder, shop=None):
        self.folder, self.db, self.products = Path(folder), str(Path(folder) / 'robot.db'), Path(folder) / 'products'
        self.shop, self.told, self.problems, self.day, self.expect = shop or Shop(), [], [], 0, {}

    def prepare(self):
        from PIL import Image
        import gumroad_autolist as auto
        import gumroad_bundles
        import gumroad_samples
        import selltest
        auto.put('enabled', True, self.db)
        auto.put('probe', {'ok': True}, self.db)

        def fill(folder, files, title, colour):
            folder.mkdir(parents=True)
            with zipfile.ZipFile(folder / 'product.zip', 'w') as z:
                for name, data in files.items():
                    z.writestr(name, data)
            for n, name in enumerate(('cover.png', 'preview-1.png', 'preview-2.png', 'preview-3.png')):
                Image.new('RGB', (640, 640), (colour * 20 % 255, 90 + n * 30, 120)).save(folder / name)
            (folder / 'listing.txt').write_text(f'TITLE: {title}\n\nDESCRIPTION:\n{title}\n')
            (folder / 'README.md').write_text(f'# {title}\n\nOpen the workbook and type in it.\n')
            (folder / 'listing-profile.private.json').write_text(json.dumps({'price_cents': PRICE, 'currency': 'usd', 'taxonomy_id': 11}))
            if folder.parent.name != 'lead-samples':
                auto.put(f"upload_digest_{folder.name.split('-', 1)[0]}", __import__('file_upgrade').digest(folder / 'product.zip'), self.db)
        for aid, title in PACKS.items():
            topic = title.rsplit(' ', 1)[0]
            fill(self.products / 'upload' / f'{aid}-pack', {'workbook.xlsx': workbook(topic), 'README.md': f'# {title}\n\nOpen the workbook and type in it.\n'}, title, aid)
        fill(self.products / 'lead-samples' / '1-sample', {'sample.pdf': b'%PDF-1.4 sample'}, 'Free sample: Monthly Budget Sheet - preview PDF', 6)
        (self.products / 'lead-samples' / '1-sample' / 'sample.json').write_text(json.dumps({'full_pack_title': PACKS[1], 'full_pack_id': 1}))
        names = dict(PACKS)
        names[SAMPLE] = 'Free sample: Monthly Budget Sheet - preview PDF'
        with auto.connect(self.db) as conn:
            gumroad_samples.schema(conn)
            gumroad_bundles.schema(conn)
            conn.execute("INSERT INTO gumroad_samples VALUES('sheets',?,1)", (SAMPLE,))
        for aid, members in BUNDLES.items():
            names[aid] = 'Bundle: ' + ', '.join(PACKS[m].replace(' Sheet', '') for m in members) + ' Sheets'
            files = {f'{PACKS[m].lower().replace(" ", "-")}/workbook.xlsx': workbook(PACKS[m].rsplit(' ', 1)[0]) for m in members}
            fill(self.products / 'bundles' / f'{aid}-bundle', files, names[aid], aid)
            with auto.connect(self.db) as conn:
                conn.execute('INSERT INTO gumroad_bundles(buyer,aid,members,parts_cents,advice_cents,url) VALUES(?,?,?,?,?,?)', (f'buyer{aid}', aid, json.dumps(members), PRICE * 3, PRICE * 2, f'https://shop.gumroad.com/l/pack-{aid}'))
        for aid, title in names.items():
            url = f'https://shop.gumroad.com/l/pack-{aid}'
            folder = next(p for p in self.products.glob('*/*') if p.name.startswith(f'{1 if aid == SAMPLE else aid}-') and (p.parent.name == 'lead-samples') == (aid == SAMPLE))
            self.shop.items[f'p{aid}'] = dict(
                id=f'p{aid}', name=title, published=True, price=0 if aid == SAMPLE else PRICE, currency='usd', description=TEXT.format(title) + (FULL if aid == SAMPLE else ''), short_url=url, custom_permalink=f'pack-{aid}',
                tags=['monthly', 'workbook', 'excel', 'notes', 'lists'], taxonomy_id=11, category='Business > Spreadsheets', thumbnail_url=f'https://files.example/t{aid}.png',
                covers=[{'type': 'image', 'original_url': f'https://files.example/{aid}-{n}.png'} for n in range(4)], refund_policy={'refund_period': '30'},
                files=[dict(id='f', name='product.zip', size=(folder / 'product.zip').stat().st_size, filetype='zip')])
            with auto.connect(self.db) as conn:
                conn.execute("INSERT INTO approvals(id,kind,title,payload,status) VALUES(?,'public_draft',?,'{}','approved')", (aid, title))
                conn.execute("INSERT INTO gumroad_attempts VALUES(?,1,'2026-11-01','listed',?,?,'sheets',?)", (aid, f'p{aid}', url, title))
            if aid in PACKS:
                assert __import__('tg_listed').set_listed(aid, url, self.db, START)['ok']
        with selltest._connect(self.db) as conn:
            conn.execute('CREATE TABLE IF NOT EXISTS sell_test_sample_links (approval_id INTEGER PRIMARY KEY, url TEXT NOT NULL)')
            conn.execute('INSERT INTO sell_test_sample_links VALUES(1,?)', (f'https://shop.gumroad.com/l/pack-{SAMPLE}',))

    # -- one day of the robot's own daily work --------------------------------------------------------------------
    def run(self, days=1):
        import gumroad_retitle
        import listing_repairs
        import money_watch
        import price_writer
        import refund_choice
        import shop_day
        for _ in range(days):
            self.day += 1
            now = self.shop.now = START + dt.timedelta(days=self.day)
            if self.shop.down and self.shop.down is not True:
                self.shop.down -= 1
            gumroad_retitle.run(self.db, self.products, now, self.shop)
            listing_repairs.run(self.db, self.products, now, self.shop)
            price_writer.run(self.db, now, self.shop, self.products)
            refund_choice.run(self.db, now, self.shop)
            self.result = shop_day.run(self.db, now, self.shop, self.products)
            line = shop_day.evening_line(self.db, now + dt.timedelta(hours=9))
            if line:
                self.told.append((self.day, line))
                shop_day.mark_reported(self.db)
            card = shop_day.card(self.db, now)
            if len(card.split('\n')) > 5 or card.count('Next:') != 1 or not card.split('\n')[-1].startswith('Next:') or re.search(r'[$₹]|\b500\b', card + line):
                self.problems.append('the card breaks the word rules: ' + card)
        used = {}
        for day, pid, _what in self.shop.writes:
            used.setdefault(day, set()).add(pid)
        for day, pids in used.items():
            if len(pids) > 3:
                self.problems.append(f'{len(pids)} products changed on {day}')

    # -- what a person can check ------------------------------------------------------------------------------------
    def record(self, aid):
        import gumroad_autolist as auto
        return auto.records(self.db)[aid]

    def ok(self, what, true):
        if not true:
            self.problems.append(what)

    def same(self):
        """The robot's records against the shop, for every product it sells."""
        import gumroad_autolist as auto
        import money_watch
        import tg_listed
        links = {r['id']: r['url'] for r in tg_listed.all_listed(self.db)}
        for aid, row in auto.records(self.db).items():
            item = self.shop.items.get(str(row['product_id'])) or {}
            on = bool(item) and item.get('published') is True and not item.get('deleted')
            self.ok(f'#{aid} book {row["state"]}, shop {"on" if on else "off"}', (row['state'] == 'listed') == on)
            if on:
                self.ok(f'#{aid} name in the book differs', row['title'] == item['name'])
                self.ok(f'#{aid} link in the book differs', row['url'] == item['short_url'])
            if aid in PACKS:
                self.ok(f'#{aid} buyers link', links.get(aid, '') == (item.get('short_url') if on else ''))
        gate = auto.get('money_gate_G2', {}, self.db)
        left = self.expect.get('open', 0)
        self.ok(f"gate says {gate.get('good')}/{gate.get('total')}, expected {left} open", gate.get('total', 0) - gate.get('good', -9) == left)

    def heard(self, *words):
        """Each of these words was told on exactly one evening; without words the owner heard nothing."""
        if not words:
            self.ok(f'told without need: {self.told}', not self.told)
        for word in words:
            days = [d for d, line in self.told if word in line]
            self.ok(f'"{word}" told {len(days)} times', len(days) == 1)


CASES = []


def case(title, **expect):
    def add(function):
        CASES.append((title, function, expect))
        return function
    return add


def item(w, aid):
    return w.shop.items[f'p{aid}']


def answer(w, words):
    """What the owner types; the answer keeps the owner-word rules."""
    import tg_shopday
    with mock.patch.dict(os.environ, TELEGRAM_CHAT_ID='12345'):
        said = tg_shopday.handle(words, {'chat_id': '12345', 'db_path': w.db, 'now': w.shop.now, 'products_dir': str(w.products)})['text']
    w.ok('owner words: ' + said, len(said.split('\n')) <= 5 and said.count('Next:') == 1)
    return said


def autofiles(w):
    import file_upgrade
    import gumroad_autolist as auto
    auto.put(file_upgrade.SWITCH, True, w.db)


def launch(w, aid, end_days, shown=True, shown_end=None):
    import gumroad_autolist as auto
    import gumroad_offers
    end = (START + dt.timedelta(days=w.day + end_days)).isoformat()
    with auto.connect(w.db) as conn:
        gumroad_offers.schema(conn)
        conn.execute("INSERT INTO gumroad_launch_offers VALUES(?,?,?,?,?,'c1','active')", (aid, f'p{aid}', f'launch{aid}', START.isoformat(), end))
    if shown:
        w.shop.codes[f'p{aid}'] = [{'id': 'c1', 'name': f'launch{aid}', 'expires_at': shown_end or end}]


# -- gone or off ---------------------------------------------------------------------------------------------
@case('a product deleted by hand')
def deleted(w):
    del w.shop.items['p2']
    yield
    w.heard('#2 shop lo ledu')


@case('a deleted product that the list still shows as deleted')
def deleted_flag(w):
    item(w, 2).update(deleted=True, published=False)
    yield
    w.heard('#2 shop lo ledu')


@case('the free sample deleted by hand')
def sample_deleted(w):
    del w.shop.items['p6']
    yield
    w.heard('#6 shop lo ledu')
    import listing_repairs
    w.ok('the sample link still stands', not listing_repairs.sample_url(1, w.db))


@case('a bundle deleted by hand')
def bundle_deleted(w):
    del w.shop.items['p7']
    yield
    w.heard('#7 shop lo ledu')
    import gumroad_bundles
    w.ok('the bundle link still stands', not next(r['url'] for r in gumroad_bundles.rows(w.db) if r['aid'] == 7))


@case('a product switched off by hand')
def switched_off(w):
    item(w, 3)['published'] = False
    yield
    w.heard('#3 shop lo OFF')
    w.ok('the robot switched it on again', item(w, 3)['published'] is False)


@case('a bundle switched off by hand')
def bundle_off(w):
    item(w, 8)['published'] = False
    yield
    w.heard('#8 shop lo OFF')


@case('switched off, and the owner wants it back')
def off_back(w):
    item(w, 3)['published'] = False
    w.run()
    w.ok('no command named', '/relist 3' in answer(w, '/shopday back 3'))
    yield
    w.heard('#3 shop lo OFF')


@case('two products deleted on one day')
def two_deleted(w):
    del w.shop.items['p2'], w.shop.items['p4']
    yield
    w.heard('#2 shop lo ledu', '#4 shop lo ledu')


@case('six products missing at once: nothing is believed', open=6)
def six_missing(w):
    kept = {f'p{n}': w.shop.items.pop(f'p{n}') for n in range(1, 7)}
    yield
    w.heard('chala products')
    w.ok('the book was changed', all(w.record(n)['state'] == 'listed' for n in range(1, 9)))
    w.shop.items.update(kept)


@case('six products missing, and the owner says it is true')
def six_true(w):
    for n in range(1, 7):
        del w.shop.items[f'p{n}']
    w.run()
    answer(w, '/shopday nijam')
    w.shop.now -= dt.timedelta(days=0)
    w.day -= 1
    yield
    w.ok('the book still sells them', all(w.record(n)['state'] == 'disabled' for n in range(1, 7)))


@case('deleted by hand, and the owner wants it back')
def gone_back(w):
    del w.shop.items['p2']
    w.run()
    answer(w, '/shopday back 2')
    row = w.record(2)
    w.ok(f'not free for a new listing: {row}', row['state'] == 'failed' and row['tries'] == 0 and not row['product_id'])
    import gumroad_autolist as auto
    with auto.connect(w.db) as conn:
        conn.execute("UPDATE gumroad_attempts SET state='disabled' WHERE aid=2")
    yield


@case('switched on again by hand after /unlist')
def on_again(w):
    import gumroad_autolist as auto
    w.shop.now = START + dt.timedelta(days=w.day, hours=8)
    auto.change_listing(4, False, w.db, w.products, w.shop.now, w.shop)
    w.run()
    item(w, 4)['published'] = True
    w.day += 1
    yield
    w.heard('#4 shop lo malli ON')


# -- names ----------------------------------------------------------------------------------------------------
def rename(w, aid, name):
    item(w, aid)['name'] = name


@case('a true new name by hand stays')
def renamed(w):
    rename(w, 1, 'Monthly Budget Workbook')
    yield
    w.heard('#1 peru')
    w.ok('the name did not stay', item(w, 1)['name'] == 'Monthly Budget Workbook')


@case('a bundle renamed by hand stays')
def bundle_renamed(w):
    rename(w, 8, 'Bundle: Garden Season, Travel Packing, Reading Log Sheets')
    yield
    w.heard('#8 peru')
    w.ok('the name did not stay', item(w, 8)['name'].startswith('Bundle: Garden'))


@case('a name by hand, and the owner wants the old one')
def rename_back(w):
    old = item(w, 1)['name']
    rename(w, 1, 'Monthly Budget Workbook')
    w.run()
    answer(w, '/shopday back 1')
    yield
    w.heard('#1 peru')
    w.ok('the old name is not back', item(w, 1)['name'] == old)


@case('a name by hand that the files do not hold')
def rename_untrue(w):
    rename(w, 5, 'Wedding Guest Planner PDF With 90 Pages')
    yield
    w.heard('#5 files tho kalavani')
    w.ok('an untrue name stands', 'Wedding' not in item(w, 5)['name'])


@case('a name changed by hand twice')
def renamed_twice(w):
    rename(w, 1, 'Monthly Budget Workbook')
    w.run(2)
    rename(w, 1, 'Monthly Budget Spreadsheet')
    yield
    w.ok(f'told {len(w.told)} times', len(w.told) == 2)
    w.ok('the last name did not stay', item(w, 1)['name'] == 'Monthly Budget Spreadsheet')


@case('two of the robot\'s products get one name by hand')
def twins(w):
    rename(w, 2, item(w, 1)['name'])
    yield
    names = [p['name'] for p in w.shop.items.values()]
    w.ok('two products still have one name', len(set(names)) == len(names))


@case('the owner copies a product: same name twice', open=2)
def copied(w):
    w.shop.items['x9'] = dict(copy.deepcopy(item(w, 3)), id='x9', short_url='https://shop.gumroad.com/l/copy', custom_permalink='copy')
    yield
    w.heard('ade peru tho inkokati')
    w.ok('the owner\'s copy was changed', not [x for x in w.shop.writes if x[1] == 'x9'])


@case('a product of the owner\'s own')
def foreign(w):
    w.shop.items['x9'] = dict(copy.deepcopy(item(w, 3)), id='x9', name='My Own Thing', tags=[], files=[], short_url='https://shop.gumroad.com/l/lbfcae')
    yield
    w.heard()
    w.ok('the owner\'s product was changed', not [x for x in w.shop.writes if x[1] == 'x9'])


# -- price ------------------------------------------------------------------------------------------------------
def private_price(w, aid):
    return json.loads(next((w.products / 'upload').glob(f'{aid}-*/listing-profile.private.json')).read_text())['price_cents']


def priced(aid, factor):
    def play(w):
        item(w, aid)['price'] = int(PRICE * factor)
        yield
        w.heard(f'#{aid} price')
        w.ok('the price did not stay', item(w, aid)['price'] == int(PRICE * factor))
        if aid in PACKS:
            w.ok('the private price file is old', private_price(w, aid) == int(PRICE * factor))
    return play


case('a higher price by hand stays')(priced(1, 2))
case('a lower price by hand stays')(priced(2, 0.5))
case('a bundle price by hand stays')(priced(7, 3))


@case('a price by hand, and the owner wants the old one')
def price_back(w):
    item(w, 1)['price'] = PRICE * 2
    w.run()
    answer(w, '/shopday back 1')
    yield
    w.heard('#1 price')
    w.ok(f"price {item(w, 1)['price']}", item(w, 1)['price'] == PRICE)


@case('another currency by hand')
def currency(w):
    item(w, 1)['currency'] = 'inr'
    yield
    w.heard('#1 price')


@case('made free by hand')
def free(w):
    item(w, 1)['price'] = 0
    yield
    w.heard('#1 price')
    w.ok('the price did not stay', item(w, 1)['price'] == 0)


# -- words --------------------------------------------------------------------------------------------------------
@case('true words added by hand stay')
def words_true(w):
    item(w, 1)['description'] += '<p>Thank you for looking.</p>'
    yield
    w.heard('#1 page matalu')
    w.ok('the words did not stay', 'Thank you for looking' in item(w, 1)['description'])


@case('the page text emptied by hand')
def words_empty(w):
    item(w, 1)['description'] = ''
    yield
    w.heard('#1 files tho kalavani')
    w.ok('the page is still empty', len(item(w, 1)['description']) > 200)


@case('a page that says something the file does not hold')
def words_untrue(w):
    item(w, 2)['description'] = item(w, 2)['description'].replace('4 tabs', '45 tabs') + '<p>Includes 12 bonus videos and a PDF guide.</p>'
    yield
    w.heard('#2 files tho kalavani')
    w.ok('the untrue words stand', 'bonus videos' not in item(w, 2)['description'])


@case('words by hand, and the owner wants the old ones')
def words_back(w):
    old = item(w, 1)['description']
    item(w, 1)['description'] += '<p>Thank you for looking.</p>'
    w.run()
    answer(w, '/shopday back 1')
    yield
    w.ok('the old words are not back', item(w, 1)['description'] == old)


# -- search words and category ---------------------------------------------------------------------------------------
def no_tags(aid):
    def play(w):
        item(w, aid)['tags'] = []
        yield
        w.ok(f"search words {item(w, aid)['tags']}", 1 <= len(item(w, aid)['tags']) <= 10)
    return play


case('a pack without search words')(no_tags(1))
case('a bundle without search words')(no_tags(7))
case('the free sample without search words')(no_tags(6))


@case('search words with a brand and far too long')
def tags_bad(w):
    item(w, 1)['tags'] = ['a very long search word that nobody types', 'monthly budget']
    yield
    w.ok('the bad word stands', all(len(t) <= 20 for t in item(w, 1)['tags']))


@case('other true search words by hand')
def tags_hand(w):
    item(w, 1)['tags'] = list(reversed(item(w, 1)['tags']))[:-1]
    yield
    w.heard('#1 search words')


def no_category(aid):
    def play(w):
        item(w, aid).update(category=None, taxonomy_id=None)
        yield
        w.ok('no category', item(w, aid).get('taxonomy_id') == 11)
    return play


case('a pack without a category')(no_category(1))
case('a bundle without a category')(no_category(7))


# -- files --------------------------------------------------------------------------------------------------------------
@case('the file is gone, the file switch is OFF', open=1)
def file_gone(w):
    item(w, 1)['files'] = []
    yield
    w.heard('#1 shop lo FILE ledu')
    w.ok('files were written without a yes', not [x for x in w.shop.writes[w.start:] if x[2] == 'files'])


@case('the file is gone, the file switch is ON')
def file_gone_on(w):
    autofiles(w)
    item(w, 1)['files'] = []
    yield
    w.heard('#1 shop lo FILE ledu')
    w.ok('the file is not back', len(item(w, 1)['files']) == 1)


@case('the file is gone, the owner says /shopday back')
def file_gone_back(w):
    item(w, 2)['files'] = []
    w.run()
    answer(w, '/shopday back 2')
    yield
    w.heard('#2 shop lo FILE ledu')
    w.ok('the file is not back', len(item(w, 2)['files']) == 1)


@case('the file of a bundle is gone, the switch is ON')
def bundle_file_gone(w):
    autofiles(w)
    item(w, 7)['files'] = []
    yield
    w.ok('the file is not back', len(item(w, 7)['files']) == 1)


@case('another file by hand stays')
def file_hand(w):
    autofiles(w)
    item(w, 3)['files'] = [dict(id='h', name='mine.zip', size=12345, filetype='zip')]
    yield
    w.heard('#3 file')
    w.ok('the owner\'s file is gone', item(w, 3)['files'][0]['name'] == 'mine.zip')


@case('another file by hand, and the owner wants the old one')
def file_hand_back(w):
    item(w, 3)['files'] = [dict(id='h', name='mine.zip', size=12345, filetype='zip')]
    w.run()
    answer(w, '/shopday back 3')
    yield
    w.ok('the old file is not back', item(w, 3)['files'][0]['name'] == 'product.zip')


@case('a second file added by hand stays')
def file_second(w):
    item(w, 3)['files'].append(dict(id='h', name='extra.pdf', size=777, filetype='pdf'))
    yield
    w.heard('#3 file')
    w.ok('a file was taken away', len(item(w, 3)['files']) == 2)


@case('file gone, but the robot\'s copy is not the promised one', open=1)
def file_unknown(w):
    autofiles(w)
    item(w, 1)['files'] = []
    with zipfile.ZipFile(w.products / 'upload' / '1-pack' / 'product.zip', 'a') as z:
        z.writestr('other.txt', 'not checked')
    yield
    w.ok('an unknown file went to buyers', not item(w, 1)['files'])


# -- pictures --------------------------------------------------------------------------------------------------------------
def no_pictures(*aids, left=0):
    def play(w):
        for aid in aids:
            item(w, aid)['covers'] = item(w, aid)['covers'][:left]
        yield
        for aid in aids:
            w.ok(f"#{aid} has {len(item(w, aid)['covers'])} pictures", len(item(w, aid)['covers']) >= 4)
    return play


case('a pack without pictures')(no_pictures(1))
case('one picture deleted by hand')(no_pictures(2, left=3))
case('a bundle without a picture')(no_pictures(7))
case('both bundles without a picture')(no_pictures(7, 8))
case('the free sample without pictures')(no_pictures(6))


@case('the small square picture is gone')
def no_thumb(w):
    item(w, 1)['thumbnail_url'] = None
    yield
    w.ok('no square picture', bool(item(w, 1)['thumbnail_url']))


# -- refund rule, codes, link -------------------------------------------------------------------------------------------------
@case('the refund rule changed by hand against the owner\'s own choice')
def refund(w):
    import refund_choice
    refund_choice.choose('30', w.db, START)
    w.run(2)
    item(w, 2)['refund_policy'] = {'refund_period': '14'}
    yield
    w.ok('two refund rules in one shop', item(w, 2)['refund_policy']['refund_period'] == '30')


@case('the launch code deleted by hand')
def code_gone(w):
    launch(w, 1, 9, shown=False)
    yield
    import gumroad_offers
    w.heard('#1 offer code')
    w.ok('buyers still read about it', not gumroad_offers.active(1, w.db, w.shop.now))


@case('a launch code that ends as promised')
def code_ends(w):
    launch(w, 1, 2)
    yield
    w.heard()


@case('the launch code made longer by hand')
def code_longer(w):
    launch(w, 1, 9, shown_end='2027-06-01T00:00:00+00:00')
    yield
    w.heard('#1 offer code')


@case('a code by hand that never ends')
def code_forever(w):
    w.shop.codes['p2'] = [{'id': 'h', 'name': 'FRIENDS', 'expires_at': None}]
    yield
    w.heard('#2 offer code')


@case('a code by hand that never ends, and the owner ends it')
def code_ended(w):
    w.shop.codes['p2'] = [{'id': 'h', 'name': 'FRIENDS', 'expires_at': None}, {'id': 'k', 'name': 'SHORT', 'expires_at': '2027-06-01T00:00:00+00:00'}]
    w.run(7)
    w.ok('not asked first', 'FRIENDS' in answer(w, '/shopday code 2') and '/shopday code 2' in answer(w, '/shopday') and len(w.shop.codes['p2']) == 2)
    answer(w, '/shopday code 2 end')
    yield
    w.ok(f"codes left {w.shop.codes['p2']}", [c['name'] for c in w.shop.codes['p2']] == ['SHORT'])


@case('a new address by hand')
def new_link(w):
    item(w, 1).update(short_url='https://shop.gumroad.com/l/budget', custom_permalink='budget')
    yield
    w.ok('the listing day was lost', __import__('tg_listed').get_listed(1, w.db)['listed_ts'].startswith('2026-12-07'))


# -- the shop itself --------------------------------------------------------------------------------------------------------------
@case('the shop does not answer for two days')
def shop_down(w):
    w.shop.down = 2
    yield
    w.heard()


@case('one product does not answer for a day')
def one_silent(w):
    from gumroad_api import APIError
    real, bad = w.shop.get_product, [w.day + 1]

    def get(pid):
        if pid == 'p3' and w.day in bad:
            raise APIError('API timeout leda network ledu')
        return real(pid)
    w.shop.get_product = get
    w.run()
    w.shop.get_product = real
    yield
    w.heard()


@case('hidden on the shop page by the shop', open=1)
def hidden(w):
    import public_store
    import gumroad_autolist as auto
    real = w.run

    def run(days=1):
        for _ in range(days):
            day = auto.local_day(START + dt.timedelta(days=w.day + 1))
            auto.put(public_store.STATE_KEY, {'day': day, 'api': 8, 'public': 7, 'hidden': [{'id': 'p4', 'name': 'x', 'reason': 'x'}]}, w.db)
            real()
    w.run = run
    yield
    w.heard()


@case('nothing is different')
def quiet(w):
    yield
    w.heard()
    w.ok(f'written without need: {w.shop.writes[w.start:]}', not w.shop.writes[w.start:])


# -- sixty more: two things changed by hand on one day (Y6, endless list) ---------------------------------------------------------------------
def _name(w, aid):
    rename(w, aid, PACKS[aid].replace('Sheet', 'Excel Workbook'))
    return lambda: item(w, aid)['name'].endswith('Excel Workbook')


def _price(w, aid):
    item(w, aid)['price'] = PRICE * 2
    return lambda: item(w, aid)['price'] == PRICE * 2


def _words(w, aid):
    item(w, aid)['description'] += '<p>Thank you for looking.</p>'
    return lambda: 'Thank you for looking' in item(w, aid)['description']


def _tags(w, aid):
    item(w, aid)['tags'] = []
    return lambda: 1 <= len(item(w, aid)['tags']) <= 10


def _pictures(w, aid):
    item(w, aid)['covers'] = []
    return lambda: len(item(w, aid)['covers']) >= 4


def _file(w, aid):
    item(w, aid)['files'] = [dict(id='h', name='mine.zip', size=12345, filetype='zip')]
    return lambda: item(w, aid)['files'][0]['name'] == 'mine.zip'


def _own_code(w, aid):
    w.shop.codes[f'p{aid}'] = [{'id': 'h', 'name': 'FRIENDS', 'expires_at': None}]
    return lambda: len(w.shop.codes[f'p{aid}']) == 1


def _category(w, aid):
    item(w, aid).update(category=None, taxonomy_id=None)
    return lambda: item(w, aid).get('taxonomy_id') == 11


def _off(w, aid):
    item(w, aid)['published'] = False
    return lambda: item(w, aid)['published'] is False


def _gone(w, aid):
    del w.shop.items[f'p{aid}']
    return lambda: f'p{aid}' not in w.shop.items


# what the owner did: (his hand, the word he must read once or '' when the robot repairs it silently)
HANDS = {'the name': (_name, 'peru'), 'the price': (_price, 'price'), 'the words': (_words, 'page matalu'), 'no search words': (_tags, ''), 'no pictures': (_pictures, ''),
         'another file': (_file, 'file'), 'a code without an end': (_own_code, 'offer code'), 'no category': (_category, ''), 'switched off': (_off, 'shop lo OFF'), 'deleted': (_gone, 'shop lo ledu')}


def both(one, two, first, second):
    def play(w):
        stays = [HANDS[one][0](w, first), HANDS[two][0](w, second)]
        if 'code' in one + two:
            w.run(2)                                                   # codes of a product without a code of our own are read once a week
        yield
        for hand, aid, right, other in ((one, first, stays[0], two), (two, second, stays[1], one)):
            word = HANDS[hand][1]
            if hand == 'the words' and other == 'another file' and first == second:      # the page still speaks of the file that is gone: corrected and told
                right, word = (lambda: 'mine.zip' in item(w, aid)['description'] or 'product.zip' not in item(w, aid)['description']), 'files tho kalavani'
            w.ok(f'{hand} of #{aid} is not as it must be', right())
            days = [d for d, line in w.told if word and re.search(rf'#{aid}\b[^#]*{word}', line)]
            w.ok(f'{hand} of #{aid} told {len(days)} times: {w.told}', len(days) == bool(word))
    return play


MORE = []
_same = [name for name in HANDS if name not in ('switched off', 'deleted')]
for _n, (_a, _b) in enumerate((a, b) for i, a in enumerate(_same) for b in _same[i + 1:]):
    MORE.append((f'{_a} and {_b}, one product', both(_a, _b, _n % 5 + 1, _n % 5 + 1), {}))
_pairs = [(a, b) for a in ('switched off', 'deleted') for b in _same] + [(a, a) for a in HANDS] + [(_same[k], _same[(k + 3) % 8]) for k in range(6)]
for _n, (_a, _b) in enumerate(_pairs):
    MORE.append((f'{_a}, and on another product {_b}', both(_a, _b, _n % 5 + 1, (_n + 2) % 5 + 1), {}))


def settled(folder):
    """A shop that is in order after the robot's own first days; every case starts from a copy of it."""
    w = World(folder)
    w.prepare()
    w.run(8)
    return w


def rehearse(number, start=None):
    """The faults of one case; [] = right."""
    import guardrails
    import gumroad_autolist as auto
    title, function, expect = (CASES + MORE)[number - 1]
    with tempfile.TemporaryDirectory(prefix='shopday-') as temp:
        first = Path(temp) / 'first'
        if start is None:
            first.mkdir()
            start = settled(first)
        folder = Path(temp) / 'case'
        shutil.copytree(start.folder, folder, symlinks=True)
        with mock.patch.object(guardrails, 'DB_PATH', str(folder / 'robot.db')), mock.patch.dict(os.environ, CHILLI_PRODUCTS_DIR=str(folder / 'products')):
            w = World(folder, copy.deepcopy(start.shop))
            w.day, w.expect, w.start = start.day, expect, len(start.shop.writes)
            w.problems += [f'not settled: {start.result}'] if start.result else []
            steps = function(w)
            next(steps)
            w.run(DAYS)
            for _ in steps:
                pass
            if number and 'six products missing at once' not in title:
                w.same()
        assert auto
    return w.problems


def _share(numbers):
    with tempfile.TemporaryDirectory(prefix='shopday-start-') as temp:
        start, out = settled(temp), {}
        for n in numbers:
            try:
                out[n] = rehearse(n, start)
            except Exception as exc:                                  # a crash is a fault of that case, not of the rehearsal
                out[n] = [f'stopped: {type(exc).__name__}: {exc}'[:200]]
        return out


def main(argv=None):
    from concurrent.futures import ProcessPoolExecutor
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--cases')
    parser.add_argument('--jobs', type=int, default=4)
    parser.add_argument('--sixty', action='store_true', help='the sixty further cases: two things changed by hand on one day')
    parser.add_argument('--table')
    args = parser.parse_args(argv)
    numbers = [int(n) for n in args.cases.split(',')] if args.cases else [n + len(CASES) for n in range(1, len(MORE) + 1)] if args.sixty else list(range(1, len(CASES) + 1))
    found = {}
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        for part in pool.map(_share, [numbers[n::args.jobs] for n in range(args.jobs) if numbers[n::args.jobs]]):
            found.update(part)
    good = sum(not faults for faults in found.values())
    for n in sorted(found):
        print(f"{n:2} {'ok ' if not found[n] else 'BAD'} {(CASES + MORE)[n - 1][0]}" + ''.join('\n      - ' + fault for fault in found[n][:6]))
    print(f'SHOP DAY: {good} of {len(found)} differences right')
    if args.table:
        lines = ['# Shop and robot book: sixty differences', '', f'Played by `python3 tools/sell_shop_day.py` on a stand-in shop: {good} of {len(found)} right.', '',
                 '| # | Difference | Result |', '|---|---|---|'] + [f"| {n} | {(CASES + MORE)[n - 1][0]} | {'right' if not found[n] else 'WRONG'} |" for n in sorted(found)]
        Path(args.table).write_text('\n'.join(lines) + '\n')
    return 0 if good == len(found) else 1


if __name__ == '__main__':
    raise SystemExit(main())
