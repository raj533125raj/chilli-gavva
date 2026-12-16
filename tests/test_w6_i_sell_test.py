"""W6-I: sell-test decisions use real Gumroad sales (official API) and utm sources; no data says so plainly.

Everything here uses fake API clients and fake Gumroad sales rows. No network, no real token.
"""
import datetime as dt
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest import mock

import guardrails
import gumroad_sales
import sale_sources
import selltest
import selltest_learning as learning
from tests.test_cxx_selltest import choices, NOW


class FakeClient:
    """Stands in for gumroad_api.Client; get_product returns whatever product dict the test sets."""
    def __init__(self, product):
        self.product = product
        self.calls = []

    def get_product(self, product_id):
        self.calls.append(product_id)
        return dict(self.product)


class SellTestRealNumbersTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.products = Path(self.temp.name) / 'products'; self.products.mkdir()
        self.db = str(Path(self.temp.name) / 'owner.db')
        with mock.patch.object(selltest, 'candidates', return_value=choices()):
            selltest.start(self.db, self.products, NOW)
        self.start = selltest.active(self.db)['start_day']
        # Never reach the network or a real token from these tests.
        for target, kwargs in ((gumroad_sales, dict(name='watch', return_value=0)),
                               (sys_mod('gumroad_autolist'), dict(name='configured_token', return_value=''))):
            patcher = mock.patch.object(target, kwargs['name'], return_value=kwargs['return_value'])
            patcher.start(); self.addCleanup(patcher.stop)

    def add_sale(self, sale_id, aid, day, source, real=1, active=1, ledger_id=1):
        with closing(guardrails.connect(self.db)) as conn, conn:
            gumroad_sales.schema(conn)
            conn.execute('INSERT INTO gumroad_sales (sale_id,aid,ts,day,ledger_id,active,notified) VALUES (?,?,?,?,?,?,0)',
                         (sale_id, aid, day + 'T08:00:00+00:00', day, ledger_id, active))
            conn.execute('INSERT INTO sale_sources (sale_id,ledger_id,source,evidence,real,queued) VALUES (?,?,?,?,?,0)',
                         (sale_id, ledger_id, source, '{}', real))

    def learned(self, day=7):
        return {r['id']: r for r in learning.rules(self.db, self.products, NOW + dt.timedelta(days=day - 1))}

    def test_real_sale_with_utm_source_is_winner_even_when_api_views_are_unknown(self):
        self.add_sale('s1', 1, self.start, 'pins')
        row = self.learned()[1]
        self.assertEqual(row['action'], 'winner')
        self.assertEqual(row['sales'], 1)
        self.assertTrue(row['views_unknown'])
        self.assertEqual(row['sources'], {'pins': 1})
        text = learning.text(self.db, self.products, NOW + dt.timedelta(days=6))
        self.assertIn('Views unknown', text)
        self.assertIn('sources pins 1', text)
        self.assertNotIn('entered numbers', text)

    def test_no_sales_no_views_says_no_data_plainly(self):
        row = self.learned()[2]
        self.assertEqual(row['action'], 'unknown')
        self.assertIn('Numbers inka teliyaledu', row['task'])
        self.assertIn('Gumroad sales/views ledu', row['task'])
        self.assertNotEqual(row['action'], 'traffic fix')

    def test_unknown_views_never_become_zero_traffic_fix(self):
        # API product has sales but no views field: views stay unknown, sale still counts.
        self.add_sale('s2', 3, self.start, 'site')
        client = FakeClient({'sales_count': 1})
        with mock.patch('gumroad_autolist.records', return_value={aid: {'aid': aid, 'product_id': 'p%d' % aid} for aid in (1, 2, 3, 4)}):
            selltest.refresh_auto_stats(self.db, NOW + dt.timedelta(days=0), client=client)
        rows = self.learned()
        self.assertEqual(rows[3]['action'], 'winner')
        self.assertNotIn(rows[2]['action'], ('traffic fix',))

    def test_fake_api_zero_views_is_a_real_traffic_fix(self):
        client = FakeClient({'page_views_count': 0, 'sales_count': 0})
        with mock.patch('gumroad_autolist.records', return_value={aid: {'aid': aid, 'product_id': 'p%d' % aid} for aid in (1, 2, 3, 4)}):
            selltest.refresh_auto_stats(self.db, NOW, client=client)
        stats = {(r['id'], r['day']): r for r in selltest.stats(self.db, now=NOW, refresh=False)}
        day = self.start
        self.assertEqual(stats[(2, day)]['views'], 0)
        self.assertFalse(stats[(2, day)].get('views_unknown'))
        with mock.patch.object(selltest, 'refresh_auto_stats', return_value={'status': 'ok'}):
            self.assertEqual(self.learned()[2]['action'], 'traffic fix')

    def test_fake_api_views_count_is_used_when_present(self):
        self.add_sale('s3', 1, self.start, 'pins')
        client = FakeClient({'page_views_count': 120, 'sales_count': 1})
        with mock.patch('gumroad_autolist.records', return_value={aid: {'aid': aid, 'product_id': 'p%d' % aid} for aid in (1, 2, 3, 4)}):
            selltest.refresh_auto_stats(self.db, NOW, client=client)
        with mock.patch.object(selltest, 'refresh_auto_stats', return_value={'status': 'ok'}):
            row = self.learned()[1]
        self.assertEqual(row['views'], 120)
        self.assertFalse(row['views_unknown'])
        self.assertEqual(row['action'], 'winner')
        self.assertIn('pins', ','.join(row['sources']))

    def test_by_pack_counts_only_real_active_sales_inside_the_window(self):
        end = (dt.date.fromisoformat(self.start) + dt.timedelta(days=6)).isoformat()
        after = (dt.date.fromisoformat(self.start) + dt.timedelta(days=7)).isoformat()
        self.add_sale('a', 1, self.start, 'pins')
        self.add_sale('b', 1, end, 'pins')
        self.add_sale('c', 1, self.start, 'site')
        self.add_sale('d', 1, after, 'pins')            # outside window
        self.add_sale('e', 1, self.start, 'pins', real=0)  # test or unpaid
        self.add_sale('f', 1, self.start, 'pins', active=0)  # refunded/inactive
        self.add_sale('g', 2, self.start, 'channel')     # other pack
        counts = sale_sources.by_pack(self.db, 1, self.start, end)
        self.assertEqual(counts, {'pins': 2, 'site': 1})
        self.assertEqual(sale_sources.by_pack(self.db, 1, None, end), {})
        self.assertEqual(sale_sources.by_pack(self.db, None, self.start, end), {})

    def test_no_utm_source_is_reported_as_unknown_not_guessed(self):
        self.add_sale('u', 1, self.start, 'unknown')
        row = self.learned()[1]
        self.assertEqual(row['sources'], {'unknown': 1})
        text = learning.text(self.db, self.products, NOW + dt.timedelta(days=6))
        self.assertIn('sources unknown 1', text)


def sys_mod(name):
    import importlib
    return importlib.import_module(name)


if __name__ == '__main__':
    unittest.main()
