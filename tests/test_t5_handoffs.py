"""Changes other teams apply from docs/T5-HANDOFF-*.patch; each check wakes up when its patch is in."""
import datetime as dt
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import gumroad_autolist as auto
import refund_choice
import robot_visits

ROOT = Path(__file__).resolve().parent.parent
NOW = dt.datetime(2026, 12, 23, 7, tzinfo=dt.timezone.utc)


def has(name, words):
    return words in (ROOT / name).read_text(encoding='utf-8')


class Handoffs(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root, self.db = Path(temp.name), str(Path(temp.name) / 'robot.db')

    @unittest.skipUnless(has('store_health.py', 'json_url'), 'T5-HANDOFF-visits.patch is not applied yet')
    def test_daily_checks_open_no_product_page(self):
        import site_health
        import store_health
        rows = [dict(id=f'p{n}', name=f'Pack {n}', short_url=f'https://shop.gumroad.com/l/p{n}') for n in range(22)]
        opened = []

        def data(url):
            opened.append(url)
            return json.dumps(dict(name='Pack ' + url.split('/l/p')[1][:-5], summary='s', covers=[{}], is_published=True,
                                   description_html='<p>Hello <a href="https://shop.gumroad.com/l/s">sample</a></p>'))
        result = store_health.check(rows, data, NOW)
        self.assertEqual((result['checked'], len(opened)), (22, 22))
        self.assertTrue(all(u.endswith('.json') for u in opened))
        facts = store_health.page_facts(data('https://shop.gumroad.com/l/p1.json'))
        self.assertEqual((facts['name'], facts['covers'], facts['links']), ('Pack 1', 1, ['https://shop.gumroad.com/l/s']))
        site = '<a href="https://shop.gumroad.com/l/ok">a</a><a href="https://shop.gumroad.com/l/gone">b</a>'
        seen = []

        def fetch(url):
            seen.append(url)
            return (200, site) if 'gumroad' not in url else (200, '{}') if '/ok' in url else (404, '')
        _pages, broken = site_health.link_check('https://example.org', fetch)
        self.assertEqual(broken, ['https://shop.gumroad.com/l/gone'])
        self.assertNotIn('https://shop.gumroad.com/l/ok', seen)

    @unittest.skipUnless(has('site_trust.py', 'refund_choice'), 'T5-HANDOFF-refund-page.patch is not applied yet')
    def test_site_says_the_shops_refund_rule(self):
        import site_trust
        self.assertNotIn('14 days', site_trust.page_html('refund', 'https://example.org', self.db))
        auto.put(refund_choice.KEY, dict(want='14', done=False), self.db)
        self.assertNotIn('14 days', site_trust.page_html('refund', 'https://example.org', self.db))
        auto.put(refund_choice.KEY, dict(want='14', done=True), self.db)
        self.assertIn('within 14 days', site_trust.page_html('refund', 'https://example.org', self.db))

    @unittest.skipUnless(has('upload_pack.py', 'START-HERE.txt'), 'T5-HANDOFF-start-here.patch is not applied yet')
    def test_new_zip_has_start_here(self):
        import upload_pack
        source = self.root / '7-budget'
        source.mkdir()
        (source / 'budget.xlsx').write_bytes(b'x')
        for name, text in (('README.md', 'Read'), ('LICENSE.txt', 'Personal use only'), ('listing.md', '# Budget Sheet')):
            (source / name).write_text(text)
        with patch('truth_check.check', return_value={'verdict': 'ready'}), patch('truth_check.image_texts', return_value=[]), \
                patch.object(upload_pack, '_scan'), patch.object(upload_pack, '_listing', return_value='Title: Budget Sheet\n'), \
                patch.object(upload_pack, '_listed_extras', return_value=[]):
            made = upload_pack.make(source, self.root / 'out')
        with zipfile.ZipFile(made / 'product.zip') as archive:
            text = archive.read('START-HERE.txt').decode()
        self.assertIn('Budget Sheet', text)
        self.assertNotIn('PRINT', text)

    @unittest.skipUnless(has('gumroad_samples.py', 'sample_plan'), 'T5-HANDOFF-samples.patch is not applied yet')
    def test_plan_gives_more_than_one_sample_per_kind_only_when_on(self):
        from types import SimpleNamespace
        import gumroad_samples
        import sample_plan
        import tg_listed
        packs = [SimpleNamespace(aid=n, name=f'Budget Sheet {n}', kind='sheets', price=1) for n in (1, 2, 3)]
        with auto.connect(self.db) as conn:
            for p in packs:
                conn.execute("INSERT INTO approvals(id,kind,title,payload,status) VALUES(?,'public_draft',?,'{}','approved')", (p.aid, p.name))
                conn.execute('INSERT INTO gumroad_attempts VALUES(?,?,?,?,?,?,?,?)', (p.aid, 1, '2026-12-01', 'listed', f'p{p.aid}',
                                                                                     f'https://gumroad.com/l/p{p.aid}', 'sheets', p.name))
        for p in packs:
            tg_listed.set_listed(p.aid, f'https://gumroad.com/l/p{p.aid}', self.db, NOW)
        auto.put('enabled', True, self.db)
        auto.put('probe', {'ok': True}, self.db)

        def choices(_db, _root, _now=None, selection=None):
            chosen = selection or {}
            return [p for p in packs if p.aid in chosen.get('include', {1, 2, 3}) and p.kind not in chosen.get('exclude_kinds', ())]
        with patch.object(auto, 'choices', side_effect=choices), patch.object(gumroad_samples, 'build', side_effect=lambda parent, *_a: parent.aid):
            self.assertEqual(gumroad_samples.choices(self.db, self.root, NOW), [1])
            auto.put(sample_plan.SWITCH, True, self.db)
            self.assertEqual(sorted(gumroad_samples.choices(self.db, self.root, NOW)), [1, 2, 3])


if __name__ == '__main__':
    unittest.main()
