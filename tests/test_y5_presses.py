"""Y5-A-2: a press of the owner survives a run that could not save; it is encrypted, tried again twice and never blocks the inbox."""
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest import mock

import run_failure
import safety_presses

BOT = 'made-up-bot'
NOW = 1_800_000_000


def press(uid, words='r:7'):
    return {'update_id': uid, 'callback_query': {'data': words}}


@unittest.skipUnless(shutil.which('openssl'), 'openssl is not installed')
class Presses(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / 'robot-failure-state.json'
        patch = mock.patch.dict(os.environ, {'RUNNER_TEMP': folder.name})
        patch.start()
        self.addCleanup(patch.stop)

    def before(self, updates, offset, now=NOW, bot=BOT):
        rows, lost = safety_presses.before(updates, bot, offset, now)
        return [row['update_id'] for row in rows], lost

    def test_saved_presses_are_not_repeated_and_unsaved_ones_are(self):
        self.assertEqual(self.before([press(5), press(6)], 5), ([5, 6], 0))
        self.assertEqual(self.before([press(7)], 7), ([7], 0))
        self.assertEqual(self.before([], 7, NOW + 1800), ([7], 0))

    def test_twice_and_then_the_owner_is_asked_once(self):
        self.before([press(5)], 5)
        self.assertEqual([self.before([], 5, NOW + n) for n in range(1, 5)], [([5], 0), ([5], 0), ([], 1), ([], 0)])

    def test_after_three_days_it_is_too_old(self):
        self.before([press(5)], 5)
        self.assertEqual(self.before([], 5, NOW + safety_presses.KEEP + 1), ([], 1))

    def test_an_update_telegram_still_has_is_handled_once(self):
        self.before([press(5)], 5)
        self.assertEqual(self.before([press(5), press(6)], 5), ([5, 6], 0))

    def test_nothing_readable_is_kept(self):
        self.before([{'update_id': 5, 'message': {'text': 'my private words'}}], 5)
        text = self.path.read_text()
        self.assertNotIn('private', text)
        self.assertNotIn(BOT, text)
        self.assertEqual(self.before([], 5, bot='another-bot'), ([], 0))

    def test_a_changed_record_is_not_believed(self):
        self.before([press(5)], 5)
        state = json.loads(self.path.read_text())
        for text in ('x', 5, ['a'], state['held_updates'][:-9] + 'AAAAAAAA=', '0' * 64 + state['held_updates'][64:]):
            self.path.write_text(json.dumps({'held_updates': text}))
            self.assertEqual(self.before([], 5), ([], 0))

    def test_the_count_of_failures_keeps_it_and_the_rest_of_the_record_stays(self):
        run_failure.write_state(self.path, {'run_history': [1]})
        self.before([press(5)], 5)
        run_failure.save_count(self.path, 2)
        self.assertEqual(json.loads(self.path.read_text())['run_history'], [1])
        self.assertEqual(self.before([], 5), ([5], 0))

    def test_a_reply_that_arrived_is_not_said_again_but_a_new_press_gets_its_answer(self):
        self.before([press(5)], 5)
        safety_presses.handling(5, BOT)
        self.assertFalse(safety_presses.already_said('Rejected: #7'))
        safety_presses.note_said('Rejected: #7')
        self.before([press(6)], 5)
        safety_presses.handling(5, BOT)
        self.assertTrue(safety_presses.already_said('Rejected: #7'))
        self.assertFalse(safety_presses.already_said('Rejected: #8'))
        safety_presses.handling(6, BOT)
        self.assertFalse(safety_presses.already_said('Rejected: #7'))
        safety_presses.handling(None)
        self.assertFalse(safety_presses.already_said('Rejected: #7'))
        self.assertNotIn('Rejected', self.path.read_text())

    def test_a_quiet_run_writes_nothing(self):
        self.assertEqual(self.before([], 5), ([], 0))
        self.assertFalse(self.path.exists())

    def test_without_runner_or_openssl_all_is_as_before(self):
        with mock.patch.dict(os.environ, {'RUNNER_TEMP': ''}):
            self.assertEqual(self.before([press(5)], 5), ([5], 0))
        with mock.patch('safety_presses.subprocess.run', side_effect=FileNotFoundError):
            self.assertEqual(self.before([press(5)], 5), ([5], 0))
        self.assertFalse(self.path.exists())


if __name__ == '__main__':
    unittest.main()
