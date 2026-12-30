"""Y2-E-1: the nightly diary, the shaky list, and the one day that a shaky file may hold new code back."""
import contextlib
import io
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

import code_watch
from tools import ci_shares, ci_test_plan, test_diary
from tools.ci_fast_suite import FAST_MODULES

HEAD, DAY = 'a' * 40, 24 * 3600


def report(red=(), chance=(), seconds=10.0, files=('test_a', 'test_b')):
    rows = []
    for name in files:
        row = {'modules': ['tests.' + name], 'seconds': seconds, 'returncode': int(name in red), 'timed_out': False}
        if name in chance:
            row['flaky'] = [f'test_one (tests.{name}.Group.test_one)']
        rows.append(row)
    return {'passed': not red, 'tests': 20, 'chunks': rows}


def nights(*rows, start=datetime(2026, 12, 1).date()):
    diary = {'form': 1, 'nights': []}
    for number, row in enumerate(rows):
        test_diary.add(diary, test_diary.one_night(row, (start + timedelta(days=number)).isoformat(), HEAD))
    return diary


class Diary(unittest.TestCase):
    def test_a_night_says_who_failed_and_who_passed_alone(self):
        row = test_diary.one_night(report(red=['test_b'], chance=['test_a']), '2026-12-26', HEAD)
        self.assertEqual((row['red'], list(row['chance']), row['passed'], row['files']), (['tests.test_b'], ['tests.test_a'], False, 2))

    def test_parts_of_one_file_are_one_file(self):
        row = test_diary.one_night({'passed': True, 'tests': 2, 'chunks': [
            {'modules': ['tests.test_a.One'], 'seconds': 6, 'returncode': 0}, {'modules': ['tests.test_a.Two'], 'seconds': 7, 'returncode': 0},
            {'modules': ['tests.test_b', 'tests.test_c'], 'seconds': 20, 'returncode': 0, 'flaky': ['tests.test_c']}]}, '2026-12-26', HEAD)
        self.assertEqual(row['seconds'], {'tests.test_a': 13.0, 'tests.test_b': 10.0, 'tests.test_c': 10.0})
        self.assertEqual(list(row['chance']), ['tests.test_c'])

    def test_the_list_empties_after_fourteen_clean_nights_and_never_holds_a_guard(self):
        self.assertEqual(test_diary.shaky(nights(report(chance=['test_a']), *[report()] * 13)), {'tests.test_a': '2026-12-01'})
        self.assertEqual(test_diary.shaky(nights(report(chance=['test_a']), *[report()] * 14)), {})
        guard = sorted(FAST_MODULES)[0].split('.')[-1]
        self.assertEqual(test_diary.shaky(nights(report(chance=[guard], files=(guard,)))), {})

    def test_the_same_night_again_keeps_the_chance_failure(self):
        diary = nights(report(chance=['test_a']))
        test_diary.add(diary, test_diary.one_night(report(), '2026-12-01', HEAD))
        self.assertEqual(len(diary['nights']), 1)
        self.assertIn('tests.test_a', test_diary.shaky(diary))

    def test_only_sixty_nights_are_kept_and_a_slower_file_is_named(self):
        diary = nights(*[report()] * 70, report(seconds=95))
        self.assertEqual(len(diary['nights']), 60)
        self.assertEqual(test_diary.slower(diary)[0], ('tests.test_a', 10.0, 95.0))
        self.assertIn('usually 10 s, this night 95 s', test_diary.page(diary))

    def test_the_command_writes_the_file_and_a_night_without_report_changes_nothing(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.dict('os.environ', {'GITHUB_STEP_SUMMARY': folder + '/page.md'}):
            diary, words = Path(folder, 'robot-night/diary.json'), Path(folder, 'report.json')
            words.write_text(json.dumps(report(chance=['test_a'])))
            call = ['night', '--diary', str(diary), '--night', '2026-12-26', '--sha', HEAD, '--report']
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(test_diary.main(call + [str(words)]), 0)
                before = diary.read_text()
                self.assertEqual(test_diary.main(call + [folder + '/nothing.json']), 0)
            self.assertEqual(diary.read_text(), before)
            self.assertIn('tests.test_a (last: 2026-12-26)', Path(folder, 'page.md').read_text())
            diary.write_text('{broken')
            self.assertEqual(test_diary.read(diary)['nights'], [])


class OneDay(unittest.TestCase):
    def answer(self, *red, known=('tests.test_a',), late=False):
        parts = ['test:tests.test_a', 'test:tests.test_b', 'clock:x|tests.test_a']
        rows = {part: {'part': part, 'ok': part not in red, 'failed': [], 'timed_out': late, 'seconds': 1, 'tests': 1} for part in parts}
        return ci_shares.join(parts, rows, {}, known)

    def test_only_files_of_the_list_make_a_known_answer(self):
        self.assertEqual([self.answer('test:tests.test_a')[key] for key in ('result', 'known')], ['red', True])
        self.assertFalse(self.answer('test:tests.test_b')['known'])
        self.assertFalse(self.answer('test:tests.test_a', 'test:tests.test_b')['known'])
        self.assertFalse(self.answer('clock:x|tests.test_a')['known'])
        self.assertFalse(self.answer('test:tests.test_a', late=True)['known'])
        self.assertFalse(self.answer('test:tests.test_a', known=())['known'])
        self.assertEqual([self.answer()[key] for key in ('result', 'known')], ['green', False])

    def test_a_known_answer_holds_new_code_back_for_one_day_a_real_one_for_ever(self):
        now = 1_800_000_000
        def says(at, known=True):
            answer = {'form': 1, 'sha': HEAD, 'result': 'red', 'failed': ['FAIL: test_one (tests.test_a.One.test_one)'], 'at': at, 'known': known}
            with mock.patch.object(ci_test_plan, 'covers', return_value=True):
                return ci_test_plan.decide('.', HEAD, answer, '', {}, now)[0]
        self.assertEqual(says(now - DAY + 60), 'red')
        self.assertEqual(says(now - DAY), 'fast')
        for at, known in ((now - 9 * DAY, False), (now - 9 * DAY, 'yes'), (None, True), (0, True), (True, True), ('1', True), (now + 99, True)):
            self.assertEqual(says(at, known), 'red', (at, known))


class Gate(unittest.TestCase):
    def test_c4_counts_the_nights_of_the_diary(self):
        now = datetime(2026, 12, 15, 3, tzinfo=timezone.utc)
        with tempfile.TemporaryDirectory() as folder:
            db, path = folder + '/x.db', Path(folder, 'robot-night/diary.json')
            path.parent.mkdir()
            path.write_text(json.dumps(nights(report(chance=['test_a']), *[report()] * 14)))
            for _again in range(2):
                code_watch.run(db, now, folder)
            self.assertEqual([row for row in code_watch.gates(db, now) if row['id'] == 'C4'], [{'id': 'C4', 'now': '14 rojulu 0', 'ok': True}])
            path.write_text(json.dumps(nights(*[report()] * 14, report(chance=['test_a']))))
            code_watch.run(db, now, folder)
            self.assertFalse([row for row in code_watch.gates(db, now) if row['id'] == 'C4'][0]['ok'])
            path.write_text('{"nights": [{"night": "never"}, 5]}')
            code_watch.run(db, now, folder)


if __name__ == '__main__':
    unittest.main()
