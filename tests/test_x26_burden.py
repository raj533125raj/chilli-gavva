"""Burden counts canonical work once and stays in the existing evening card."""
import tests.test_x26_setup as x26_setup_tests
from tests.only_own import only_own_tests
from unittest.mock import patch
import owner_setup
import owner_todo


@only_own_tests
class Burden(x26_setup_tests.Setup):
    def test_distinct_setup_and_todo_counts_and_no_zero_line(self):
        row = {'kind': 'upgrade', 'key': '51'}
        with patch('owner_setup.pending', return_value=[{'key': 'bio'}, {'key': 'channel'}]), patch('owner_todo.items', return_value=[row]):
            self.assertEqual(owner_setup.burden_line(self.db), 'Mee pani: 3 steps, ~8 min — /setup')
        with patch('owner_setup.pending', return_value=[]), patch('owner_todo.items', return_value=[]):
            self.assertEqual(owner_setup.burden_line(self.db), '')

    def test_evening_card_contains_burden_within_five_lines(self):
        import datetime as dt
        import message_diet
        now = dt.datetime(2026, 12, 20, 14, tzinfo=dt.timezone.utc)
        expected = owner_setup.burden_line(self.db, now)
        text = message_diet.card('evening', self.db, now)
        self.assertIn(expected, text)
        self.assertLessEqual(len(text.splitlines()), 5)
        self.assertLessEqual(len(text), 3800)
