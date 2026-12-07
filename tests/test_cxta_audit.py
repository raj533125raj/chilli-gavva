import copy
import tempfile
from pathlib import Path
import unittest
import zipfile
from unittest.mock import Mock

import listing_audit as audit


def product(number=1):
    return dict(id=f'p{number}', name='Parents Subscription Tracker Spreadsheet', published=True,
                price=0, thumbnail_url='https://example.com/square.jpg',
                covers=[dict(url=f'https://example.com/image-{n}.jpg', type='image') for n in range(4)],
                description='<p>WHAT YOU GET: subscription-tracker.xlsx</p><p>WHO IT IS FOR: parents</p>'
                            '<p>HOW IT WORKS: unzip and open</p><p>FORMAT: XLSX</p><p>LICENSE: personal use</p>'
                            '<p>FAQ: How do I open it?</p><p><a href="https://example.gumroad.com/l/sample">Free sample</a></p>',
                tags=['subscription tracker', 'family planning'])


class Audit(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.pack = Path(tmp.name)
        with zipfile.ZipFile(self.pack/'product.zip', 'w') as z:
            z.writestr('README.md', '# Subscription Tracker for Parents\n')
            z.writestr('subscription-tracker.xlsx', 'buyer workbook')

    def test_twelve_live_shaped_products_read_details_without_writes(self):
        client = Mock()
        client.list_products.return_value = [product(n) for n in range(12)] + [dict(id='draft', published=False)]
        client.get_product.side_effect = lambda pid: product(int(pid[1:]))
        rows = audit.read_catalog(client, lambda p: self.pack)
        self.assertEqual(len(rows), 12)
        self.assertTrue(all(r['ready'] and r['score'] == 100 for r in rows))
        self.assertEqual(client.get_product.call_count, 12)
        self.assertEqual({c[0] for c in client.method_calls}, {'list_products', 'get_product'})

    def test_three_biggest_gaps_and_truth_rule(self):
        p = product(); p.update(name='Applicants Resume Bundle Pack', covers=[], thumbnail_url=None, tags=[])
        row = audit.audit_product(p, self.pack)
        self.assertEqual(row['score'], 45)
        self.assertEqual(row['gaps'], ['previews', 'cover', 'thumbnail'])
        self.assertFalse(row['checks']['title'])

    def test_missing_evidence_price_and_sample_fail_closed(self):
        p = product(); p.pop('price'); p['description'] = p['description'].replace('https://example.gumroad.com/l/sample','http://example.com/sample')
        row = audit.audit_product(p)
        self.assertFalse(row['checks']['price'])
        self.assertFalse(row['checks']['sample'])
        self.assertFalse(row['checks']['title'])

    def test_video_duplicate_and_dirty_tags_do_not_pass(self):
        p = product(); p['covers'] = [p['covers'][0]]*4 + [dict(url='https://example.com/v.mp4', type='video')]
        p['tags'] = ['download', 'BEST', 'family planning', 'family planning']
        row = audit.audit_product(p, self.pack)
        self.assertFalse(row['checks']['previews']); self.assertFalse(row['checks']['tags'])
        for key in audit.SECTIONS:
            changed = copy.deepcopy(p); changed['description'] = '<p>Something</p>'
            self.assertFalse(audit.audit_product(changed, self.pack)['checks'][key])
