import contextlib
import datetime as dt
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
import message_diet as diet
import notify


class ThresholdQuiet(unittest.TestCase):
    def test_no_action_note_creates_no_message_event_or_delivery(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = str(Path(tmp)/'robot.db')
            send = Mock()
            for text in ('Nothing to notify (below threshold or not configured).',
                         'Draft #31 below threshold; not built.', 'Idea score below the threshold.',
                         'Trend score below threshold; next run lo chustanu.'):
                self.assertTrue(diet.enqueue(text, db))
                self.assertFalse(diet.dispatch(text, send, db, kind='urgent'))
            send.assert_not_called()
            with diet.connect(db) as conn:
                self.assertEqual(conn.execute('SELECT count(*) FROM message_events').fetchone()[0], 0)
                self.assertEqual(conn.execute('SELECT count(*) FROM message_sends').fetchone()[0], 0)

    def test_alarms_card_counts_and_unrelated_thresholds_are_retained(self):
        for text in ('Disk below threshold', 'Save failed: Draft below threshold',
                     'Draft below threshold; API error', 'Sale vachindi',
                     'Evening card: Draft score below threshold; 2 rejected',
                     'Draft #31 needs owner approval'):
            self.assertFalse(diet.routine_threshold_note(text), text)
        with tempfile.TemporaryDirectory() as tmp:
            db = str(Path(tmp)/'robot.db')
            diet.enqueue('Draft #31 needs owner approval', db)
            with diet.connect(db) as conn:
                self.assertEqual(conn.execute('SELECT count(*) FROM message_events').fetchone()[0], 1)

    def test_cli_no_work_is_silent_and_success_is_reported(self):
        for sent, expected in ((False, ''), (True, 'Notification sent.\n')):
            out = io.StringIO()
            with patch.object(notify, 'check_and_notify', return_value=sent), contextlib.redirect_stdout(out):
                notify.main(['check'])
            self.assertEqual(out.getvalue(), expected)
