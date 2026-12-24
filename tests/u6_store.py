"""A small shop for the U6 tests: real product.zip files on disk and a fake store. Not a test module."""
import copy
import datetime as dt
import io
import json
import os
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import gumroad_autolist as auto
from gumroad_api import APIError

NOW = dt.datetime(2026, 12, 24, 7, tzinfo=dt.timezone.utc)
DAY = dt.timedelta(days=1)
CHAT = '12345'


def workbook(tabs, rows=5):
    """The smallest .xlsx that file_facts can count."""
    out = io.BytesIO()
    with zipfile.ZipFile(out, 'w') as z:
        z.writestr('xl/workbook.xml', '<workbook><sheets>' + ''.join(f'<sheet name="Log {n}" r:id="r{n}"/>' for n in range(tabs)) + '</sheets></workbook>')
        z.writestr('xl/_rels/workbook.xml.rels', '<x>' + ''.join(f'<Relationship Id="r{n}" Target="worksheets/s{n}.xml"/>' for n in range(tabs)) + '</x>')
        for n in range(tabs):
            z.writestr(f'xl/worksheets/s{n}.xml', '<s>' + '<row/>' * rows + '</s>')
    return out.getvalue()


class Store:
    def __init__(self):
        self.items, self.writes, self.lose, self.down, self.codes = {}, [], '', False, []

    def list_products(self):
        return copy.deepcopy(list(self.items.values()))

    def get_product(self, pid):
        if self.down:
            raise APIError('API timeout leda network ledu')
        return copy.deepcopy(self.items[pid])

    def list_offer_codes(self, pid):
        if self.down:
            raise APIError('API timeout leda network ledu')
        return copy.deepcopy(self.codes)

    def delete_offer_code(self, pid, cid):
        self.codes = [c for c in self.codes if c['id'] != cid]

    def _request(self, method, endpoint, data=None, retry=True):
        if self.down:
            raise APIError('API timeout leda network ledu')
        self.writes.append((method, endpoint, copy.deepcopy(data)))
        if self.lose == 'before':
            raise APIError('API timeout leda network ledu')
        if endpoint.endswith('/offer_codes'):
            self.codes.append(dict(data, id=f'c{len(self.codes) + 1}', percent_off=data['amount_off'], universal=data.get('universal') == 'true'))
            result = {'offer_code': self.codes[-1]}
        elif '/offer_codes/' in endpoint:
            code = next(c for c in self.codes if c['id'] == endpoint.rsplit('/', 1)[1])
            code.update(data)
            result = {'offer_code': code}
        else:
            item = self.items[endpoint.rsplit('/', 1)[1]]
            item.update(data)
            result = {'product': copy.deepcopy(item)}
        if self.lose == 'after':
            raise APIError('API timeout leda network ledu')
        return result


class Shop(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root, self.products = Path(temp.name), Path(temp.name) / 'products'
        self.db, self.store = str(self.root / 'robot.db'), Store()
        auto.put('enabled', True, self.db)
        auto.put('probe', {'ok': True}, self.db)
        self.enterContext(patch.dict(os.environ, {'TELEGRAM_CHAT_ID': CHAT, 'CHILLI_PRODUCTS_DIR': str(self.products)}))
        self.texts, self.photos = [], []
        self.ctx = {'chat_id': CHAT, 'db_path': self.db, 'products_dir': str(self.products), 'now': NOW,
                    'send_text': lambda text, keyboard=None: self.texts.append(text) or True,
                    'send_photo': lambda path, caption='': self.photos.append(Path(path).read_bytes()) or True}

    def add(self, aid, title, tabs=4, rows=5, price=500, listed=True, kind='sheets', files=None):
        folder = self.products / 'upload' / f'{aid}-pack'
        folder.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(folder / 'product.zip', 'w') as z:
            for name, data in (files or {'sheet.xlsx': workbook(tabs, rows)}).items():
                z.writestr(name, data)
            z.writestr('README.md', 'Read me')
        (folder / 'listing.txt').write_text(f'TITLE: {title}\n\nDESCRIPTION:\n{title}\n')
        (folder / 'listing-profile.private.json').write_text(json.dumps({'price_cents': price, 'currency': 'usd'}))
        size = (folder / 'product.zip').stat().st_size
        self.store.items[f'p{aid}'] = dict(id=f'p{aid}', name=title, published=True, price=price, currency='usd', covers=[],
                                           files=[dict(id='f', name='product.zip', size=size, filetype='zip')],
                                           short_url=f'https://shop.gumroad.com/l/pack-{aid}')
        with auto.connect(self.db) as conn:
            conn.execute("INSERT OR IGNORE INTO approvals(id,kind,title,payload,status) VALUES(?,'public_draft',?,'{}','approved')", (aid, title))
            if listed:
                conn.execute('INSERT OR REPLACE INTO gumroad_attempts VALUES(?,?,?,?,?,?,?,?)',
                             (aid, 1, '2026-12-01', 'listed', f'p{aid}', f'https://shop.gumroad.com/l/pack-{aid}', kind, title))
        return folder

    def words(self, module, text, **ctx):
        """The owner's answer to a command: at most 5 lines and one last Next line."""
        self.texts.clear()
        reply = module.handle(text, dict(self.ctx, **ctx))
        if reply is None:
            return None
        said = str(reply.get('text') or (self.texts or [''])[-1])
        self.assertLessEqual(len(said.splitlines()), 5, said)
        self.assertEqual(said.count('Next:'), 1, said)
        self.assertTrue(said.splitlines()[-1].startswith('Next:'), said)
        return said
