"""Thirty fake days through the real message budget, cards and incident state machines."""
import contextlib
import datetime as dt
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import message_diet as diet
import notification_hours as hours
import run_failure


class MonthReplay(unittest.TestCase):
    def test_thirty_days_normal_ai_down_save_failure_red_sunday_and_quiet(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.ExitStack() as stack:
            db = str(Path(tmp)/'robot.db')
            state = Path(tmp)/'failure.json'
            summary = Path(tmp)/'summary.txt'
            start = dt.datetime(2027, 1, 1, tzinfo=dt.timezone.utc)
            current = [start]
            phone = []
            sunday = []
            stack.enter_context(patch('product_builder.PRODUCTS_DIR', str(Path(tmp)/'products')))
            stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
            def transport(text):
                phone.append((current[0], text))
                return True
            def urgent(text):
                return diet.dispatch(text, transport, db, current[0], kind='urgent')
            for day in range(30):
                for hour in (0, 3, 14, 20):
                    current[0] = start+dt.timedelta(days=day, hours=hour)
                    now = current[0]
                    if hour == 0:
                        diet.dispatch('Draft ready '+str(day), transport, db, now)
                        diet.dispatch('Sale vachindi night receipt '+str(day), transport, db, now)
                    if day in (2, 3, 4):
                        diet.dispatch('AI providers down; robot rules tho nadustundi', transport, db, now)
                    if day in (5, 6, 7) and hour == 14:
                        urgent('Save aagindi; paatha code tho nadustundi')
                        urgent('Robot 3 gantalu aagindi; save failed')
                    if day == 8 and hour == 3:
                        urgent('Save malli OK ✅')
                    if day in (12, 13, 14) and hour == 14:
                        run_failure.write_summary(summary, run_failure.STEPS['tests'], 'AssertionError: replay check')
                        for _ in range(2):
                            run_failure.finish('failure', state, summary, send=urgent, env={}, now=now.timestamp())
                    if day == 15 and hour == 3:
                        summary.unlink()
                        run_failure.finish('success', state, summary, send=urgent, env={}, now=now.timestamp())
                    diet.scheduled(transport, db, now)
                    diet.scheduled(transport, db, now)  # same workflow delivered twice
                    if hours.local_now(now).weekday() == 6 and hour == 14:
                        sunday.append(diet.sunday_details(db, now))
            self.assertTrue(sunday)
            self.assertGreaterEqual(len(phone), 60)
            keys = [(hours.local_now(now).date(), text) for now, text in phone]
            self.assertEqual(len(keys), len(set(keys)))
            cards = [text for _, text in phone if text.startswith('Ee roju')]
            self.assertEqual(len(cards), 60)
            self.assertTrue(all(len(text) <= 3800 for text in cards))
            for now, text in phone:
                if hours.quiet(now):
                    self.assertTrue(text.startswith('Sale vachindi'), text)          # Y3: the one message of the night
            self.assertEqual(sum(text == diet.INCIDENT_TEXT for _, text in phone), 1)
            self.assertEqual(sum(text == diet.FIXED_TEXT for _, text in phone), 1)
            self.assertEqual(sum('FAILED' in text for _, text in phone), 1)
            self.assertEqual(sum(text.startswith(run_failure.FIXED.splitlines()[0]) for _, text in phone), 1)
