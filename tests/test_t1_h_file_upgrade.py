"""T1-H: a checked new ZIP replaces the one file of the same product; fake store, no network."""
import datetime as dt
import io
import json
import os
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch
from urllib import error

import file_upgrade as up
import gumroad_api
import gumroad_autolist as auto
import guardrails
import listing_builder
import listing_repairs
import live_rebuild
import pack_upgrade
import tg_autofiles
from tests.only_own import only_own_tests

OWNER = '4' * 8
NOW = dt.datetime(2027, 1, 5, 9, tzinfo=dt.timezone.utc)


class Shop:
    """Keeps products like the store does; `lose` / `refuse` say what happens to the next write."""
    def __init__(self):
        self.products, self.writes, self.reads, self.lose, self.refuse, self.also = {}, 0, 0, None, 0, {}

    def add(self, pid, **more):
        self.products[pid] = dict({'id': pid, 'name': 'Budget ' + pid, 'description': 'Real text', 'price': 5, 'currency': 'usd',
                                   'published': True, 'short_url': f'https://example.gumroad.com/l/{pid}',
                                   'files': [{'id': 'f0', 'name': 'product.zip', 'size': 11, 'filetype': 'zip'}]}, **more)

    def get_product(self, pid):
        self.reads += 1
        return json.loads(json.dumps(self.products[pid]))

    def replace_files(self, pid, path, name):
        self.writes += 1
        if self.refuse:
            self.refuse -= 1
            raise gumroad_api.APIError('scope ledu (403)', 403)
        if self.lose != 'before':
            self.products[pid]['files'] = [{'id': f'f{self.writes}', 'name': name, 'size': Path(path).stat().st_size}]
            self.products[pid].update(self.also)
        if self.lose:
            exc = gumroad_api.APIError('API timeout leda network ledu')
            exc.sent = True
            raise exc
        return self.get_product(pid)


