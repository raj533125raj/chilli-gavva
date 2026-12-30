"""Y5-I-1: far too much of everything: nothing is lost, and the phone does not ring 200 times."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import safety_overload as over


class Overload(unittest.TestCase):
    def test_sales_presses_and_questions(self):
        _s, sales = over.sales(60)
        self.assertEqual((sales['counted'], sales['lost']), (60, 0))
        _s, presses = over.presses(120)
        self.assertEqual(presses['lost'], 0)
        _s, buyers = over.buyers(40)
        self.assertEqual((buyers['failed'], buyers['waiting in /list'], buyers['its messages']), (0, 40, 1))
        # The bending limits are in the patches for Y6 and Y3.
        if 'Y5-I-1' in (ROOT / 'gumroad_sales.py').read_text():
            self.assertLessEqual(sales['messages'], 6)
        if 'Y5-I-1' in (ROOT / 'telegram_inbox.py').read_text():
            self.assertEqual(presses['runs until empty'], 1)
            self.assertLessEqual(presses['messages'], 9)          # 120 presses of four buttons; Y3's short page adds one

    def test_a_talking_step_still_names_its_cause(self):
        _s, found = over.log_lines(3000)
        self.assertEqual((found['status'], found['lost']), (1, 0))
        self.assertIn('OperationalError', found['cause'])


if __name__ == '__main__':
    unittest.main()
