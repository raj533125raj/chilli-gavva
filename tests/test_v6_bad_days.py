"""V6-H-1: the bad-day rehearsal has sixty cases, its fakes fail as they say, and its judge sees every kind of harm."""
import collections
import datetime as dt
from pathlib import Path
import sys
import unittest
from urllib.error import HTTPError
from urllib.request import Request

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools')]
import bad_days  # noqa: E402
import month_rehearsal as month  # noqa: E402

GOOD = {'name': 'Calm Planner', 'published': True}


def world(trouble='down', length='hour', service='telegram'):
    made = bad_days.World()
    made.service, made.trouble, made.length = service, trouble, length
    made.now = month.START + dt.timedelta(days=1, hours=3, minutes=30)
    return made


def send(made):
    return made.open(Request('https://api.telegram.org/bot1:x/sendMessage', data=b'{"text": "Hello"}')).read()


class BadDays(unittest.TestCase):
    def test_sixty_cases(self):
        self.assertEqual(len(set(bad_days.cases())), 60)

    def test_an_hour_and_three_days(self):
        for length, bad_runs in (('hour', 1), ('days', 9)):
            made, met = world(length=length), 0
            for day in range(bad_days.DAYS):
                for hour, minute in bad_days.RUNS:
                    made.now = month.START + dt.timedelta(days=day, hours=hour, minutes=minute)
                    met += made.bad()
            self.assertEqual(met, bad_runs, length)

    def test_each_trouble_does_what_it_says(self):
        for trouble, error, arrived in (('down', OSError, 0), ('slow', TimeoutError, 1), ('limit', HTTPError, 0), ('broken', HTTPError, 0)):
            made = world(trouble)
            with self.assertRaises(error):
                send(made)
            self.assertEqual((len(made.phone), made.hit), (arrived, 1), trouble)
        made = world('half')
        self.assertFalse(send(made).endswith(b'}}'))
        self.assertEqual(len(made.phone), 1)
        self.assertIn(b'<html>', send(world('strange')))
        with self.assertRaises(AssertionError):
            made.open(Request('https://example.org/'))

    def test_a_resting_ai_provider_rests_on_the_rehearsals_clock(self):
        made = world(service='ai')
        clock = bad_days.Clock(made)
        before = clock.time()
        made.now += dt.timedelta(hours=5)
        self.assertEqual(clock.time() - before, 5 * 3600)
        self.assertTrue(callable(clock.monotonic))

    def test_the_judge(self):
        def judge(made, counted=1, crashes=(), service='shop'):
            return ' | '.join(bad_days.judge(f'{service}/down/hour', made, collections.Counter(crashes), made.saves, made.answers, counted, {})['problems'])
        made = world()
        made.hit = 1
        made.api.products = {str(number): dict(GOOD, name=f'Planner {number}') for number in range(3)}
        made.phone = [(made.now, 'Sale vachindi: one')]
        self.assertEqual(judge(made), '')
        self.assertIn('counted 2 times', judge(made, counted=2))
        self.assertIn('crash (1x) shop', judge(made, crashes=['shop: KeyError']))
        self.assertIn('not saved again', judge(made, service='github'))
        self.assertIn('not asked again', judge(made, service='ai'))
        self.assertIn('no pin', judge(made, service='pinterest'))
        made.api.products['9'] = dict(GOOD, name='Planner 1')
        made.phone *= 2
        made.changes = [(made.now, 'PUT', str(number), 'enable', ()) for number in range(3)]
        found = judge(made)
        for part in ('sold twice: Planner 1', 'told 2 times', '3 new listings in one day', 'said twice on one day'):
            self.assertIn(part, found)


if __name__ == '__main__':
    unittest.main()
