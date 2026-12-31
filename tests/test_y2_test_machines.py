"""New code is tested on twelve machines; the robot reads one answer and is never silent while they work."""
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest import mock

import cycle_safety
import run_failure
from tools import ci_parity, ci_test_plan as plan, ci_shares as shares, last_green, workflow_rehearsal

ROOT = Path(__file__).resolve().parents[1]
NOW = 1_800_000_000
TOKEN = {'GITHUB_TOKEN': 'x', 'GITHUB_REPOSITORY': 'rehearsal/robot'}


class Split(unittest.TestCase):
    TIMES = {'tests.test_a': 100.0, 'tests.test_b.One': 30.0, 'rehearsal:sell': 20.0}

    def test_every_part_is_played_exactly_once_and_the_shares_are_even(self):
        parts = shares.everything(ROOT)
        self.assertEqual(len(parts), len(set(parts)))
        files = {name.split('.')[1] for part in parts if part.startswith('test:') for name in part[5:].split(',')}
        self.assertEqual(files, {path.stem for path in (ROOT / 'tests').glob('test_*.py')})
        self.assertEqual({part.split('|')[0][6:] for part in parts if part.startswith('clock:')}, set(ci_parity.CLOCKS))
        self.assertEqual([part[10:] for part in parts if part.startswith('rehearsal:')], [row[0] for row in ci_parity.REHEARSALS])
        times = shares.measured()
        weight = shares.weigh(parts, times)
        found = shares.split(parts, 12, times)
        self.assertEqual(sorted(sum(found, [])), sorted(parts))
        self.assertEqual(found, shares.split(list(reversed(parts)), 12, times))     # every machine finds the same split
        work = [sum(weight[part] for part in one) for one in found]
        self.assertLess(max(work) - min(work), max(60, max(weight.values())))

    def test_the_long_rehearsal_is_cut_but_complete(self):
        """One machine needed 28 minutes for it, the others 6 to 18 (first run on GitHub, 31 Dec 2026)."""
        played = [row[3][-1] for row in ci_parity.REHEARSALS if row[3][0] == 'tools/workflow_rehearsal.py']
        self.assertEqual(sorted(played), ['days', 'go', 'timeout', 'wait'])
        times = shares.measured()
        for row in ci_parity.REHEARSALS:
            self.assertIn('rehearsal:' + row[0], times)     # an unmeasured one counts as a minute and overloads its machine

    def test_weights(self):
        weight = shares.weigh(['test:tests.test_a', 'test:tests.test_b.One', 'test:tests.test_new', 'clock:m|tests.test_b',
                               'rehearsal:sell'], self.TIMES)
        self.assertEqual(list(weight.values()), [100, 30, shares.UNKNOWN, 30, 80])
        halves = shares.weigh(['test:tests.test_a.One', 'test:tests.test_a.Two'], self.TIMES)
        self.assertEqual(set(halves.values()), {50})

    def test_a_wrong_share_is_refused(self):
        for text in ('0/12', '13/12', '3', '', '1/0', 'a/b'):
            with self.assertRaises(ValueError):
                shares.share(text, ROOT, {})


