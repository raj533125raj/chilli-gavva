"""Y5-F-1: plan B on this Mac with sleep, closed lid, no internet, a power cut and two days. The shop never sees one thing twice."""
import os
import signal
import subprocess
import sys
import textwrap
import time
import unittest

import test_v6_plan_b as v6
from test_v6_plan_b import plan_b

STEPS = ('Open', 'Sell', 'Save state')


class Days(v6.PlanB):
    # the older tests run in their own module
    for _name in [name for name in dir(v6.PlanB) if name.startswith('test_')]:
        locals()[_name] = None
    del _name

    def setUp(self):
        super().setUp()
        self.time = 1_800_000_000.0
        self.desk.now = lambda: self.time

    def github_runs(self, name):
        """What a GitHub run would do meanwhile: sell the next thing and save."""
        self.git(self.seed, 'pull', '-q', '--rebase', 'origin', 'main')
        (self.seed / 'agent_data.db.enc').write_text(plan_b.json.dumps(self.github_state() + [name]))
        self.save(self.seed)

    def sleep_before(self, step, seconds, meanwhile=lambda: None):
        real, count = self.desk.still_mine, [0]

        def check():
            count[0] += 1
            if count[0] == STEPS.index(step) + 1:
                self.time += seconds
                meanwhile()
            return real()
        self.desk.still_mine = check

    def test_a_short_sleep_changes_nothing(self):
        self.sleep_before('Sell', 300)
        self.assertEqual(set(self.run_once().values()), {'success'})
        self.assertEqual((self.shop(), self.github_state()), (['one'], ['one']))

    def test_closed_lid_and_github_took_over(self):
        self.sleep_before('Sell', 8 * 3600, lambda: self.github_runs('one'))
        with self.assertRaisesRegex(plan_b.Later, 'GitHub took over'):
            self.run_once()
        self.assertEqual((self.shop(), self.github_state()), ([], ['one']))      # sold once, by GitHub
        self.desk.still_mine = lambda: None
        self.run_once()
        self.assertEqual((self.shop(), self.github_state()), (['two'], ['one', 'two']))
        self.desk.back()

    def test_closed_lid_and_github_is_dead(self):
        self.sleep_before('Save state', 8 * 3600)
        self.run_once()
        self.assertEqual((self.shop(), self.github_state()), (['one'], ['one']))

    def test_a_github_run_that_is_going_on_wins_after_a_sleep(self):
        self.sleep_before('Sell', 1200, lambda: setattr(self.clock, 'busy', True))
        with self.assertRaises(plan_b.Later):
            self.run_once()
        self.assertEqual(self.shop(), [])

    def cut_in(self, step):
        """The run in a process of its own, killed inside this step like by a power cut."""
        code = textwrap.dedent(f'''
            import sys, time
            sys.path[:0] = {[str(v6.ROOT / "tools"), str(v6.ROOT / "tests"), str(v6.ROOT)]!r}
            import plan_b, test_v6_plan_b as v6
            keys = {self.keys!r}
            desk = plan_b.Desk({str(self.base / 'mac')!r}, {self.github.as_uri()!r}, lambda name: keys.get(name, ''), v6.Clock(), print)
            desk.guards, desk.missing = lambda: None, lambda: []
            real = desk.remember
            def remember(**facts):
                real(**facts)
                if {step!r} == 'start' and facts.get('open') or list(facts.get('steps') or [''])[-1] == {step!r}:
                    print('here', flush=True)
                    time.sleep(60)
            desk.remember = remember
            desk.run(wanted={STEPS!r})
        ''')
        with subprocess.Popen([sys.executable, '-c', code], stdout=subprocess.PIPE, text=True, start_new_session=True) as process:
            for line in process.stdout:
                if line.strip() == 'here':
                    break
            os.killpg(process.pid, signal.SIGKILL)
        self.assertTrue(self.desk.mine()['open'])

    def test_power_cut_after_the_sale_sells_once(self):
        self.cut_in('Sell')
        self.assertEqual((self.shop(), self.github_state()), (['one'], []))
        with self.assertRaisesRegex(plan_b.Stop, 'was not saved'):
            self.desk.back()
        self.run_once()                       # goes on with the save
        self.assertEqual((self.shop(), self.github_state()), (['one'], ['one']))
        self.assertIn('the last run was cut; it goes on where it stopped', self.lines)
        self.run_once()
        self.assertEqual(self.shop(), ['one', 'two'])
        self.desk.back()

    def test_power_cut_at_the_start(self):
        self.cut_in('start')
        self.run_once()
        self.assertEqual((self.shop(), self.github_state()), (['one'], ['one']))

    def test_power_cut_and_github_went_on(self):
        self.cut_in('Open')
        self.github_runs('one')
        self.run_once()
        self.assertEqual((self.shop(), self.github_state()), (['two'], ['one', 'two']))

    def test_a_broken_database_after_a_cut_is_not_used(self):
        self.cut_in('Open')
        (self.base / 'mac/robot/agent_data.db').write_text('half a file, not a database at all' * 40)
        self.assertEqual(self.desk.cut_run(), {})

    def test_two_days_with_every_trouble(self):
        """48 hours, a run every hour: internet away in the night, a GitHub run on the first noon, lid closed for six hours."""
        count, real, rows = [0], self.desk.run, []

        def one(_sure=False):
            count[0] += 1
            self.clock.there = not 10 <= count[0] < 18
            self.clock.busy = count[0] in (6, 7)
            return rows.append(real(wanted=STEPS))
        self.desk.run = one

        def wait(seconds):
            self.time += seconds if count[0] != 30 else 6 * 3600
        plan_b.keep_going(self.desk, 60, wait=wait, rounds=48)
        self.assertEqual((count[0], len(rows)), (48, 48 - 8 - 2))
        self.assertEqual((self.shop(), self.github_state()), (['one', 'two', 'three'], ['one', 'two', 'three']))
        self.desk.back()
        self.assertFalse(self.clock.mac)

    def test_github_is_gone_and_the_robot_moves(self):
        self.run_once()
        self.github.rename(self.base / 'closed.git')
        new = self.base / 'new_place.git'
        self.git(self.base, 'init', '-q', '--bare', '-b', 'main', str(new))
        plan_b.move(self.desk.robot, new.as_uri())
        with self.assertRaisesRegex(plan_b.Stop, 'not empty'):
            plan_b.move(self.desk.robot, new.as_uri())
        # a machine of the new place: an empty folder, the same keys
        there = plan_b.Desk(self.base / 'machine', new.as_uri(), lambda name: self.keys.get(name, ''), self.clock, self.lines.append)
        there.guards, there.missing = lambda: None, lambda: []
        self.assertEqual(set(there.run(wanted=STEPS).values()), {'success'})
        self.github = new
        self.assertEqual(self.github_state(), ['one', 'two'])

    def test_move_refuses_a_folder_without_the_robot(self):
        with self.assertRaisesRegex(plan_b.Stop, 'no copy of the robot'):
            plan_b.move(self.base, 'nowhere')


if __name__ == '__main__':
    unittest.main()
