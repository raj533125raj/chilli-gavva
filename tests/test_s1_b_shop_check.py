"""S1-B: 'Shop check 0/25 ready' - every kind of listing can pass, a really bad one still fails, the card says why."""
import copy
import datetime as dt
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

try:
    from PIL import Image
except ImportError:
    Image = None

import free_sample
import gumroad_autolist as auto
import gumroad_bundles
import gumroad_samples
import listing_audit as audit
import listing_repairs as repairs

NOW = dt.datetime(2026, 12, 24, 7, tzinfo=dt.timezone.utc)
GOOD = ('<p>WHAT YOU GET: subscription-tracker.xlsx</p><p>WHO IT IS FOR: parents</p><p>HOW IT WORKS: unzip and open</p>'
        '<p>FORMAT: XLSX</p><p>LICENSE: personal use</p><p>FAQ: How do I open it?</p>')
FULL = '<p>Full version: <a href="https://example.gumroad.com/l/p1?utm_source=sample">Subscription Tracker for Parents</a></p>'


def picture(path, size=(1280, 720)):
    Image.new('RGB', size, 'white').save(path)


@unittest.skipUnless(Image, 'Pillow required')
class ShopCheck(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.root, self.db = Path(tmp.name), str(Path(tmp.name) / 'robot.db')
        self.remote = {}
        for n in (1, 2):
            folder = self.root / 'upload' / f'{n}-subscription-tracker'
            folder.mkdir(parents=True)
            with zipfile.ZipFile(folder / 'product.zip', 'w') as z:
                z.writestr('README.md', '# Subscription Tracker for Parents\n')
                z.writestr('subscription-tracker.xlsx', 'buyer workbook')
            for name in ('cover.png', 'preview-1.png', 'preview-2.png', 'preview-3.png'):
                picture(folder / name)
        sample = self.root / 'lead-samples' / '1-subscription-tracker'
        sample.mkdir(parents=True)
        (sample / 'sample.json').write_text(json.dumps({'full_pack_id': 1, 'full_pack_title': 'Subscription Tracker for Parents'}))
        for name in ('cover.png', 'preview-1.png', 'preview-2.png', 'preview-3.png'):
            picture(sample / name)
        bundle = self.root / 'bundles' / '4-parents-bundle'
        bundle.mkdir(parents=True)
        picture(bundle / 'cover.png')
        with zipfile.ZipFile(bundle / 'product.zip', 'w') as z:
            z.writestr('CONTENTS.txt', 'Subscription Bundle')
            for n in (1, 2):
                z.writestr(f'{n}-subscription/subscription-tracker.xlsx', 'buyer workbook')
        self.live(1, 'Subscription Tracker Spreadsheet for Parents', GOOD + '<p><a href="https://example.gumroad.com/l/p3">Free sample</a></p>')
        self.live(2, 'Subscription Tracker Spreadsheet for Parents', GOOD)                    # no live sample of this pack
        self.live(3, 'Free sample: Subscription Tracker for P - Preview PDF', GOOD + FULL, price=0, covers=[], thumbnail_url=None)
        self.live(4, 'Subscription Tracker Bundle', GOOD, covers=[], thumbnail_url=None)
        with auto.connect(self.db) as conn:
            gumroad_samples.schema(conn)
            conn.execute("INSERT INTO gumroad_samples VALUES('sheets',3,1)")
            gumroad_bundles.schema(conn)
            conn.execute("INSERT INTO gumroad_bundles(buyer,aid,members,parts_cents,advice_cents,url) VALUES('parent',4,'[1, 2]',9,5,'https://example.gumroad.com/l/p4')")
        gumroad_samples.save_link(SimpleNamespace(aid=3, sample_parent=1, name='x'), 'https://example.gumroad.com/l/p3', self.db)
        auto.put('enabled', True, self.db); auto.put('probe', dict(ok=True), self.db)
        self.client = Mock()
        self.client.list_products.side_effect = lambda: copy.deepcopy(list(self.remote.values()))
        self.client.get_product.side_effect = lambda pid: copy.deepcopy(self.remote[pid])
        self.client.update_listing.side_effect = lambda pid, **f: self.remote[pid].update(f)

        def upload(pid, path, thumbnail=False):
            if thumbnail:
                self.remote[pid]['thumbnail_url'] = 'https://example.com/t.jpg'
            else:
                self.remote[pid]['covers'] = self.remote[pid]['covers'] + [
                    dict(type='image', url=f'https://example.com/{pid}-{len(self.remote[pid]["covers"])}.png')]
        self.client.upload_image.side_effect = upload

    def live(self, n, name, description, **more):
        pid = f'p{n}'
        self.remote[pid] = dict(dict(
            id=pid, name=name, published=True, price=500, thumbnail_url='https://example.com/t.jpg', description=description,
            covers=[dict(type='image', url=f'https://example.com/{n}-{i}.png') for i in range(4)], files=[dict(id='keep')],
            short_url=f'https://example.gumroad.com/l/{pid}', tags=['subscription tracker', 'parents']), **more)
        with auto.connect(self.db) as conn:
            conn.execute('INSERT INTO gumroad_attempts VALUES(?,?,?,?,?,?,?,?)', (n, 1, '2026-12-01', 'listed', pid, self.remote[pid]['short_url'], 'sheets', name))

    def row(self, n):
        return audit.audit_live(self.remote[f'p{n}'], self.db, self.root)

    def test_a_pack_without_a_live_sample_can_be_ready_and_one_with_a_sample_must_link_it(self):
        self.assertEqual((self.row(1)['missing'], self.row(2)['missing']), ([], []))
        self.assertTrue(self.row(2)['ready'])
        self.remote['p1']['description'] = GOOD
        self.assertEqual(self.row(1)['missing'], ['sample'])

    def test_real_defects_of_samples_and_bundles_are_named(self):
        self.assertEqual(set(self.row(3)['missing']), {'cover', 'thumbnail', 'previews', 'title'})
        self.assertEqual(set(self.row(4)['missing']), {'cover', 'thumbnail', 'previews'})

    def test_a_really_bad_listing_still_fails_in_every_kind(self):
        for n in (1, 2, 3, 4):
            with self.subTest(n=n):
                self.remote[f'p{n}'].update(name='Resume Bundle Pack', description='<p>Nice</p>', covers=[], thumbnail_url=None, tags=[], price=None)
                row = self.row(n)
                self.assertFalse(row['ready'])
                self.assertLessEqual({'title', 'cover', 'thumbnail', 'previews', 'tags', 'price', *audit.SECTIONS}, set(row['missing']))
        self.assertIn('sample', self.row(3)['missing'])      # a sample that does not lead to the full pack

    def test_a_sample_that_costs_money_or_a_product_without_files_is_not_ready(self):
        self.remote['p3']['price'] = 500
        self.assertIn('price', self.row(3)['missing'])
        unknown = dict(self.remote['p2'], id='other', short_url='https://example.gumroad.com/l/other')
        self.assertEqual(audit.reason_counts([audit.audit_live(unknown, self.db, self.root)]), {'files': 1})

    def test_repairs_make_the_shop_ready_three_a_day_and_never_touch_sample_or_bundle_text(self):
        texts = {pid: p['description'] for pid, p in self.remote.items()}
        with patch.object(repairs, 'truth_plan_full', return_value=({}, [], None)), patch.object(repairs, 'repairable', return_value=False), \
                patch('listing_information.plan', return_value={}):
            changed = repairs.run(self.db, self.root, NOW, self.client)
        self.assertEqual(changed, ['p3', 'p4'])
        self.assertEqual(self.remote['p3']['name'], 'Free sample: Subscription Tracker for Parents - Preview PDF')
        self.assertEqual({pid: p['description'] for pid, p in self.remote.items()}, texts)
        self.assertEqual(self.remote['p3']['price'], 0)
        facts = auto.get('shop_check', {}, self.db)
        self.assertEqual((facts['ready'], facts['total'], facts['reasons']), (4, 4, {}))
        self.assertEqual(repairs.evening_line(self.db, NOW), 'Shop check: 4/4 ready, 2 ee roju sari chesanu')

    def test_the_card_names_the_top_reason_with_its_count(self):
        auto.put('shop_check', dict(total=25, ready=4, day=auto.local_day(NOW), reasons={'faq': 3, 'previews': 12, 'cover': 12}), self.db)
        self.assertEqual(repairs.evening_line(self.db, NOW), 'Shop check: 4/25 ready (preview pictures takkuva: 12), 0 ee roju sari chesanu')
        self.assertEqual(set(repairs.REASON_WORDS), set(audit.WEIGHTS) | {'files'})

    def test_names_are_cut_between_words(self):
        self.assertEqual(free_sample.short_name('Payment Set-Aside Tracker Spreadsheet for Freelancers', 43), 'Payment Set-Aside Tracker Spreadsheet')
        self.assertEqual(free_sample.short_name('Focus Planner', 43), 'Focus Planner')


class BundleText(unittest.TestCase):
    MEMBERS = [SimpleNamespace(aid=n, name=f'Budget Sheet {n}') for n in (1, 2)]
    LINKS = {1: 'https://example.gumroad.com/l/a', 2: 'https://example.gumroad.com/l/b'}

    def test_a_bundle_page_has_every_section_and_only_real_formats(self):
        text = gumroad_bundles.description_text('Budget', self.MEMBERS, self.LINKS, formats={'xlsx', 'txt'})
        for key, rx in audit.SECTIONS.items():
            self.assertRegex(text, '(?i)' + rx, key)
        self.assertIn('spreadsheet (.xlsx)', text)
        self.assertNotIn('.pdf', text)

    def test_the_bundle_link_is_read_from_the_bundle_record(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = str(Path(tmp) / 'robot.db')
            url = 'https://example.gumroad.com/l/bundle'
            with auto.connect(db) as conn:
                gumroad_bundles.schema(conn)
                conn.execute("INSERT INTO gumroad_bundles(buyer,aid,members,parts_cents,advice_cents,url) VALUES('budget',9,'[1, 2]',9,5,?)", (url,))
            auto.put('enabled', True, db); auto.put('probe', dict(ok=True), db)
            live = dict(id='b9', published=True, short_url=url, description='old')
            client = Mock()
            client.list_products.return_value = [live]
            client.update_listing.side_effect = lambda pid, **f: live.update(f)
            client.get_product.side_effect = lambda pid: dict(live)
            gumroad_bundles.queue_text(9, db, NOW)
            with patch.object(gumroad_bundles, 'rebuild', return_value=SimpleNamespace(description='new text')):
                self.assertEqual(gumroad_bundles.repair_queued(client, db, tmp, NOW), [9])
            self.assertEqual(live['description'], 'new text')

    def test_an_old_unconfirmed_bundle_record_no_longer_stops_the_shop_check(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = str(Path(tmp) / 'robot.db')
            with repairs.connect(db) as conn:
                conn.execute("INSERT INTO listing_repairs(key,product_id,day,state,expected) VALUES('k','b9','2026-12-20','reserved','{\"bundle\": 9}')")
            self.assertFalse(repairs.reconcile([dict(id='b9')], db, NOW))
            with repairs.connect(db) as conn:
                self.assertEqual(conn.execute('SELECT state FROM listing_repairs').fetchone()[0], 'owner')


if __name__ == '__main__':
    unittest.main()
