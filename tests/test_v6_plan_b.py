"""V6-K-1: plan B rehearsed on a copy. A small robot counts what it sells; GitHub is a folder on this machine."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import plan_b  # noqa: E402

FLOW = '''name: agent-cycle
jobs:
  cycle:
    steps:
      - uses: actions/checkout@v5
        with:
          ref: main
      # Opens it.
      - name: Open
        timeout-minutes: 1
        env:
          DB_KEY: ${{ secrets.DB_KEY }}
        run: test "$DB_KEY" = made-up-key
      - name: Sell
        id: sell
        if: steps.gate.outputs.run == 'true'
        continue-on-error: true
        timeout-minutes: 1
        env:
          PROBE: ${{ github.event.inputs.probe || 'no' }}
        run: |
          python3 - <<'PY'
          import json, os, pathlib
          assert os.environ['PROBE'] == 'no'
          state = pathlib.Path('agent_data.db.enc')
          rows = json.loads(state.read_text())
          waiting = [name for name in ('one', 'two', 'three') if name not in rows]
          if waiting:
              with open(os.environ['SHOP_FILE'] if 'SHOP_FILE' in os.environ else '../shop.txt', 'a') as shop:
                  print(waiting[0], file=shop)
              state.write_text(json.dumps(rows + waiting[:1]))
          PY
          echo "safe=true" >> "$GITHUB_OUTPUT"
      - name: Save state
        if: steps.gate.outputs.run == 'true'
        timeout-minutes: 1
        run: |
          test "${{ steps.sell.outputs.safe }}" = true
          git add agent_data.db.enc
          git diff --cached --quiet || git commit -qm "agent: state"
          git push -q origin HEAD:main
  other:
    steps:
      - name: Never
        run: exit 1
'''


class Clock:
    def __init__(self):
        self.mac, self.busy, self.there = False, False, True

    def heartbeat(self, stopping=False, **_keys):
        if self.there:
            self.mac = not stopping
            return {'ok': True}
        return None

    def status(self, **_keys):
        return {'run_in_progress': self.busy} if self.there else None


class PlanB(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.github, seed = self.base / 'github.git', self.base / 'seed'
        self.git(self.base, 'init', '-q', '--bare', '-b', 'main', str(self.github))
        self.git(self.base, 'clone', '-q', str(self.github), str(seed))
        (seed / '.github/workflows').mkdir(parents=True)
        (seed / plan_b.WORKFLOW).write_text(FLOW)
        (seed / 'agent_data.db.enc').write_text('[]')
        self.save(seed)
        self.seed, self.clock, self.lines = seed, Clock(), []
        self.keys = {'DB_KEY': 'made-up-key', 'TELEGRAM_BOT_TOKEN': 'x', 'TELEGRAM_CHAT_ID': 'x', 'GITHUB_TOKEN': 'x', 'ALWAYS_ON_URL': 'x', 'ALWAYS_ON_SECRET': 'x'}
        self.desk = plan_b.Desk(self.base / 'mac', self.github.as_uri(), lambda name: self.keys.get(name, ''), self.clock, self.lines.append)
        self.desk.guards = lambda: None
        real = self.desk.missing
        self.desk.missing = lambda: [name for name in real() if name.isupper()]

    def git(self, folder, *args):
        return subprocess.run(['git', '-c', 'user.name=x', '-c', 'user.email=name@example.com', *args], cwd=folder, check=True, capture_output=True, text=True).stdout.strip()

    def save(self, folder):
        self.git(folder, 'add', '-A')
        self.git(folder, 'commit', '-qm', 'state')
        self.git(folder, 'push', '-q', 'origin', 'HEAD:main')

    def run_once(self):
        return self.desk.run(wanted=('Open', 'Sell', 'Save state'))

    def shop(self):
        path = self.base / 'mac' / 'shop.txt'
        return path.read_text().split() if path.exists() else []

    def github_state(self):
        return json.loads(self.git(self.github, 'show', 'main:agent_data.db.enc'))

    def test_two_runs_then_back_and_nothing_twice(self):
        self.assertEqual(set(self.run_once().values()), {'success'})
        self.assertTrue(self.clock.mac)                      # GitHub runs stand down
        self.run_once()
        self.assertEqual((self.shop(), self.github_state()), (['one', 'two'], ['one', 'two']))
        self.desk.back()
        self.assertFalse(self.clock.mac)

    def test_github_away_in_the_middle(self):
        self.run_once()
        away = self.github.rename(self.base / 'away.git')
        with self.assertRaisesRegex(plan_b.Stop, 'cannot be reached yet'):
            self.desk.back()
        self.run_once()                                       # this Mac made the newest state, so it may go on
        self.assertEqual(self.shop(), ['one', 'two'])
        with self.assertRaisesRegex(plan_b.Stop, 'cannot be reached yet'):
            self.desk.back()
        self.assertTrue(self.clock.mac)
        away.rename(self.github)
        self.run_once()
        self.assertEqual((self.shop(), self.github_state()), (['one', 'two', 'three'], ['one', 'two', 'three']))
        self.desk.back()

    def test_somebody_else_saved_meanwhile(self):
        self.run_once()
        away = self.github.rename(self.base / 'away.git')
        self.run_once()
        away.rename(self.github)
        self.git(self.seed, 'pull', '-q', '--rebase', 'origin', 'main')
        (self.seed / 'agent_data.db.enc').write_text('["one", "other"]')
        self.save(self.seed)
        for call in (self.run_once, self.desk.back):
            with self.assertRaisesRegex(plan_b.Stop, 'Nothing was overwritten'):
                call()
        self.assertEqual(self.github_state(), ['one', 'other'])
        self.assertTrue(self.clock.mac)

    def test_an_old_state_never_runs(self):
        self.desk.newest_state()                              # a clone, but no run of its own
        self.github.rename(self.base / 'away.git')
        with self.assertRaisesRegex(plan_b.Stop, 'may be old'):
            self.run_once()
        self.assertEqual(self.shop(), [])

    def test_a_run_that_was_not_saved_stops_the_hand_over(self):
        self.desk.newest_state()
        self.desk.play = lambda _wanted: {'Save state': 'failure'}
        with self.assertRaisesRegex(plan_b.Stop, 'could not be saved'):
            self.run_once()
        with self.assertRaisesRegex(plan_b.Stop, 'was not saved'):
            self.desk.back()

    def test_two_robots_at_once_are_refused(self):
        self.clock.busy = True
        with self.assertRaisesRegex(plan_b.Stop, 'may be going on'):
            self.run_once()
        self.clock.there = False
        with self.assertRaisesRegex(plan_b.Stop, 'does not answer'):
            self.run_once()
        self.keys['DB_KEY'] = ''
        with self.assertRaisesRegex(plan_b.Stop, 'missing on this Mac: DB_KEY$'):
            self.run_once()
        self.assertEqual(self.shop(), [])

    def test_the_real_workflow_is_understood(self):
        steps = {step['name']: step for step in plan_b.steps_of((ROOT / plan_b.WORKFLOW).read_text())}
        for name in plan_b.STEPS:
            self.assertIn(name, steps)
            step = steps[name]
            self.assertTrue(step['run'].strip(), name)
            known = lambda path: 'x' if '.' in path else True
            plan_b.value_of(step['if'] or 'success()', known)
            for text in (step['run'], *step['env'].values()):
                self.assertNotIn('${{', plan_b.fill(text, known))
        self.assertIn('scripts/push_state.sh', steps['Save state']['run'])
        self.assertIn('DB_KEY', steps['Save state']['env'])

    def test_expressions(self):
        known = {'a.b': 'yes', 'c.d': ''}.__getitem__
        for text, value in (("a.b == 'yes' && c.d != 'x'", True), ("c.d || 'no'", 'no'), ("a.b != '' && c.d != '' && 'true' || 'false'", 'false'), ("!(a.b == 'no')", True)):
            self.assertEqual(plan_b.value_of(text, known), value, text)
        for text in ('a.b ==', 'a.b ; c.d', "contains(a.b, 'y')"):
            with self.assertRaises(plan_b.Stop):
                plan_b.value_of(text, known)


if __name__ == '__main__':
    unittest.main()
