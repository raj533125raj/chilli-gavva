import datetime as dt
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

import gumroad_autolist as auto
import gumroad_sales
import sale_sources
import sales_ledger


class SaleSourceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = str(Path(self.tmp.name) / 'robot.db')
        self.now = dt.datetime(2026, 12, 14, 14, tzinfo=dt.timezone.utc)
        self.client = Mock()
        self.messages = []
        with auto.connect(self.db) as conn:
            conn.execute("INSERT INTO gumroad_attempts VALUES(7,1,'2026-12-14','listed','product-seven','https://gumroad.com/l/sample','sheets','Sample Record Pack')")
        self.sale = {'id': 'sale-seven', 'product_id': 'product-seven', 'created_at': '2026-12-14T13:00:00Z',
                     'price': int('4' + '00'), 'currency': 'usd', 'paid': True, 'referrer': 'direct',
                     'utm_source': 'pins', 'utm_campaign': 'sample', 'email': 'name@example.com',
                     'url_params': {'utm_medium': 'social', 'email': 'name@example.com', 'custom': 'private'}}

    def watch(self, rows):
        self.client.list_sales.return_value = {'sales': rows}
        return gumroad_sales.watch(self.db, self.now, self.client, self.messages.append)

    def test_official_fields_private_storage_immutable_ledger_identity_and_no_raw_exports(self):
        self.assertEqual(self.watch([self.sale]), 1)
        self.assertEqual(self.watch([self.sale]), 0)
        self.assertEqual(sale_sources.counts(self.db, self.now), {'pins': 1})
        with auto.connect(self.db) as conn:
            source, evidence = conn.execute('SELECT source,evidence FROM sale_sources').fetchone()
            self.assertEqual(source, 'pins')
            self.assertEqual(json.loads(evidence)['utm_campaign'], 'sample')
            self.assertNotIn('email', evidence)
            self.assertNotIn('custom', evidence)
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM sales').fetchone()[0], 1)
        import export_status
        public = json.dumps(export_status.build_status(self.db))
        self.assertNotIn('utm_campaign', public)
        self.assertNotIn('name@example.com', public)
        self.assertNotIn('referrer', public)

    def test_refunds_and_chargebacks_remove_active_source_counts(self):
        for flag in ('refunded', 'chargedback', 'chargebacked', 'disputed'):
            with self.subTest(flag=flag):
                self.watch([dict(self.sale, **{flag: False})])
                self.watch([dict(self.sale, **{flag: True})])
                self.assertEqual(sale_sources.counts(self.db, self.now), {})

    def test_unknown_direct_aliases_host_boundaries_and_source_field_is_not_invented(self):
        for sale, expected in [({}, 'unknown'), ({'referrer': 'direct'}, 'direct'),
                ({'source': 'pins'}, 'unknown'), ({'utm_source': 'pinterest'}, 'pins'),
                ({'url_params': {'utm_source': 'telegram'}}, 'channel'),
                ({'referrer': 'https://youtube.com/watch?v=sample'}, 'video'),
                ({'referrer': 'https://youtube.com.evil.example/path'}, 'unknown'),
                ({'referrer': 'https://example.com/page?utm_source=community'}, 'community')]:
            with self.subTest(sale=sale): self.assertEqual(sale_sources.source_of(sale), expected)

    def test_missing_fields_preserve_prior_evidence_and_free_or_test_is_not_real(self):
        self.watch([self.sale])
        sparse = {k: self.sale[k] for k in ('id', 'product_id', 'created_at')}
        self.watch([sparse])
        self.assertEqual(sale_sources.counts(self.db, self.now), {'pins': 1})
        self.watch([dict(self.sale, price=0)])
        self.assertEqual(sale_sources.counts(self.db, self.now), {})
        self.assertEqual(sum(r['sales'] for r in gumroad_sales.counts(self.db)), 0)
        self.assertEqual(sum(r['count'] for r in sales_ledger.get_sales('all', self.now, self.db)), 0)
        self.watch([dict(self.sale, test=True)])
        self.assertEqual(sale_sources.counts(self.db, self.now), {})
        self.assertEqual(sum(r['sales'] for r in gumroad_sales.counts(self.db)), 0)

    def test_existing_evening_card_and_reachable_weekly_owner_plugin(self):
        import message_diet
        import telegram_inbox
        self.watch([self.sale])
        with message_diet.connect(self.db) as conn:
            category, text = conn.execute('SELECT category,text FROM message_events').fetchone()
        self.assertEqual(category, message_diet.EVENING_ONLY)
        self.assertIn('Kotha sale ✅ — source: pins', text)
        morning = message_diet.card('morning', self.db, self.now.replace(hour=3))
        evening = message_diet.card('evening', self.db, self.now)
        self.assertNotIn(message_diet.EVENING_ONLY, morning); self.assertNotIn('Owner choice (/todo)', morning)
        self.assertTrue(message_diet.EVENING_ONLY in evening or 'Owner choice (/todo)' in evening)  # CC-BIG-11 E-1 short card wording
        self.assertLessEqual(len(evening.splitlines()), 5)
        self.assertIn('Ekkada nunchi vachharu: pins 1', sales_ledger.generate_sales_report('week', self.now, self.db))
        sent = []
        from unittest.mock import patch
        with patch.object(telegram_inbox, 'send_text', side_effect=lambda *a, **k: sent.append(a[2]) or True):
            handled, response = telegram_inbox.call_plugins('/sales week', 'fixture', int('1234' '5678'), db_path=self.db, now=self.now)
        self.assertTrue(handled)
        self.assertIn('pins 1', '\n'.join(sent) + str(response))

    def test_empty_offline_database_has_no_source_or_notice(self):
        from unittest.mock import patch
        empty = str(Path(self.tmp.name) / 'empty.db')
        with patch.object(auto, 'configured_token', return_value=''):
            self.assertEqual(gumroad_sales.watch(empty, self.now, send=self.messages.append), 0)
        self.assertEqual(self.messages, [])


if __name__ == '__main__':
    unittest.main()