class Join(unittest.TestCase):
    PARTS = ['test:tests.test_a', 'test:tests.test_b', 'rehearsal:sell']

    def row(self, part, ok=True, names=(), late=False):
        return {'part': part, 'ok': ok, 'seconds': 2.0, 'tests': 3, 'timed_out': late, 'failed': list(names)}

    def rows(self, **changed):
        rows = {part: self.row(part) for part in self.PARTS}
        rows.update({row['part']: row for row in changed.values()})
        return rows

    def test_only_a_complete_list_is_green(self):
        self.assertEqual(shares.join(self.PARTS, self.rows())['result'], 'green')
        rows = self.rows()
        del rows['rehearsal:sell']
        found = shares.join(self.PARTS, rows)
        self.assertEqual((found['result'], found['missing']), ('unknown', ['rehearsal:sell']))
        self.assertEqual(shares.join(self.PARTS, {})['result'], 'unknown')

    def test_red_once_and_alone_again(self):
        red = self.row('test:tests.test_b', False, ['FAIL: test_x (tests.test_b.B)'])
        rows = self.rows(red=red)
        self.assertEqual(shares.reds(rows), ['test:tests.test_b'])
        self.assertEqual(shares.join(self.PARTS, rows)['result'], 'red')
        self.assertEqual(shares.join(self.PARTS, rows, {'test:tests.test_b': red})['failed'], red['failed'])
        found = shares.join(self.PARTS, rows, {'test:tests.test_b': self.row('test:tests.test_b')})
        self.assertEqual((found['result'], found['shaky']), ('green', red['failed']))

    def test_many_reds_or_a_time_limit_are_real(self):
        rows = {f'test:tests.test_{n}': self.row(f'test:tests.test_{n}', False) for n in range(4)}
        self.assertEqual(shares.reds(rows), [])
        self.assertEqual(shares.reds(self.rows(x=self.row('test:tests.test_a', False, late=True))), [])
        self.assertEqual(shares.join(['rehearsal:sell'], {'rehearsal:sell': self.row('rehearsal:sell', False)})['failed'], ['ERROR: rehearsal:sell'])

    def test_a_file_without_a_single_test_is_red(self):
        result = {'returncode': 0, 'timed_out': False, 'elapsed': 1, 'parsed': {'run': 0, 'failures': 0, 'errors': 0, 'skipped': 0, 'failing_tests': []}}
        self.assertFalse(shares._row('test:x', result)['ok'])

    def test_the_commands_of_the_workflow(self):
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            parts = self.PARTS
            shares.write(temp / 'a/share-1.json', {'rows': [self.row(parts[0]), self.row(parts[1], False, ['FAIL: test_x (tests.test_b.B)'])]})
            shares.write(temp / 'a/share-2.json', {'rows': [self.row(parts[2])]})
            (temp / 'a/share-3.json').write_text('{"rows": [')
            output, page = temp / 'output', temp / 'page'
            base = ['--answers', str(temp / 'a'), '--shares', '2']
            with mock.patch.dict(os.environ, {'GITHUB_OUTPUT': str(output), 'GITHUB_STEP_SUMMARY': str(page)}), \
                    mock.patch.object(shares, 'everything', return_value=parts), mock.patch('builtins.print'), \
                    mock.patch.object(shares.time, 'time', return_value=NOW):
                shares.main(['reds', *base, '--out', str(temp / 'red.json')])
                self.assertEqual(json.loads((temp / 'red.json').read_text()), [parts[1]])
                join = ['join', *base, '--sha', 'a' * 40, '--since', str(NOW - 660), '--out', str(temp / 'answer.json')]
                shares.main(join)
                answer = plan.read_answer(temp / 'answer.json')
                self.assertEqual((answer['result'], answer['minutes'], answer['failed']), ('red', 11.0, ['FAIL: test_x (tests.test_b.B)']))
                shares.write(temp / 'a/again.json', {'rows': [self.row(parts[1])]})
                shares.main(join)
                self.assertEqual(plan.read_answer(temp / 'answer.json')['result'], 'green')
                (temp / 'answer.json').unlink()
                (temp / 'a/share-2.json').unlink()
                shares.main(join)
                self.assertFalse((temp / 'answer.json').exists())           # a machine never answered: no answer at all
                with self.assertRaises(ValueError):
                    shares.main([*join[:5], '--sha', 'HEAD', '--out', 'x'])
            self.assertEqual(output.read_text().split(), ['again=yes', 'result=red', 'result=green', 'result=unknown'])
            self.assertIn('tests.test_b', page.read_text())


