"""Y5-H: actions by fingerprint, rights of the workflows, and strangers start nothing."""
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import safety_pins

FLOWS = sorted((ROOT / '.github/workflows').glob('*.yml'))
OTHERS = {'nightly-tests.yml', 'preflight.yml'}      # chat Y2 has the patch docs/Y5-HANDOFF-y2.patch


class Doors(unittest.TestCase):
    def test_every_action_is_named_by_its_fingerprint(self):
        for path in FLOWS:
            if path.name not in OTHERS:
                self.assertEqual(safety_pins.loose(path.read_text()), [], path.name)

    def test_the_pin_tool(self):
        text = '      - uses: actions/checkout@v5\n        with: x\n      - name: A\n        uses: actions/cache/save@v5'
        done = safety_pins.pin(text)
        self.assertEqual((len(safety_pins.loose(text)), safety_pins.loose(done)), (2, []))
        self.assertEqual(safety_pins.pin(done), done)
        self.assertIn('        # actions/cache/save v5.1.0\n        uses: actions/cache/save@caa29612', done)
        for bad in ('      - uses: stranger/tool@v1', '      - uses: actions/checkout@main', done.replace('v5.1.0', 'v9.9.9'), '      - uses: "actions/checkout@v5"'):
            self.assertTrue(safety_pins.loose(bad), bad)

    def test_nothing_starts_for_a_stranger(self):
        for path in FLOWS:
            start = re.search(r'(?ms)^on:\n(.*?)^(?=\w)', path.read_text())[1]
            events = set(re.findall(r'(?m)^  (\w+):', start))
            self.assertLessEqual(events, {'workflow_dispatch', 'schedule', 'workflow_run', 'push'}, path.name)
            if 'push' in events:
                self.assertIn('branches: [candidate]', start)

    def test_every_workflow_names_its_rights(self):
        for path in FLOWS:
            text = path.read_text()
            self.assertRegex(text, r'(?m)^permissions:\n  \w', path.name)
            self.assertNotIn('write-all', text)


if __name__ == '__main__':
    unittest.main()