class Case(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.db, self.products, self.shop = str(root / 'robot.db'), root / 'products', Shop()
        guardrails.connect(self.db).close()
        for target in (patch.object(up, 'problems', return_value=[]), patch.object(listing_repairs, 'allowed', return_value=True),
                       patch.dict(os.environ, {'TELEGRAM_CHAT_ID': OWNER, 'CHILLI_TEST': '1'})):
            target.start()
            self.addCleanup(target.stop)
        auto.put(up.SWITCH, True, self.db)

    def test_todo_asks_once_until_the_owner_answers(self):
        self.pack(12)
        with patch.object(up, 'waiting', return_value=[(12, 'p12', '', None, 'h')]):
            self.assertEqual(up.todo_rows(self.db), [])                         # setUp answered "on"
            auto.put(up.SWITCH, None, self.db)
            row, = up.todo_rows(self.db)
            self.assertEqual((row['yes'], row['no']), ('/autofiles on', '/autofiles off'))
            auto.put(up.SWITCH, False, self.db)
            self.assertEqual(up.todo_rows(self.db), [])

    def pack(self, aid, **more):
        folder = self.products / 'new-files' / str(aid) / 'upload' / f'{aid}-budget'
        for place, word in ((self.products / 'upload' / folder.name, 'Old'), (folder, 'New')):
            place.mkdir(parents=True)
            with zipfile.ZipFile(place / 'product.zip', 'w') as archive:
                archive.writestr('README.txt', f'{word} files of pack {aid}')
        (folder.parent.parent / folder.name).mkdir()
        self.shop.add(f'p{aid}', **more)
        with auto.connect(self.db) as conn:
            conn.execute("INSERT INTO gumroad_attempts VALUES(?,1,'2026-12-20','listed',?,?,'paid','Budget')",
                         (aid, f'p{aid}', self.shop.products[f'p{aid}']['short_url']))
        with live_rebuild.connect(self.db) as conn:
            conn.execute("INSERT INTO live_rebuilds(aid,revision,day,state,reason) VALUES(?,'r','2027-01-01','ready','')", (aid,))
        return folder

    def go(self, days=0, hours=0):
        return up.run(self.db, self.products, NOW + dt.timedelta(days=days, hours=hours), self.shop)

    def state(self, aid):
        return next(r['state'] for r in up.receipts(self.db) if r['aid'] == aid)


@only_own_tests
class Upgrade(Case):
    def test_off_by_default_and_nothing_is_read_or_written(self):
        self.pack(12)
        auto.put(up.SWITCH, None, self.db)
        self.assertEqual((self.go(), self.shop.writes, self.shop.reads), ([], 0, 0))

    def test_replaced_once_with_receipt_and_the_old_pack_stays_until_the_store_confirms(self):
        folder = self.pack(12)
        home = self.products / 'upload' / folder.name / 'product.zip'
        (home.parent / listing_builder.PROFILE).write_text('{"private": 1}')
        old_hash, new_hash = up.digest(home), up.digest(folder / 'product.zip')
        self.shop.lose = 'before'
        self.go(-1)
        self.assertEqual(up.digest(home), old_hash)
        self.shop.lose = None
        self.assertEqual(self.go(), [12])
        row = up.receipts(self.db)[0]
        self.assertEqual((row['state'], row['new_hash'], row['old_hash']), ('done', new_hash, old_hash))
        self.assertEqual((up.digest(home), folder.exists()), (new_hash, False))
        self.assertEqual((home.parent / listing_builder.PROFILE).read_text(), '{"private": 1}')
        self.assertEqual((self.go(1), self.go(2), self.shop.writes), ([], [], 2))
        with auto.connect(self.db) as conn:
            text = conn.execute("SELECT text FROM gumroad_notices").fetchone()[0]
        self.assertLessEqual(len(text.splitlines()), 5)
        self.assertEqual(text.count('Next:'), 1)

    def test_shared_ledger_three_a_day_and_todays_product_first(self):
        for aid in (12, 13, 15, 16, 17):
            self.pack(aid)
        with listing_repairs.connect(self.db) as conn:
            conn.execute("INSERT INTO listing_repairs(key,product_id,day,state) VALUES('x','p17',?,'done')", (auto.local_day(NOW),))
        self.assertEqual(self.go(), [17, 12, 13])
        with listing_repairs.connect(self.db) as conn:
            self.assertEqual(listing_repairs.used_products(conn, auto.local_day(NOW)), {'p17', 'p12', 'p13'})
        self.assertEqual(self.go(1), [15, 16])

    def test_owner_product_hidden_product_and_extra_files_are_never_touched(self):
        self.pack(12, short_url='https://example.gumroad.com/l/lbfcae')
        self.pack(13, published=False)
        self.pack(15, files=[{'id': 'a', 'name': 'product.zip', 'size': 1}, {'id': 'b', 'name': 'bonus.pdf', 'size': 2}])
        self.pack(16, files=None)
        self.assertEqual((self.go(), self.shop.writes), ([], 0))
        self.assertEqual([self.state(a) for a in (12, 15, 16)], ['held'] * 3)

    def test_failed_check_holds_the_pack(self):
        self.pack(12)
        with patch.object(up, 'problems', return_value=['3 tabs, needs 6']):
            self.assertEqual(self.go(), [])
        self.assertEqual((self.state(12), self.shop.writes), ('held', 0))

    def test_lost_answer_is_only_read_again_never_written_again(self):
        self.pack(12)
        self.shop.lose = 'after'
        self.assertEqual((self.go(), self.state(12)), ([], 'unclear'))
        self.shop.lose = None
        self.assertEqual((self.go(hours=1), self.shop.writes, self.state(12)), ([12], 1, 'done'))

    def test_lost_answer_with_the_old_file_still_there_waits_six_hours(self):
        self.pack(12)
        self.shop.lose = 'before'
        self.go()
        self.shop.lose = None
        self.assertEqual((self.go(hours=2), self.shop.writes, self.state(12)), ([], 1, 'unclear'))
        self.assertEqual((self.go(hours=7), self.shop.writes, self.state(12)), ([12], 2, 'done'))

    def test_refusals_stop_after_three_days_and_the_owner_steps_stay(self):
        self.pack(12)
        self.shop.refuse = 9
        for day in range(6):
            self.go(day)
        self.assertEqual((self.shop.writes, self.state(12)), (3, 'owner'))
        self.assertIn('Next: /files 12', up.status(self.db, self.products))

    def test_any_other_change_on_the_store_turns_the_switch_off(self):
        self.pack(12), self.pack(13)
        self.shop.also = {'price': 9}
        self.assertEqual((self.go(), self.shop.writes, up.enabled(self.db), self.state(12)), ([], 1, False, 'owner'))

    def test_files_steps_disappear_after_the_confirmed_upload(self):
        import replacement_delivery
        folder = self.pack(12)
        sent = []
        ctx = {'db_path': self.db, 'products_dir': self.products, 'send_document': lambda *a, **k: sent.append(a) or True}
        with patch('tg_files._is_safe_exported_path', return_value=True):
            self.assertIn('Content tab', replacement_delivery.deliver(12, folder, ctx)['text'])
            self.go()
            self.assertIsNone(replacement_delivery.deliver(12, self.products / 'upload' / folder.name, ctx))
        self.assertEqual(len(sent), 1)

    def test_a_bundle_waits_for_its_last_member_and_a_failed_one_is_named(self):
        import gumroad_bundles
        row = {'aid': 165, 'buyer': 'budget', 'members': [12, 17]}
        folder = self.products / 'upload' / '12-x'
        folder.mkdir(parents=True)
        (folder / up.FILE_NAME).write_bytes(b'zip')
        with patch.object(gumroad_bundles, 'rows', return_value=[row]), patch.object(up, '_upload_folder', return_value=folder), \
                patch.object(auto, 'records', return_value={165: {'state': 'listed'}}), patch.object(up, 'waiting', return_value=[]), \
                patch.object(up, 'receipts', return_value=[{'aid': 12, 'state': 'done'}]), \
                patch.object(gumroad_bundles, 'rebuild', side_effect=ValueError('Bundle member pack is no longer ready')) as rebuild:
            with patch.object(live_rebuild, 'due', side_effect=lambda aid, *_a: aid == 17):
                self.assertEqual(up.refresh_bundles(self.db, self.products), [])
                rebuild.assert_not_called()                                      # 17 is not rebuilt yet: no early upload
            with patch.object(live_rebuild, 'due', return_value=False):
                self.assertEqual(up.refresh_bundles(self.db, self.products), [])
            self.assertEqual(auto.get(up.STUCK, None, self.db), {'165': 'Bundle member pack is no longer ready'})
        text = up.status(self.db, self.products)
        self.assertIn('#165', text)
        self.assertLessEqual(len(text.splitlines()), 5)
        self.assertTrue(text.splitlines()[-1].startswith('Next:'))

    def test_owner_switch_words(self):
        ctx = {'db_path': self.db, 'chat_id': OWNER, 'products_dir': self.products}
        self.assertIsNone(tg_autofiles.handle('/autofiles off', dict(ctx, chat_id='1')))
        self.assertTrue(up.enabled(self.db))
        for word, expected in (('off', False), ('on', True), ('status', True), ('maybe', True)):
            text = tg_autofiles.handle('/autofiles ' + word, ctx)['text']
            self.assertEqual(up.enabled(self.db), expected)
            self.assertLessEqual(len(text.splitlines()), 5)
            self.assertEqual(sum(line.startswith('Next:') for line in text.splitlines()), 1)


class Answer(io.BytesIO):
    headers = {'ETag': 'tag'}


class Transport(unittest.TestCase):
    """The real client against a recorded store: order of calls, one write, honest read-back."""
    def client(self, put=None, size=None):
        self.calls = []

        def answer(req, timeout=0):
            kind = (req.get_method(), req.full_url.split('/v2')[-1])
            self.calls.append(kind)
            if kind[0] == 'PUT' and 'products' in kind[1]:
                self.body = json.loads(req.data)
                if put:
                    raise put
            data = {'/files/presign': {'upload_id': 'u', 'key': 'k', 'parts': [{'part_number': 1, 'presigned_url': 'https://up.example/1'}]},
                    '/files/complete': {'file_url': 'https://files.example/product.zip'}}.get(kind[1], {})
            if 'products' in kind[1]:
                data = {'product': {'id': 'p1', 'files': [{'name': 'product', 'size': self.size if size is None else size}]}}
            return Answer(json.dumps(dict(data, success=True)).encode())
        return gumroad_api.Client('t', opener=answer, sleep=lambda s: None)

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.zip = Path(temp.name) / 'product.zip'
        self.zip.write_bytes(b'x' * 50)
        self.size = 50

    def test_upload_then_one_write_then_read_back(self):
        self.client().replace_files('p1', self.zip, 'product.zip')
        self.assertEqual([c[0] for c in self.calls], ['POST', 'PUT', 'POST', 'PUT', 'GET'])
        self.assertEqual(self.body, {'files': [{'url': 'https://files.example/product.zip', 'display_name': 'product.zip'}]})

    def test_lost_or_broken_answers_are_marked_sent_and_not_repeated(self):
        for put in (TimeoutError(), error.HTTPError('https://api.gumroad.com', 502, '', {}, None)):
            with self.assertRaises(gumroad_api.APIError) as caught:
                self.client(put).replace_files('p1', self.zip, 'product.zip')
            self.assertTrue(caught.exception.sent)
            self.assertEqual(sum(c == ('PUT', '/products/p1') for c in self.calls), 1)
        with self.assertRaises(gumroad_api.APIError) as caught:
            self.client(error.HTTPError('https://api.gumroad.com', 403, '', {}, None)).replace_files('p1', self.zip, 'product.zip')
        self.assertFalse(caught.exception.sent)

    def test_wrong_size_on_the_store_is_not_success(self):
        with self.assertRaises(gumroad_api.APIError):
            self.client(size=49).replace_files('p1', self.zip, 'product.zip')


class Checks(unittest.TestCase):
    def test_broken_promises_names_what_buyers_would_lose(self):
        before = dict(sheets=['Bills', 'Goals'], titles=[], files=['a.xlsx', 'a.pdf'], pdfs={'a.pdf': 4}, formulas=10, charts=1,
                      validations=2, csv={'x': 1})
        self.assertEqual(live_rebuild.broken_promises(before, dict(before, sheets=['Bills', 'Goals', 'New'], formulas=900)), [])
        worse = live_rebuild.broken_promises(before, dict(before, sheets=['Bills'], files=['a.xlsx'], pdfs={}, csv={}, charts=0))
        self.assertEqual(len(worse), 5)
        self.assertIn('tab "Goals"', worse)


if __name__ == '__main__':
    unittest.main()
