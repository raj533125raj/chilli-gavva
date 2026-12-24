"""V6-J-1: the size forecast counts every save, keeps the rules written by hand and never fetches."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import room  # noqa: E402

ROWS = [('2027-01-01', 10, 1_000_000, 100_000_000), ('2027-01-02', 10, None, None), ('2027-01-03', 10, 3_000_000, 104_000_000)]


class Room(unittest.TestCase):
    def test_forecast(self):
        view = room.forecast(ROWS, 10)
        self.assertEqual(view['history_now'], 10 * 1_000_000 + 10 * 2_000_000 + 10 * 3_000_000)
        self.assertEqual(view['per_day'], {'database': 1_000_000, 'packs': 2_000_000})
        self.assertEqual(view['later'], {'database': 13_000_000, 'packs': 124_000_000})
        self.assertEqual(view['history_later'], 60_000_000 + 10 * sum(3_000_000 + 1_000_000 * day for day in range(1, 11)))

    def test_nothing_known_is_no_growth(self):
        self.assertEqual(room.growth([('2027-01-01', None), ('2027-01-02', 5)]), 0.0)

    def test_rules_stay_and_git_never_fetches(self):
        with tempfile.TemporaryDirectory() as folder:
            page = Path(folder) / 'room.md'
            page.write_text('old numbers\n\n## Rules\n\n1. Keep this.\n')
            with mock.patch.object(room, 'history', return_value=ROWS), mock.patch.object(room, 'groups', return_value={'docs': [5_000_000, 3]}), mock.patch('builtins.print'):
                self.assertEqual(room.main(['--table', str(page)]), 0)
            text = page.read_text()
        self.assertIn('1. Keep this.', text)
        self.assertNotIn('old numbers', text)
        self.assertIn('| Files in git: docs (3) | 5.0 MB |', text)
        with mock.patch.object(room.subprocess, 'run') as run:
            run.return_value.returncode, run.return_value.stdout = 128, 'x'
            self.assertEqual(room.git(Path('.'), 'show', 'x'), '')
        self.assertEqual(run.call_args.kwargs['env']['GIT_NO_LAZY_FETCH'], '1')


if __name__ == '__main__':
    unittest.main()
