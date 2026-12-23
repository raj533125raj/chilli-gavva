"""S1-M-1: the older-code check itself: it builds last_green's mix, sees a crash, skips clearly, never touches the repo."""
import contextlib
import io
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tools import fallback_mix_check as mix  # noqa: E402
from tools import last_green  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


class FallbackMix(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)

    def test_missing_commit_is_one_clear_skipped_line_and_not_a_failure(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(mix.main(['--revision', '0' * 40]), 0)
            with mock.patch.object(mix, 'older', return_value=''):
                self.assertEqual(mix.main([]), 0)
        self.assertEqual(out.getvalue().count('SKIPPED - the older commit is not available'), 2)
        self.assertNotIn('PASS', out.getvalue())

    def test_a_crash_is_seen_and_the_key_is_never_printed(self):
        (self.home / 'message_diet.py').write_text('import module_older_code_does_not_have\n')
        passed, output = mix.run(self.home, mix.CARD, mix.CARDS[0][1], home=self.home, key='fixture')
        self.assertFalse(passed)
        self.assertIn('ModuleNotFoundError', output)
        passed, output = mix.run(self.home, 'import os; raise SystemExit(os.environ["DB_KEY"])', home=self.home, key='fixture')
        self.assertFalse(passed)
        self.assertNotIn('fixture', output)

    def test_one_crashed_card_fails_the_check_and_the_other_cards_still_run(self):
        seen = []

        def step(folder, code, *args, **kw):
            seen.append(args)
            return args != (mix.CARDS[1][1],), 'boom'
        with mock.patch.object(mix, 'today'), mock.patch.object(mix, 'mix'), mock.patch.object(mix, 'run', step):
            lines = []
            self.assertFalse(mix.check('a' * 40, lines.append))
        self.assertIn('  mix: evening card: CRASH', lines)
        self.assertEqual([a[0] for a in seen if a], [stamp for _name, stamp in mix.CARDS])

    def test_mix_is_older_code_with_todays_infra_and_no_private_state(self):
        with mock.patch.object(last_green, 'archive') as archive:
            mix.mix('a' * 40, self.home)
        self.assertEqual(archive.call_args.args[1:], ('a' * 40, self.home))
        for name in last_green.INFRA:
            self.assertEqual((self.home / name).read_bytes(), (ROOT / name).read_bytes(), name)

    def test_cards_are_morning_evening_and_sunday_in_owner_time(self):
        import datetime as dt
        import notification_hours
        local = [notification_hours.local_now(dt.datetime.fromisoformat(stamp)) for _name, stamp in mix.CARDS]
        self.assertEqual([(t.weekday() == 6, t.hour * 60 + t.minute >= 1170) for t in local],
                         [(False, False), (False, True), (True, False), (True, True)])


if __name__ == '__main__':
    unittest.main()