class Robot(unittest.TestCase):
    """The four ways, with a real repository."""
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.repo = Path(folder.name) / 'repo'
        self.repo.mkdir()
        self.git('init', '-q')
        self.git('config', 'user.name', 'Test')
        self.git('config', 'user.email', 'name@example.com')
        self.green = self.commit('app.py', 'good')
        self.new = self.commit('app.py', 'new')
        self.safety = {}

    def git(self, *args):
        return subprocess.check_output(['git', *args], cwd=self.repo, text=True).strip()

    def commit(self, name, text):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        self.git('add', name)
        self.git('commit', '-qm', 'x')
        return self.git('rev-parse', 'HEAD')

    def answer(self, sha, result='green', failed=()):
        return {'form': 1, 'sha': sha, 'result': result, 'failed': list(failed)}

    def decide(self, answer=None, now=NOW, green=None, env=None, opener=None):
        return plan.decide(self.repo, self.git('rev-parse', 'HEAD'), answer or {}, self.green if green is None else green, self.safety, now,
                           env or {}, opener)

    def test_waiting_then_green_also_after_the_robots_own_saves(self):
        self.assertEqual(self.decide(), ('waiting', []))
        self.commit('agent_data.db.enc', 'saved')
        self.commit('docs/a.md', 'note')
        self.assertEqual(self.decide(now=NOW + 1800), ('waiting', []))
        self.assertEqual(self.safety['waiting']['since'], NOW)              # a save is no new code: the clock goes on
        self.assertEqual(self.decide(self.answer(self.new), NOW + 2000), ('fast', []))
        self.assertNotIn('waiting', self.safety)

    def test_two_pushes_in_a_row_start_a_new_wait(self):
        self.decide()
        self.commit('app.py', 'newer')
        self.assertEqual(self.decide(self.answer(self.new), NOW + 9000)[0], 'waiting')      # the answer is about older code
        self.assertEqual(self.safety['waiting']['since'], NOW + 9000)

    def test_red_names_only_real_test_lines(self):
        lines = ['FAIL: test_x (tests.test_b.B)', 'REHEARSAL: sell', '::error::x', 5]
        self.assertEqual(self.decide(self.answer(self.new, 'red', lines)), ('red', lines[:1]))

    def test_after_three_hours_the_robot_plays_once_itself(self):
        self.decide()
        self.assertEqual(self.decide(now=NOW + plan.PATIENCE - 1)[0], 'waiting')
        self.assertEqual(self.decide(now=NOW + plan.PATIENCE)[0], 'full')
        self.assertEqual(self.decide(now=NOW + plan.PATIENCE + 1800)[0], 'waiting')

    def test_without_good_older_code_nobody_waits(self):
        for green in ('', 'a' * 40):
            self.assertEqual(self.decide(green=green), ('full', []))
        self.safety = {'fallback_revision': self.green, 'fallback_failures': 2}
        self.assertEqual(self.decide(), ('full', []))
        self.safety = {'waiting': 'broken'}
        self.assertEqual(self.decide()[0], 'waiting')
        self.safety = {'waiting': {'sha': self.new, 'since': NOW + 99999}}      # a record from the future is no reason to wait longer
        self.decide()
        self.assertEqual(self.safety['waiting']['since'], NOW)

    def test_the_robot_starts_the_machines_only_when_nobody_did(self):
        calls, runs = [], []

        def opener(request, timeout):
            calls.append((request.get_method(), request.full_url.rsplit('/', 1)[-1].split('?')[0]))
            return io.BytesIO(json.dumps({'workflow_runs': runs}).encode() if request.get_method() == 'GET' else b'')
        runs[:] = [{'status': 'in_progress', 'head_sha': self.new}]
        self.decide(env=TOKEN, opener=opener)
        self.assertEqual(calls, [('GET', 'runs')])
        runs[:] = [{'status': 'in_progress', 'head_sha': self.green}, {'status': 'completed', 'head_sha': self.new}]
        for _ in range(4):
            self.decide(env=TOKEN, opener=opener)
        self.assertEqual(calls.count(('POST', 'dispatches')), plan.ASKS)

        def broken(request, timeout):
            raise OSError('no network')
        self.safety = {}
        self.assertEqual(self.decide(env=TOKEN, opener=broken)[0], 'waiting')
        self.assertEqual(self.safety['waiting']['asked'], 0)

    def test_the_command_writes_what_the_workflow_reads(self):
        temp = self.repo.parent
        safety, output, red = temp / 'safety.json', temp / 'output', temp / 'red.txt'
        (temp / 'green').write_text(self.green + '\n')
        command = ['--repo', str(self.repo), '--baseline-file', str(temp / 'none'), '--event', 'schedule', '--answer-file', str(temp / 'answer'),
                   '--green-file', str(temp / 'green'), '--red-file', str(red)]
        found = []
        with mock.patch.dict(os.environ, {'GITHUB_OUTPUT': str(output)}), mock.patch.object(cycle_safety, 'path_for', return_value=safety), \
                mock.patch.object(plan, 'ask'), mock.patch('builtins.print'):
            for answer in (None, self.answer(self.new, 'red', ['REHEARSAL: sell']), self.answer(self.new), 'broken'):
                (temp / 'answer').write_text(json.dumps(answer))
                output.write_text('')
                plan.main(command)
                found.append(output.read_text().split()[1:])
            self.assertEqual(found, [['run=waiting', 'suite=waiting'], ['run=true', 'suite=red'], ['run=false', 'suite=fast'],
                                     ['run=waiting', 'suite=waiting']])
            self.assertTrue(red.read_text().strip())
            output.write_text('')
            plan.main([*command, '--force', 'yes'])
            self.assertIn('suite=full', output.read_text())

    def test_waiting_runs_the_good_code_and_tells_nobody(self):
        safety, work = self.repo.parent / 'safety.json', self.repo.parent / 'work'
        last_green.prepare(self.repo, work)
        with mock.patch.object(cycle_safety, 'path_for', return_value=safety), mock.patch.object(cycle_safety, 'send_notice') as told:
            self.assertEqual(last_green.select(self.repo, work, 'waiting', self.green), 'waiting')
            self.assertEqual((self.repo / 'app.py').read_text(), 'good')
            last_green.restore_code(self.repo, work)
            self.assertEqual((self.repo / 'app.py').read_text(), 'new')
            told.assert_not_called()
        state, sent = self.repo.parent / 'state.json', []
        for number in range(5):
            run_failure.old_code_notice('success', state, self.repo.parent / 'no-summary', sent.append, {'ROBOT_FALLBACK': 'waiting'}, NOW + number)
        self.assertEqual(sent, [])


