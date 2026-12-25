"""V6-E-1: one line when the robot runs on old code for two runs, one when it is over."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import run_failure as failure

DAY = 1766390400          # 22 Dec 2025 08:00 UTC, 13:30 in India
NIGHT = DAY + 12 * 3600   # 01:30 in India
# Lines as GitHub printed them (runs 2280 and 2281 on 23 Dec: a clock ticked between two calls), and a time limit.
CLOCK = """[Chunk 71/733] FAILED in 14.20s (rc=1, timed_out=False, failures=1, errors=0)
FAIL: {0} (tests.{1}.{2}.{0})
Traceback (most recent call last):
AssertionError: 'Last run: 10:47:56' != 'Last run: 10:47:57'
FAILED (failures=1)
"""


def a_real_test():
    """Any test that exists: names that do not exist are never shown to the owner."""
    return next(name for name in sorted(failure.known_tests()) if name.startswith('test_u6_money.'))


class OldCode(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.state, self.summary = Path(folder.name) / 'state.json', Path(folder.name) / 'failure.txt'
        self.sent = []

    def run_robot(self, mode, now=DAY, answer=True, status='success'):
        def send(text):
            self.sent.append(text)
            return answer
        return failure.old_code_notice(status, self.state, self.summary, send, {'ROBOT_FALLBACK': mode}, now)

    def red(self, output):
        failure.write_summary(self.summary, 'tests', failure.problem(output))

    def test_a_real_log_is_told_once_in_plain_words(self):
        module, group, method = a_real_test().split('.')
        self.red(CLOCK.format(method, module, group))
        for number in range(8):
            self.run_robot('fallback', DAY + number * 1800)
            self.assertEqual(len(self.sent), int(number >= 1))
        self.assertIn(method.removeprefix('test_').replace('_', ' ')[:60], self.sent[0])
        self.assertNotRegex(self.sent[0], r'test_|\.py|_')
        self.assertEqual(self.sent[0].count('Next:'), 1)
        self.assertLessEqual(len(self.sent[0].splitlines()), 5)
        self.summary.unlink()
        for number in range(8, 12):
            self.run_robot('current', DAY + number * 1800)
        self.assertEqual(self.sent[1:], [failure.OLD_CODE_OVER])

    def test_one_run_alone_says_nothing(self):
        self.red('AssertionError: x')
        for mode in ('fallback', 'current', 'fallback', 'current'):
            self.run_robot(mode)
        self.assertEqual(self.sent, [])

    def test_another_failing_test_is_the_same_story(self):
        names = [n for n in sorted(failure.known_tests()) if n.startswith(('test_u6_money.', 'test_run_failure.'))][:4]
        for name in names + names:
            module, group, method = name.split('.')
            self.red(CLOCK.format(method, module, group))
            self.run_robot('fallback')
        self.assertEqual(len(self.sent), 1)

    def test_time_limit_and_unknown_reason(self):
        failure.write_summary(self.summary, 'tests', failure.PENDING)
        self.assertIn('time lo avvaledu', failure.old_code_text(failure.read_summary(self.summary)))
        self.assertIn('check pass avvaledu', failure.old_code_text(''))

    def test_skipped_and_cancelled_runs_change_nothing(self):
        self.red('AssertionError: x')
        self.run_robot('fallback')
        before = self.state.read_text()
        self.run_robot('')
        self.run_robot('current', status='cancelled')
        self.assertEqual((before, self.sent), (self.state.read_text(), []))
        self.run_robot('fallback')
        self.assertEqual(len(self.sent), 1)

    def test_night_waits_for_the_morning(self):
        self.red('AssertionError: x')
        for number in range(4):
            self.run_robot('fallback', NIGHT + number * 1800)
        self.assertEqual(self.sent, [])
        self.run_robot('fallback', DAY + 24 * 3600)
        self.assertEqual(len(self.sent), 1)

    def test_a_dead_telegram_is_tried_three_times_only(self):
        self.red('AssertionError: x')
        for _ in range(9):
            self.run_robot('fallback', answer=False)
        self.assertEqual(len(self.sent), failure.OLD_CODE_TRIES)

    def test_the_other_failure_facts_stay(self):
        self.state.write_text(json.dumps({'consecutive_failures': 3, 'alerted': True, 'run_history': [{'id': '1'}]}))
        self.red('AssertionError: x')
        self.run_robot('fallback')
        failure.save_count(self.state, 4, True)
        doc = json.loads(self.state.read_text())
        self.assertEqual((doc['consecutive_failures'], doc['old_code']['runs'], len(doc['run_history'])), (4, 1, 1))

    def test_a_line_said_after_the_save_reaches_the_next_run(self):
        """The step that counts failures runs after 'Save state': what it writes into the database is lost."""
        flow = (failure.ROOT / '.github' / 'workflows' / 'agent.yml').read_text()
        self.assertLess(flow.index('id: save_state'), flow.index('python3 run_failure.py finish'))
        with mock.patch('message_diet.enqueue', return_value=True) as enqueue:
            failure.owner_send(failure.FIXED, self.state)
            failure.owner_send(failure.FIXED, self.state)
            failure.owner_send(failure.TENGLISH_STARTED, self.state)   # old_code_notice tells that one
            enqueue.reset_mock()
            self.assertEqual(failure.deliver_notes(self.state, 'db', DAY), 1)
            enqueue.assert_called_once_with(failure.FIXED, 'db', DAY)
            self.assertEqual(failure.deliver_notes(self.state, 'db', DAY), 0)

    def test_test_names_are_read_once_and_again_after_a_change(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(failure, 'ROOT', Path(folder)):
            (Path(folder) / 'tests').mkdir()
            one, two = (Path(folder) / 'tests' / name for name in ('test_one.py', 'test_two.py'))
            one.write_text('class A:\n    def test_a(self): pass\n    def helper(self): pass\n')
            two.write_text('class B:\n    def test_b(self): pass\n')
            both = {'test_one.A.test_a', 'test_two.B.test_b'}
            self.assertEqual(failure.known_tests(), both)
            with mock.patch.object(failure.ast, 'parse', side_effect=AssertionError('read again without need')):
                self.assertEqual(failure.known_tests(), both)
            one.write_text('class A:\n    def test_new_name(self): pass\n')
            self.assertEqual(failure.known_tests(), {'test_one.A.test_new_name', 'test_two.B.test_b'})
            one.write_text('class A:\n    def broken(')
            self.assertEqual(failure.known_tests(), {'test_two.B.test_b'})
            two.unlink()
            self.assertEqual(failure.known_tests(), set())


if __name__ == '__main__':
    unittest.main()
