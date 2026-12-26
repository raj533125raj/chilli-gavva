"""Y2-C-1: the seconds of a robot run are read from GitHub's own times, never guessed."""
import io
import json
from pathlib import Path
import tempfile
import unittest
import urllib.error

from tools import code_run_profile as profile


def step(name, first, last, end='success'):
    return {'name': name, 'conclusion': end, 'started_at': first and f'2026-12-25T10:{first}Z', 'completed_at': last and f'2026-12-25T10:{last}Z'}


def job(last, *steps, name='cycle'):
    return dict(step(name, '00:00', last), steps=list(steps))


class Profile(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name) / 'runs'
        self.asked = []
        self.answers = {
            1: [job('08:00', step('Save state', '01:00', '02:00'), step('Tests', '02:00', '02:30')), job('09:00', name='other')],
            2: [job('03:20', step('Save state', '01:00', '01:20'), step('Tests', '02:00', None), step('Upload', '02:00', '03:00', 'skipped'))],
            3: [job('00:30', step('Skip if the Mac worker is running', '00:00', '00:01'))]}

    def open(self, request, timeout):
        self.asked.append(request.full_url)
        self.assertFalse([name for name in request.headers if name.lower() == 'authorization'])     # public pages only
        if '/jobs' not in request.full_url:
            data = {'workflow_runs': [{'id': n, 'created_at': f'2026-12-25T1{n}:00:00Z'} for n in self.answers]}
        else:
            number = int(request.full_url.split('/runs/')[1].split('/')[0])
            if self.answers[number] is None:
                raise urllib.error.HTTPError(request.full_url, 403, 'limit', {}, None)
            data = {'jobs': self.answers[number]}
        return io.BytesIO(json.dumps(data).encode())

    def test_middle_longest_and_goal(self):
        self.assertEqual(profile.fetch(self.folder, opener=self.open), 0)
        result = profile.summary(profile.read(self.folder))
        self.assertEqual((result['runs'], result['middle'], result['longest'], result['over_goal']), (2, 340, 480, 1))   # the 30 s look is no run
        self.assertEqual(result['steps'], [('Save state', 2, 40, 60), ('Tests', 1, 30, 30)])                            # skipped or unfinished: no time
        self.assertIn('| Save state | 2 | 40 | 60 |', profile.table(result))

    def test_a_run_is_asked_once_and_the_limit_is_said(self):
        self.answers[2] = None
        self.assertEqual(profile.fetch(self.folder, opener=self.open), 1)
        first = len(self.asked)
        self.assertEqual(profile.fetch(self.folder, opener=self.open), 1)
        self.assertEqual(len(self.asked) - first, 2)            # the list and the one that is missing

    def test_no_run_is_no_number(self):
        self.folder.mkdir()
        self.assertIsNone(profile.summary(profile.read(self.folder))['middle'])
        self.assertEqual(profile.main(['--folder', str(self.folder), '--saved']), 1)

    def test_rehearsal_steps(self):
        place = Path(self.folder.parent) / 'r.json'
        place.write_text(json.dumps([{'steps': [{'name': 'A', 'seconds': 2.0}, {'name': 'B', 'outcome': 'skipped'}]}, {'title': 'story'}]))
        self.assertEqual(profile.rehearsal(place), [{'began': '0', 'seconds': 2.0, 'steps': {'A': 2.0}}])


if __name__ == '__main__':
    unittest.main()
