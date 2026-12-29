"""Y5-F-4: the robot sees when its alarm clock is silent, says it once; it counts the rings of a day."""
import datetime as dt
import json
from pathlib import Path
import tempfile
import unittest

import safety_clock as clock

NOW = dt.datetime(2027, 1, 10, 12, tzinfo=dt.timezone.utc)


class Clock(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.db = str(self.folder / 'agent_data.db')

    def run_by(self, reason, hours_ago, event='workflow_dispatch'):
        path = self.folder / 'event.json'
        path.write_text(json.dumps({'inputs': {'reason': reason}}))
        return clock.note(self.db, NOW - dt.timedelta(hours=hours_ago), {'GITHUB_EVENT_NAME': event, 'GITHUB_EVENT_PATH': str(path)})

    def test_who_started(self):
        self.assertEqual([self.run_by(reason, 1) for reason in ('alarm', 'doorbell', 'watchdog', 'manual')], ['alarm', 'doorbell', 'watchdog', 'person'])
        self.assertEqual(self.run_by('', 1, 'schedule'), 'timer')
        self.assertEqual((self.run_by('alarm', 1, 'push'), clock.who({})), ('', ''))

    def test_a_good_day(self):
        self.assertIsNone(clock.day(self.db, NOW))
        for half in range(52):
            self.run_by('alarm', half / 2)
        self.assertEqual(clock.day(self.db, NOW), ('clock 49 sarlu / 24 h', True))
        self.assertEqual(clock.evening_line(self.db, NOW), '')

    def test_a_silent_clock_is_told_once_a_week_and_its_return_once(self):
        self.run_by('alarm', 30)
        for hours in (27, 20, 12, 3):
            self.run_by('', hours, 'schedule')
        self.assertFalse(clock.day(self.db, NOW)[1])
        self.assertIn('Alarm clock 6 gantalu', clock.evening_line(self.db, NOW))
        clock.mark_reported(self.db, NOW)
        later = NOW + dt.timedelta(days=1)
        self.assertEqual(clock.evening_line(self.db, later), '')
        self.run_by('', -7 * 24, 'schedule')
        self.assertIn('Cloudflare', clock.evening_line(self.db, NOW + dt.timedelta(days=7, hours=1)))
        self.run_by('alarm', -7 * 24 - 2)
        back = NOW + dt.timedelta(days=7, hours=2)
        self.assertEqual(clock.evening_line(self.db, back), clock.WORDS['back'])
        clock.mark_reported(self.db, back)
        self.assertEqual(clock.evening_line(self.db, back), '')

    def test_a_robot_that_stood_still_does_not_blame_the_clock(self):
        self.run_by('alarm', 10)
        self.assertFalse(clock.silent(self.db, NOW))
        self.assertIsNone(clock.silent(str(self.folder / 'none.db'), NOW))


if __name__ == '__main__':
    unittest.main()
