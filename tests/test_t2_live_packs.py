"""T2-I: the seven live document packs: ready at the new level, old ZIP untouched until the new one is confirmed."""
import datetime as dt
import hashlib
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
import doc_depth
import live_doc_packs as live
import p2_live25
import product_builder
import truth_check

SHARED = {}


def setUpModule():
    SHARED['temp'] = tempfile.TemporaryDirectory()
    products = Path(SHARED['temp'].name)
    SHARED['products'] = products
    old = {}
    for aid, folder, _name, _buyer, files, *_rest in p2_live25.ROWS:
        if aid in live.NUMBERS:                              # the live packs as the shop has them: names of files only
            pack = products / 'upload' / folder
            pack.mkdir(parents=True)
            with zipfile.ZipFile(pack / 'product.zip', 'w') as archive:
                for name in files:
                    archive.writestr(name, b'old')
            old[aid] = pack / 'product.zip'
    SHARED['old'] = old
    SHARED['before'] = {aid: path.read_bytes() for aid, path in old.items()}
    SHARED['made'] = {aid: live.build(aid, products, old[aid]) for aid in live.NUMBERS}


def tearDownModule():
    SHARED['temp'].cleanup()


class Shop:
    """A small fake of the shop and of T1's file upgrade: at most 3 products a day in one shared ledger."""

    def __init__(self, products, old):
        self.products, self.files = products, {aid: path.read_bytes() for aid, path in old.items()}
        self.ledger, self.asked, self.unclear = {}, {}, {}

    def used(self, day):
        return self.ledger.setdefault(day, set())

    def run(self, day, answer):
        for aid in live.NUMBERS:
            if aid in self.unclear:                          # an unclear answer is only read again, never sent again
                sha = self.unclear.pop(aid)
                if hashlib.sha256(self.files[aid]).hexdigest() == sha:
                    live.confirmed(aid, self.products, sha)
                continue
            waiting = live.ready_zip(aid, self.products)
            if not waiting or len(self.used(day)) >= 3:
                continue
            path, sha = waiting
            self.used(day).add(aid)
            self.asked[aid] = self.asked.get(aid, 0) + 1
            result = answer(day, aid)
            if result in ('ok', 'silent'):
                self.files[aid] = path.read_bytes()
            if result == 'ok':
                live.confirmed(aid, self.products, sha)
            elif result in ('silent', 'lost'):
                self.unclear[aid] = sha


class LivePacks(unittest.TestCase):
    def test_all_seven_are_ready(self):
        self.assertEqual(sorted(SHARED['old']), sorted(live.NUMBERS))
        for aid, info in SHARED['made'].items():
            with self.subTest(aid):
                self.assertEqual((info['state'], info['problems']), ('ready', []))
                folder = SHARED['products'] / 'next' / str(aid) / info['folder']
                self.assertEqual(truth_check.check(str(folder))['verdict'], 'ready')
                self.assertIsNone(product_builder._risky_text(str(live.spec(aid)['listing'])))

    def test_the_texts_say_what_is_in_the_files(self):
        titles = set()
        for aid, info in SHARED['made'].items():
            data, folder = live.spec(aid), SHARED['products'] / 'next' / str(aid) / info['folder']
            titles.add(data['listing']['title'])
            self.assertLessEqual(len(data['listing']['title']), 70)
            main = next(p for p in sorted(folder.glob('*-A4.pdf')) if 'ink' not in p.name)
            pages = len(truth_check._pdf_pages(str(main)))
            if aid == 22:
                self.assertGreaterEqual(pages, 30)
                self.assertGreater(doc_depth.measure(folder)['different_pages'], 24)
            else:
                self.assertIn(f'{pages}-page', data['listing']['description'])
        self.assertEqual(len(titles), 7)                     # three of them carried the same name in the shop

    def test_buyers_find_every_file_of_the_old_pack(self):
        for aid in live.NUMBERS:
            if live.spec(aid).get('new_topic'):
                continue
            new = live._inside(SHARED['products'] / 'next' / str(aid) / 'product.zip')
            for name in live._inside(SHARED['old'][aid]):
                self.assertIn(name, new, aid)

    def test_a_missing_old_file_stops_the_pack(self):
        with tempfile.TemporaryDirectory() as temp:
            old = Path(temp) / 'old.zip'
            with zipfile.ZipFile(old, 'w') as archive:
                archive.writestr('single-column-resume-planner-A4.pdf', b'x')
            place = SHARED['products'] / 'next' / '30'
            found = live.problems(30, place / SHARED['made'][30]['folder'], place / 'product.zip', old)
            self.assertTrue(any('single-column-resume-planner-A4.pdf' in line for line in found))

    def test_a_changed_zip_is_never_handed_out(self):
        with tempfile.TemporaryDirectory() as temp:
            live.build(57, temp)
            path, sha = live.ready_zip(57, temp)
            self.assertFalse(live.confirmed(57, temp, 'other'))
            path.write_bytes(path.read_bytes() + b'x')
            self.assertIsNone(live.ready_zip(57, temp))

    def test_fourteen_days(self):
        shop = Shop(SHARED['products'], SHARED['old'])
        new = {aid: SHARED['made'][aid]['sha256'] for aid in live.NUMBERS}
        first = dt.date(2027, 1, 4)

        def answer(day, aid):
            if day == 1 and aid == 30:
                return 'refused'                             # the shop says no: tried again on a later day
            if day == 1 and aid == 56:
                return 'silent'                              # uploaded, but no answer came back
            if day == 2 and aid == 58:
                return 'lost'                                # neither uploaded nor answered
            return 'ok'
        done_on = {}
        for day in range(1, 15):
            shop.run(day, answer)
            self.assertLessEqual(len(shop.used(day)), 3)
            for aid in live.NUMBERS:
                state = live.receipt(aid, SHARED['products'])['state']
                same = hashlib.sha256(shop.files[aid]).hexdigest() == new[aid]
                if state == 'confirmed':
                    self.assertTrue(same, f'{first + dt.timedelta(days=day - 1)} {aid}')
                    done_on.setdefault(aid, day)
                self.assertEqual(SHARED['old'][aid].read_bytes(), SHARED['before'][aid])   # the old ZIP on disk stays
        self.assertEqual(sorted(done_on), sorted(live.NUMBERS))
        self.assertLessEqual(max(done_on.values()), 6)
        self.assertEqual(shop.asked[56], 1)                  # an unclear upload is not sent twice
        self.assertEqual(live.build(22, SHARED['products'])['state'], 'confirmed')         # and nothing is built again


if __name__ == '__main__':
    unittest.main()
