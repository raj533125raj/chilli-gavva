"""T5-G-1: one sale from start to end on a fake store: what the owner hears, what is counted, what is drafted."""
import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path

import aftersale_drafts
import export_status
import guardrails
import gumroad_autolist as auto
import gumroad_sales
import niche_weights
import sale_sources
from gumroad_api import APIError

UTC = dt.timezone.utc
NOW = dt.datetime(2026, 12, 23, 9, tzinfo=UTC)
PRICE = int('13' + '37')


class Store:
    def __init__(self):
        self.sales, self.down = [], False

    def list_sales(self, after=None, page_key=None):
        if self.down:
            raise APIError('API timeout leda network ledu')
        return {'sales': [dict(s) for s in self.sales]}

    def get_product(self, pid):
        return {'id': pid}


class Drill(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db = str(Path(temp.name) / 'robot.db')
        self.store, self.heard = Store(), []
        packs = [(1, 'sheets', 'Monthly Budget Sheet', '[Budget Sheets Agent] Monthly Budget Sheet'),
                 (2, 'resume', 'Resume Kit', '[Planners 2027 Agent] Resume Kit'),
                 (3, 'bundle', 'Budget and Resume Bundle', 'Bundle'), (4, 'free_sample', 'Free sample: Monthly Budget Sheet', 'Free sample')]
        with auto.connect(self.db) as conn:
            for aid, kind, title, draft in packs:
                conn.execute("INSERT INTO approvals(id,kind,title,payload,status) VALUES(?,'public_draft',?,'{}','approved')", (aid, draft))
                conn.execute('INSERT INTO gumroad_attempts VALUES(?,?,?,?,?,?,?,?)',
                             (aid, 1, '2026-12-01', 'listed', f'p{aid}', f'https://gumroad.com/l/p{aid}', kind, title))
            import gumroad_samples
            gumroad_samples.schema(conn)
            conn.execute("INSERT INTO gumroad_samples VALUES('sheets',4,1)")
        auto.put('enabled', True, self.db)
        auto.put('probe', {'ok': True}, self.db)

    def sale(self, sid, aid, when=NOW, source='channel', **more):
        row = dict(id=sid, product_id=f'p{aid}', created_at=when.isoformat(), price=PRICE, currency='usd', paid=True,
                   referrer='direct', url_params={'utm_source': source}, email='buyer@example.com', **more)
        self.store.sales.append(row)
        return row

    def watch(self, now=NOW):
        before = len(self.heard)
        gumroad_sales.watch(self.db, now, self.store, self.heard.append)
        return self.heard[before:]

    def drafts(self, kind):
        with guardrails.connect(self.db) as conn:
            rows = conn.execute('SELECT payload FROM approvals WHERE kind=?', (aftersale_drafts.KIND,)).fetchall()
        return [p for p in (json.loads(r[0]) for r in rows) if p.get('type') == kind]

    def sold(self):
        return {r['id']: r['sales'] for r in gumroad_sales.counts(self.db) if r['sales']}

    def test_first_and_second_sale_bundle_and_sample(self):
        self.sale('s1', 1)
        first = self.watch()
        self.assertEqual(len(first), 1)
        self.assertIn('Modati real sale — Monthly Budget Sheet; source: channel', first[0])
        self.assertLessEqual(len(first[0].splitlines()), 5)
        self.assertEqual(self.watch(), [])                                  # the same sale read twice
        self.sale('s2', 2, source='video')
        self.sale('s3', 3, source='site')
        second = self.watch()
        self.assertEqual(len(second), 2)
        self.assertIn('Resume Kit — source: video', second[0])
        self.assertIn('Budget and Resume Bundle — source: site', second[1])
        self.assertFalse(any('Modati' in t for t in second))
        self.sale('s4', 4, price_note='', source='site')
        self.store.sales[-1]['price'] = 0
        self.assertIn('Free download', self.watch()[0])
        self.assertEqual(self.sold(), {1: 1, 2: 1, 3: 1})
        self.assertEqual(sale_sources.counts(self.db, NOW), {'channel': 1, 'video': 1, 'site': 1})
        self.assertEqual(sorted(d['approval_id'] for d in self.drafts('thank_you')), [1, 2, 3])
        for text in self.heard + [json.dumps(export_status.build_status(self.db))] + [d['body'] for d in self.drafts('thank_you')]:
            for secret in (str(PRICE), '13.37', 'buyer@example.com', chr(36)):
                self.assertNotIn(secret, text)

    def test_buyer_words_use_the_shop_title_never_the_draft_title(self):
        self.sale('s1', 1)
        self.watch()
        body = self.drafts('thank_you')[0]['body']
        self.assertIn('Thank you for buying Monthly Budget Sheet!', body)
        self.assertNotIn('Agent]', body)
        self.assertNotIn('A4 or US Letter', body)                            # a spreadsheet has no paper sizes

    def test_review_reminder_after_seven_days_only_for_a_kept_sale(self):
        self.sale('keep', 1)
        self.sale('back', 2)
        self.watch()
        self.assertEqual(self.drafts('review_request'), [])
        self.store.sales[1]['refunded'] = True
        self.assertEqual(self.watch(NOW + dt.timedelta(days=6)), [])
        self.assertEqual(self.drafts('review_request'), [])
        self.watch(NOW + dt.timedelta(days=8))
        self.watch(NOW + dt.timedelta(days=9))
        self.assertEqual([d['sale_id'] for d in self.drafts('review_request')], ['keep'])

    def test_refund_and_chargeback_leave_the_count(self):
        self.sale('s1', 1)
        self.sale('s2', 2)
        self.watch()
        self.store.sales[0]['refunded'] = True
        self.store.sales[1]['chargedback'] = True
        self.watch()
        self.assertEqual(self.sold(), {})
        self.assertEqual(sale_sources.counts(self.db, NOW), {})
        self.assertEqual(len(self.heard), 2)

    def test_midnight_sale_belongs_to_the_owner_day(self):
        self.sale('late', 1, dt.datetime(2026, 12, 23, 18, 29, 59, tzinfo=UTC))
        self.sale('early', 1, dt.datetime(2026, 12, 23, 18, 30, 0, tzinfo=UTC))
        self.watch(dt.datetime(2026, 12, 23, 18, 31, tzinfo=UTC))
        self.assertEqual({r['day']: r['sales'] for r in gumroad_sales.counts(self.db)}, {'2026-12-23': 1, '2026-12-24': 1})

    def test_store_down_then_back_loses_nothing(self):
        self.sale('s1', 1)
        self.store.down = True
        self.assertFalse(any('Sale vachindi' in t for t in self.watch()))
        self.assertTrue(auto.get('enabled', False, self.db))
        self.store.down = False
        self.assertEqual(sum('Sale vachindi' in t for t in self.watch()), 1)

    def test_niche_weight_goes_up_once(self):
        self.sale('s1', 1)
        self.watch()
        self.assertEqual(niche_weights.update(self.db, NOW).get('niche_budget_sheets'), 1.02)
        self.assertEqual(niche_weights.update(self.db, NOW).get('niche_budget_sheets'), 1.02)

    def test_support_draft_and_discover_line(self):
        import discover_goal
        self.assertIn('inka 3 sales kavali', discover_goal.line(self.db))
        self.sale('s1', 1)
        self.watch()
        self.assertIn('inka 2 sales kavali', discover_goal.line(self.db))
        self.assertTrue(discover_goal.evening_line(self.db))
        discover_goal.mark_reported(self.db)
        self.assertEqual(discover_goal.evening_line(self.db), '')
        aftersale_drafts.support_draft(1, 'The zip does not open', self.db, NOW)
        self.assertIn('Monthly Budget Sheet', self.drafts('support_reply')[0]['body'])


if __name__ == '__main__':
    unittest.main()
