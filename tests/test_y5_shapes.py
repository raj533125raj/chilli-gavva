"""Y5-G-1: a service that answers in another form stops only its own part, says so, and goes on by itself."""
import datetime as dt
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import guardrails
import safety_shape_trial as trial
import safety_shapes as shapes
import safety_watch

NOW = dt.datetime(2026, 12, 30, 9, tzinfo=dt.timezone.utc)
SALE = {'id': 's', 'product_id': 'p', 'created_at': '2026-12-29T10:00:00Z', 'price': 4, 'currency': 'usd', 'refunded': False}


class Shapes(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db = str(Path(temp.name) / 'robot.db')
        guardrails.connect(self.db).close()

    def day(self, answer, day=0, part='gumroad sales'):
        return shapes.guard(part, answer, self.db, NOW + dt.timedelta(days=day))

    def test_a_field_that_is_not_promised_is_missed_only_after_it_was_there_twice(self):
        gone = {'sales': [{k: v for k, v in SALE.items() if k != 'refunded'}]}
        self.assertEqual(self.day(gone), '')
        self.day({'sales': [SALE]}, 1)
        self.assertEqual(self.day(gone, 1), '')
        self.day({'sales': [SALE]}, 2)
        self.assertIn('refunded gone', self.day(gone, 3))

    def test_one_odd_row_stops_nothing(self):
        self.assertEqual(self.day({'sales': [dict(SALE, price=None)]}), '')
        self.assertEqual(self.day({'sales': [SALE, SALE, dict(SALE, price='4')]}), '')
        self.assertIn('price', self.day({'sales': [dict(SALE, price='4')]}))

    def test_waits_tells_once_and_goes_on(self):
        self.assertEqual(shapes.held('gumroad', self.db, NOW), '')
        self.assertTrue(self.day({'items': []}))
        self.assertTrue(shapes.held('gumroad', self.db, NOW))
        self.assertEqual(shapes.held('pinterest', self.db, NOW), '')
        self.assertEqual(shapes.held('gumroad', self.db, NOW + dt.timedelta(days=4)), '')
        self.assertIn('aapanu', safety_watch.evening_line(self.db))
        safety_watch.mark_reported(self.db)
        self.assertEqual(shapes.evening_line(self.db), '')
        self.assertEqual(self.day({'sales': [SALE]}, 1), '')
        self.assertEqual(shapes.held('gumroad', self.db, NOW), '')
        self.assertIn('malli', shapes.evening_line(self.db))
        shapes.mark_reported(self.db)
        self.assertEqual(shapes.evening_line(self.db), '')

    def test_nothing_private_is_kept(self):
        self.day({'sales': [dict(SALE, email='name@example.com', custom={'secret-word': 'x'})]})
        kept = str(shapes.rows(self.db))
        for word in ('name@example.com', 'secret-word', '2026-12-29'):
            self.assertNotIn(word, kept)

    def test_once_a_day_and_no_answer_is_no_change(self):
        env, asked = {'GUMROAD_ACCESS_TOKEN': 'x', 'GROQ_API_KEY': 'y'}, []

        def ask(address, _headers):
            asked.append(address)
            return None if 'groq' in address else {'products': []} if 'products' in address else {'sales': []}
        for _run in range(4):
            shapes.daily(self.db, NOW, env, ask, most=1)
        self.assertEqual(sum('gumroad' in address for address in asked), 2)
        self.assertEqual(shapes.evening_line(self.db), '')
        self.assertTrue(all(address.startswith('https://') for address, _head in shapes.questions(dict(env, CF_API_TOKEN='a', CF_ACCOUNT_ID='b', TELEGRAM_BOT_TOKEN='c')).values()))

    def test_no_memory_no_file(self):
        missing = str(Path(self.db).parent / 'none.db')
        self.assertEqual(shapes.guard('gumroad sales', {'sales': [SALE]}, missing, NOW), '')
        self.assertFalse(Path(missing).exists())

    def test_changes_that_need_no_patch(self):
        """The rest of the 55 changes needs docs/Y5-HANDOFF-y6.patch: python3 tools/safety_shape_trial.py"""
        patched = 'safety_shapes' in (ROOT / 'gumroad_api.py').read_text()
        for part, name, play, values in trial.CASES:
            if patched or part in ('GitHub repairs', 'Alarm clock', 'AI', 'Gumroad new product'):
                with self.subTest(part=part, change=name), mock.patch('builtins.print'):
                    good, words = play(*values)
                    self.assertTrue(good, words)


if __name__ == '__main__':
    unittest.main()
