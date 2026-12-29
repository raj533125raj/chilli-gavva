"""Y5-B: each failure that happened has a code, a cause and a medicine; the public line can only say words of closed lists."""
import datetime as dt
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import doctor
import red_run_doctor
import run_failure
import safety_book
import safety_codes

NOW = dt.datetime(2026, 12, 29, 12, tzinfo=dt.timezone.utc)
# (step, words that the step really prints, code). The run numbers are in docs/Y5-FAILURES.md.
SEEN = [
    ('tests', 'FAIL: test_a (tests.test_x.Case.test_a)\nAssertionError: 1 != 2\nFAILED (failures=1)', 'test_red'),
    ('tests', 'ERROR: test_chunk_timeout (tests.test_x.TimeoutError)', 'test_limit'),
    ('workflow', '', 'unknown'),
    ('inbox', "Traceback (most recent call last):\nModuleNotFoundError: No module named 'owner_setup'", 'module_missing'),
    ('inbox', "ImportError: cannot import name 'make_next' from 'shop_page'", 'module_missing'),
    ('inbox', 'RuntimeError: Telegram updates could not be read; inbox stopped before replies.', 'telegram_down'),
    ('inbox', 'Problem: Telegram self-check failed cases: 4,17', 'selfcheck'),
    ('save', 'Push refused; checking whether main moved.\nSomeone else saved newer state while this run worked; not overwriting it.', 'save_moved'),
    ('save', 'Push refused; checking whether main moved.\nCould not save state after a retry.', 'save_push'),
    ('save', 'Private pack or secret check failed; refusing unsafe state save.', 'save_pack'),
    ('save', 'Secret guard: BLOCKED - 1 possible secret(s). Values are not shown.', 'save_guard'),
    ('save', 'Backup check: FAIL', 'save_backup'),
    ('save', run_failure.PENDING, 'time_limit'),
    ('save', 'remote: error: GH001: Large files detected.', 'save_push'),
    ('unpack', 'Products snapshot unavailable; refusing an unmatched state save.', 'pack_missing'),
    ('decrypt', 'db_crypt: decrypt failed: the DB_KEY is wrong or the file is damaged.', 'key_wrong'),
    ('decrypt', 'db_crypt: DB_KEY is not set. Nothing was read or written.', 'key_missing'),
    ('cycle', 'sqlite3.OperationalError: database is locked', 'db_locked'),
    ('cycle', 'OSError: [Errno 28] No space left on device', 'disk_full'),
    ('cycle', 'urllib.error.HTTPError: HTTP Error 429: Too Many Requests', 'service_limit'),
    ('cycle', 'urllib.error.URLError: <urlopen error [Errno -3] Temporary failure in name resolution>', 'service_down'),
    ('scheduler', "python3: can't open file '/x/scheduler.py': [Errno 2] No such file or directory", 'file_missing'),
    ('cycle', "Traceback (most recent call last):\nAttributeError: 'NoneType' object has no attribute 'get'", 'code_error'),
]


class Book(unittest.TestCase):
    def test_each_seen_failure_has_its_code(self):
        for step, output, code in SEEN:
            with self.subTest(code=code, output=output[:40]):
                self.assertEqual(safety_book.code_of(step, output), code)

    def test_every_code_has_cause_medicine_wait_and_person(self):
        for code in safety_book.CODES:
            row = safety_book.facts(code)
            self.assertRegex(code, r'^[a-z_]+$')
            self.assertTrue(row['cause'])
            self.assertIn(row['who'], ('lead', 'owner', ''))
            self.assertIn(row['wait'], range(4))
            if code not in ('none', 'unknown'):
                self.assertIn(code, doctor.OWNER_CAUSES)
        self.assertLessEqual({code for _step, _text, code in SEEN}, set(safety_book.CODES))

    def test_machine_steps(self):
        self.assertEqual(safety_book.machine_code('checkout=failure install=skipped'), 'code_load')
        self.assertEqual(safety_book.machine_code('checkout=success install=failure fallback=failure'), 'machine_setup')
        self.assertEqual(safety_book.machine_code('checkout=success'), '')

    def test_the_doctor_itself_never_falls_over_an_error_class(self):
        for problem in (RuntimeError('x'), OSError('x'), KeyError('x'), EOFError('x'), Exception('x'), ConnectionResetError('x'), ZeroDivisionError('x')):
            category, words = doctor.match_playbook(doctor.collect_facts('a', 's', problem, ['x']))
            self.assertIn(category, doctor.PLAYBOOK)
            self.assertTrue(words)
        self.assertEqual(doctor.match_playbook(doctor.collect_facts('a', 's', ConnectionResetError('x'), ['x']))[0], 'timeout')


