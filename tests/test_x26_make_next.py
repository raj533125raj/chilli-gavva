"""The memo uses stored evidence, not invented traffic, and cannot enqueue builds."""
import datetime as dt
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import guardrails
import make_next
import message_diet
import niche_weights
import scout
import tests.test_x26_setup as x26_setup_tests
from tests.only_own import only_own_tests

NOW = dt.datetime(2027, 1, 3, 14, tzinfo=dt.timezone.utc)


@only_own_tests
class Memo(x26_setup_tests.Setup):
    def test_real_inbox_no_data_three_ideas_and_no_approval_side_effect(self):
        before = guardrails.pending(self.db)
        reply = self.call('/next')['text']
        self.assertIn('no data yet', reply)
        self.assertEqual(sum(line.startswith(('1.', '2.', '3.')) for line in reply.splitlines()), 3)
        self.assertLessEqual(len(reply.splitlines()), 5)
        self.assertEqual(guardrails.pending(self.db), before)
        import tg_next
        self.assertIsNone(tg_next.handle('/next', {'chat_id': '0', 'db_path': self.db}))

    def test_scores_sales_views_sources_and_season_are_real(self):
        with scout.connect(self.db) as conn:
            conn.execute("INSERT INTO scout_ideas(idea,niche,total_score,status) VALUES('Client renewal records workbook','niche_freelancer_trackers',80,'pending')")
        import gumroad_sales
        from marketing import analytics
        with guardrails.connect(self.db) as conn:
            gumroad_sales.schema(conn)
            analytics.schema(conn)
            conn.execute("INSERT INTO gumroad_sales VALUES('saved-sale',1,?,'2027-01-03',1,1,0)", (NOW.isoformat(),))
            conn.execute("INSERT INTO sale_channels VALUES('saved-sale',1,'2027-01-03','pinterest')")
        rows = [dict(id=1, day='2027-01-03', views=40, sales=2),
                dict(id=1, day='2027-01-02', views=30, sales=1)]
        with patch('selltest.stats', return_value=rows) as stats, \
                patch.object(niche_weights, 'niche_of_aid', return_value='niche_freelancer_trackers'):
            result = make_next.recommendations(self.db, NOW)
            target = next(r for r in result if r['idea'] == 'Client renewal records workbook')
            self.assertEqual(target['score'], 28)
            self.assertEqual(target['evidence']['views'], 40)
            self.assertEqual(target['evidence']['sales'], 2)
            self.assertEqual(stats.call_args.kwargs, {'refresh': False})
            self.assertIn('40 views, 2 sales; utm pinterest:1', make_next.text(self.db, NOW))
            with guardrails.connect(self.db) as conn:
                conn.execute("UPDATE gumroad_sales SET active=0")
            self.assertIn('utm ?', make_next.text(self.db, NOW))
            rows[0]['views_unknown'] = True
            self.assertIn('? views, 2 sales', make_next.text(self.db, NOW))

    def test_sunday_card_reaches_next_and_keeps_size(self):
        text = message_diet.card('evening', self.db, NOW)
        self.assertIn('/next', text)
        self.assertLessEqual(len(text), 3800)
        self.assertLessEqual(len(text.splitlines()), 5)
