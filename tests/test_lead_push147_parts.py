"""Lead push147, 3 January 2027: one slow part of the robot's day used up the workflow's 300 seconds in every run; now it loses only its own time."""
import signal
import sys
import time
import types
import unittest
from contextlib import redirect_stdout
from io import StringIO
from unittest import mock

import cowork_channel


class SlowPart(unittest.TestCase):
    def play(self, slow, seconds=0.2):
        ran, said = [], StringIO()
        parts = {'part_slow': lambda *_a: slow(ran), 'part_next': lambda *_a: ran.append('next')}
        modules = {name: types.SimpleNamespace(run=run, __spec__=True) for name, run in parts.items()}
        start = time.monotonic()
        with mock.patch.dict(sys.modules, modules), mock.patch.object(cowork_channel, 'PARTS', tuple((name, 'run') for name in parts)), \
                mock.patch.object(cowork_channel, 'PART_SECONDS', seconds), mock.patch('importlib.util.find_spec', lambda _n: True), redirect_stdout(said):
            failed = cowork_channel.robot_day('no.db')
        return ran, failed, said.getvalue(), time.monotonic() - start

    def test_the_next_part_has_its_turn(self):
        ran, failed, said, took = self.play(lambda _ran: time.sleep(30))
        self.assertEqual((ran, failed), (['next'], ['part_slow']))
        self.assertIn('part_slow skipped: TooLong', said)
        self.assertLess(took, 5)

    def test_a_quick_part_is_left_alone(self):
        before = signal.getsignal(signal.SIGALRM)
        ran, failed, said, _took = self.play(lambda ran: ran.append('slow'))
        self.assertEqual((ran, failed, said), (['slow', 'next'], [], ''))
        self.assertEqual(signal.getsignal(signal.SIGALRM), before)
        self.assertEqual(signal.getitimer(signal.ITIMER_REAL)[0], 0)


if __name__ == '__main__':
    unittest.main()
