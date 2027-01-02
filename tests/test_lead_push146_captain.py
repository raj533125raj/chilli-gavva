"""Lead push146, 2 January 2027: every robot run was cut after 300 seconds (exit 124) because the same long marketing job started again each time."""
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest import mock

import gumroad_autolist as auto
from marketing import captain, runners, team


class Cut(BaseException):
    """What the time limit of the workflow does to the program."""


class CutJob(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db = str(Path(folder.name) / 'agent.db')
        self.ran = []
        for cube in ('short_video', 'pinterest'):
            team.add_job('2027-01-02', cube, 7, 'make', self.db)
        for patch in (mock.patch.object(captain, 'plan_day', lambda *_a: team.jobs('2027-01-02', self.db)),
                      mock.patch.object(captain, 'allowed', lambda _db: True), mock.patch.object(team, 'is_on', lambda *_a: True),
                      mock.patch.object(captain, 'is_sunday', lambda _now: False),
                      mock.patch.dict(runners.RUNNERS, {'short_video': {'run': self.video}, 'pinterest': {'run': lambda *_a: self.ran.append('pinterest') or ('done', '')}})):
            patch.start()
            self.addCleanup(patch.stop)

    def video(self, *_a):
        self.ran.append('short_video')
        raise Cut

    def day(self):
        said = StringIO()
        with redirect_stdout(said):
            try:
                captain.run_day(self.db, ctx={})
            except Cut:
                pass
        return said.getvalue()

    def test_a_job_that_was_cut_does_not_cut_the_next_run_too(self):
        first = [j['cube'] for j in team.jobs('2027-01-02', self.db)][0]
        for _ in range(3):
            self.day()
        self.assertEqual(self.ran.count('short_video'), 1)
        self.assertEqual(self.ran.count('pinterest'), 1)
        states = {j['cube']: j['state'] for j in team.jobs('2027-01-02', self.db)}
        self.assertEqual(states, {'short_video': 'failed', 'pinterest': 'done'}, first)
        self.assertIsNone(auto.get(captain.RUNNING, 'x', self.db))

    def test_the_log_names_the_job(self):
        self.assertIn('Marketing job: short_video make #7', self.day() + self.day())


if __name__ == '__main__':
    unittest.main()
