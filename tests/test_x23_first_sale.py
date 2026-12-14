from unittest import mock
import unittest
import gumroad_autolist as auto
import gumroad_sales
import sales_ledger
from tests import test_x23_sale_sources as fixture


class FirstSaleTests(unittest.TestCase):
    setUp = fixture.SaleSourceTests.setUp
    watch = fixture.SaleSourceTests.watch
    # Reuse the temporary official-API fixture, not live state.
    def test_first_real_sale_once_across_replay_later_sale_and_refund(self):
        self.watch([self.sale])
        self.assertEqual(len(self.messages), 1)
        text = self.messages[0]
        self.assertIn('Modati real sale', text)
        self.assertIn('Sample Record Pack; source: pins', text)
        self.assertEqual(len(text.splitlines()), 5)
        self.assertEqual(text.count('Next:'), 1)
        self.assertIn('honest rating', text)
        self.assertIn('rewards vaddu', text)
        self.watch([self.sale])
        self.watch([dict(self.sale, id='sale-eight', created_at='2026-12-14T13:10:00Z')])
        self.watch([dict(self.sale, refunded=True)])
        self.watch([dict(self.sale, id='sale-nine', created_at='2026-12-14T13:20:00Z')])
        self.assertEqual(sum('Modati real sale' in m for m in self.messages), 1)
        with auto.connect(self.db) as conn:
            self.assertEqual(conn.execute('SELECT sale_id,state FROM first_sale_moment').fetchone(), ('sale-seven', 'delivered'))

    def test_free_test_and_manual_note_do_not_take_real_sale_moment(self):
        sales_ledger.record_sale('7', 'Gumroad', db_path=self.db)
        with mock.patch('aftersale_drafts.on_sale') as callback:
            self.watch([dict(self.sale, id='free', price=0)])
            self.watch([dict(self.sale, id='test', test=True)])
            self.assertFalse(any('Modati real sale' in m for m in self.messages))
            callback.assert_not_called()
            self.watch([self.sale])
            callback.assert_called_once()
        self.assertEqual(sum('Modati real sale' in m for m in self.messages), 1)
        self.assertNotIn('Celebration', sales_ledger.generate_sales_report('week', self.now, self.db))

    def test_ambiguous_transport_reserves_first_moment_without_repeating(self):
        self.client.list_sales.return_value = {'sales': [self.sale]}
        attempted = []
        def uncertain(text):
            attempted.append(text)
            raise OSError('Uncertain response')
        self.assertEqual(gumroad_sales.watch(self.db, self.now, self.client, uncertain), 0)
        self.watch([self.sale])
        self.assertEqual(sum('Modati real sale' in m for m in attempted + self.messages), 1)
        self.assertEqual(len(self.messages), 1)

    def test_existing_notified_real_history_does_not_relabel_next_sale_first(self):
        self.watch([self.sale])
        with auto.connect(self.db) as conn:
            conn.execute('DELETE FROM first_sale_moment')
        self.messages.clear()
        self.watch([dict(self.sale, id='later', created_at='2026-12-14T13:30:00Z')])
        self.assertFalse(any('Modati real sale' in m for m in self.messages))
        with auto.connect(self.db) as conn:
            self.assertEqual(conn.execute('SELECT state FROM first_sale_moment').fetchone()[0], 'historic')

    def test_after_sale_callback_sees_committed_receipt_before_first_notice(self):
        seen = []
        def callback(sid, aid, stamp, db_path, now):
            with auto.connect(db_path) as conn:
                seen.append(conn.execute('SELECT sale_id FROM gumroad_sales WHERE sale_id=?', (sid,)).fetchone()[0])
        with mock.patch('aftersale_drafts.on_sale', side_effect=callback):
            self.watch([self.sale])
        self.assertEqual(seen, ['sale-seven'])
        self.assertIn('Modati real sale', self.messages[0])
