"""V6: the whole story the test runner tells for a mixed run (good, broken, rescued, too slow), line by line."""
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from tools import run_tests_chunked as runner

GOOD = 'Ran 3 tests in 0.1s\n\nOK (skipped=1)\n'
BAD = 'FAIL: test_x (test_b.T.test_x)\nRan 2 tests in 0.1s\n\nFAILED (failures=1)\n'


class Story(unittest.TestCase):
    def play(self, plan, **more):
        """plan: file name -> its outcomes one after another."""
        left = {name: list(outcomes) for name, outcomes in plan.items()}
        lines = []

        def run(cmd, **_kw):
            name = next(n for n in left if any(n in str(part) for part in cmd))
            outcome = left[name].pop(0)
            if outcome == 'slow':
                raise subprocess.TimeoutExpired(cmd, 5, output='half')
            return subprocess.CompletedProcess(cmd, 0 if '\nOK' in outcome else 1, stdout=outcome, stderr='')
        with tempfile.TemporaryDirectory() as folder:
            for name in plan:
                Path(folder, name + '.py').write_text('')
            report = Path(folder, 'report.json')
            code = runner.run_all_chunked(folder, 1, 5, {}, run, lines.append, report=str(report), **more)
            saved = json.loads(report.read_text())
        self.assertFalse(any(left.values()), left)
        text = re.sub(r'\d+\.\d+s', 'Ns', '\n'.join(lines))
        return code, text, saved

    def test_a_good_run(self):
        code, text, saved = self.play({'test_a': [GOOD], 'test_b': [GOOD]})
        self.assertEqual((code, saved['passed'], saved['tests'], saved['flaky']), (0, True, 6, []))
        self.assertIn('[Chunk 1/2] Running 1 modules...\n', text)
        self.assertIn('[Chunk 2/2] OK in Ns (3 tests, 1 skipped)', text)

    def test_broken_rescued_and_slow_files(self):
        code, text, saved = self.play({'test_a': [GOOD], 'test_b': [BAD, GOOD], 'test_c': [BAD, BAD], 'test_d': ['slow']}, retry=True)
        self.assertEqual((code, saved['passed']), (1, False))
        self.assertEqual(saved['flaky'], ['test_x (test_b.T.test_x)'])
        self.assertEqual([c['timed_out'] for c in saved['chunks']], [False, False, False, True])
        self.assertEqual([c['returncode'] == 0 for c in saved['chunks']], [True, True, False, False])
        order = ['[Chunk 2/4] FAILED in Ns (rc=1, timed_out=False, failures=1, errors=0)', '[Chunk 4/4] FAILED in Ns',
                 '[Chunk 2/4] Second run, alone: OK in Ns', '[Chunk 3/4] Second run, alone: FAILED again in Ns', 'FLAKY test_x (test_b.T.test_x)']
        places = [text.index(line) for line in order]
        self.assertEqual(places, sorted(places))
        self.assertNotIn('[Chunk 4/4] Second run', text)
        self.assertTrue(text.rstrip().split('\n')[-1].startswith(('FAIL:', 'ERROR:')))

    def test_a_fail_line_in_a_file_that_says_ok_still_stops_the_run(self):
        code, _text, saved = self.play({'test_a': ['FAIL: test_x (test_a.T.test_x)\n' + GOOD]})
        self.assertEqual((code, saved['passed']), (1, False))


if __name__ == '__main__':
    unittest.main()