class PublicLine(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder, self.state, self.db = Path(folder.name), Path(folder.name) / 'robot-failure-state.json', str(Path(folder.name) / 'x.db')

    def fail(self, step, output):
        red_run_doctor.record(self.state, step, output, f'Step: {run_failure.STEPS[step]}\nProblem: {run_failure.problem(output, {})}')

    def test_a_failed_save_names_its_reason_and_nothing_private(self):
        private = 'Budget Planner for Ramya, ramya@example.org, 499'
        self.fail('save', private + '\nCould not save state after a retry.')
        self.state.write_text(json.dumps(dict(json.loads(self.state.read_text()), run_history=[{'id': '1', 'stamp': NOW.timestamp() - 60, 'ok': False, 'fallback': False}])))
        with mock.patch('ready_queue.why_not_listed', return_value='1 pack try fail ayyindi: ' + private), mock.patch('gumroad_autolist.listed_today', return_value=0):
            text = safety_codes.line(self.state, 'failure', self.db, NOW, failed_step='yes')
        self.assertEqual(text, 'Robot codes 2026-12-29: run=failed step=save reason=save_push today=0/1 old_code=0 listing=try_failed listed=0 keys=unknown')
        self.assertNotIn('Ramya', self.state.read_text())

    def test_every_listing_reason_of_the_robot_has_a_code(self):
        import ready_queue
        source = Path(ready_queue.__file__).read_text()
        said = ['robot pause lo undi', '/autolist meeru OFF chesaru', 'Pack #4 Gumroad result robot malli check chestundi', 'Gumroad test OK kaaledu: x', 'Autolist OFF lo undi',
                '1 pack try fail ayyindi: x', 'list step madhyalo aagindi; next run malli chestundi', 'ee roju list step inka run avvaledu', 'Gumroad list chadavaledu; next run',
                'ee roju 2 slots vadesam', '2 packs 2 sarlu fail ayyayi; kotha pack ledu', 'kotha ready pack ledu', *(f'3 packs {words}' for words in ready_queue.BLOCK_WORDS.values())]
        found = []
        for words in said:
            with mock.patch('ready_queue.why_not_listed', return_value=words), mock.patch('gumroad_autolist.listed_today', return_value=0):
                found.append(safety_codes.listing(self.db, NOW)[0])
        self.assertNotIn('other', found)
        self.assertEqual(len(set(found)), len(safety_codes.LISTING))
        self.assertEqual(source.count("        return ") >= 9, True)

    def test_only_closed_words_pass(self):
        good = 'Robot codes 2026-12-29: run=ok step=none reason=none today=4/4 old_code=0 listing=listed listed=2 keys=ok'
        self.assertTrue(safety_codes.valid(good))
        for old, new in (('none ', 'ramya '), ('listing=listed', 'listing=budget'), ('keys=ok', 'keys=ok extra'), ('run=ok', 'run=fine'), ('4/4', '4/4444'), ('listed=2', 'listed=499')):
            self.assertFalse(safety_codes.valid(good.replace(old, new, 1)), new)

    def test_a_machine_failure_and_a_broken_record(self):
        with mock.patch('safety_codes.listing', return_value=('empty', 0)):
            self.assertIn('step=workflow reason=machine_setup', safety_codes.line(self.state, 'failure', self.db, NOW, 'checkout=success install=failure'))
            self.assertIn('step=workflow reason=unknown', safety_codes.line(self.state, 'failure', self.db, NOW))
            self.state.write_text('{"operational_health": {"red_diagnosis": {"step": "save", "code": "Ramya"}}}')
            self.assertIn('step=save reason=unknown', safety_codes.line(self.state, 'failure', self.db, NOW, failed_step='yes'))
            self.assertIn('run=ok step=none reason=none', safety_codes.line(self.state, 'success', self.db, NOW))

    def test_the_program_prints_one_notice(self):
        with mock.patch('builtins.print') as said, mock.patch('safety_codes.listing', return_value=('empty', 0)):
            safety_codes.main({'RUNNER_TEMP': str(self.folder), 'RUN_STATUS': 'success', 'ROBOT_RAN': 'true'})
        self.assertRegex(said.call_args[0][0], r'^::notice title=Robot codes::Robot codes \d{4}')

    def test_doctor_tells_the_last_failed_run_in_the_owners_words(self):
        self.fail('save', 'Could not save state after a retry.')
        with mock.patch('runtime_health.state_path', return_value=self.state):
            self.assertIn('Chivari fail: save step lo GitHub save teesukoledu; tarvata run baagane nadichindi. (code save_push)', doctor.format_last_cases(db_path=self.db))
            run_failure.save_count(self.state, 1)
            self.assertIn('inko 2 run chustanu', doctor.last_failed_run(self.db))
            self.state.write_text('{}')
            self.assertEqual(doctor.last_failed_run(self.db), '')


if __name__ == '__main__':
    unittest.main()