class Rehearsal(unittest.TestCase):
    def test_a_rehearsal_step_has_no_key_and_no_network(self):
        names = ('TELEGRAM_BOT_TOKEN', 'GUMROAD_ACCESS_TOKEN', 'CF_API_TOKEN', 'GITHUB_TOKEN')
        with tempfile.TemporaryDirectory() as temp:
            with mock.patch.dict(os.environ, dict.fromkeys(names, 'unused')):       # not even keys of this computer
                env = workflow_rehearsal.offline_environment(ROOT, Path(temp), '2026-11-29T06:30:00+00:00')
            self.assertEqual(env['CHILLI_DRY_RUN'], '1')
            self.assertFalse(set(names) & set(env))
            done = subprocess.run([str(Path(env['PATH'].split(os.pathsep)[0]) / 'python3'), '-c',
                                   'import urllib.request; urllib.request.urlopen("https://example.com")'], env=env, capture_output=True)
            self.assertNotEqual(done.returncode, 0)
            self.assertIn(b'network forbidden', done.stderr)


class Workflow(unittest.TestCase):
    TEXT = (ROOT / '.github/workflows/robot-tests.yml').read_text()

    def test_one_group_of_its_own_no_secrets_and_the_same_keys_as_the_robot(self):
        robot = (ROOT / '.github/workflows/agent.yml').read_text()
        self.assertNotIn('secrets.', self.TEXT)
        self.assertNotIn('group: agent-cycle', self.TEXT)
        self.assertIn('permissions:\n  contents: read\n', self.TEXT)
        for key in ('robot-code-answer-v1-${{ runner.os }}-', 'robot-full-tests-v1-${{ runner.os }}-py311-'):
            self.assertIn('key: ' + key, self.TEXT)
            self.assertIn('restore-keys: ' + key, robot)
        self.assertIn('${{ runner.temp }}/code-answer.json', self.TEXT)
        self.assertIn('${{ runner.temp }}/code-answer.json', robot)

    def test_twelve_numbers_twelve_shares_and_shell_that_parses(self):
        numbers = self.TEXT.split('number: [', 1)[1].split(']', 1)[0].split(', ')
        self.assertEqual(numbers, [str(n) for n in range(1, 13)])
        self.assertIn("SHARES: '12'", self.TEXT)
        jobs = workflow_rehearsal.workflow_jobs(ROOT / '.github/workflows/robot-tests.yml', required=('share', 'again'))
        for job in jobs.values():
            for step in job['steps']:
                if 'run' in step:
                    self.assertEqual(subprocess.run(['bash', '-n'], input=step['run'], text=True, capture_output=True).stderr, '')


if __name__ == '__main__':
    unittest.main()
