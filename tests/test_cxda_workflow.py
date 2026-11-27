from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]


class ProbeWorkflow(unittest.TestCase):
    def test_probe_is_manual_isolated_and_before_save(self):
        text=(ROOT/'.github/workflows/agent.yml').read_text()
        self.assertIn('gumroad_probe:',text)
        start=text.index('      - name: Gumroad autolist and free traffic')
        end=text.index('      - name: Save state',start)
        step=text[start:end]
        self.assertIn('GUMROAD_PROBE:',step)
        self.assertIn('continue-on-error: true',step)
        self.assertIn('python3 gumroad_autolist.py probe',step)
        self.assertIn('python3 gumroad_autolist.py run',step)
        self.assertLess(text.index('      - name: Pack private products'),start)
        self.assertEqual(text.count('secrets.GUMROAD_ACCESS_TOKEN'),1)
