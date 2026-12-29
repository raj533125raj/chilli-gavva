"""Y5-J-1: a few days of the rehearsed year, with a lost save on the listing day, no internet and a dead key."""
from pathlib import Path
import sys
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import safety_year as year


class Year(unittest.TestCase):
    def test_the_plan_is_as_bad_as_the_book_and_the_same_every_time(self):
        runs, services = year.plan(366, 1)
        self.assertEqual((runs, services), year.plan(366, 1))
        self.assertTrue(100 <= len(runs) <= 150)
        self.assertEqual({kind for kind, _times in year.BOOK}, set(runs.values()))
        self.assertEqual(len({day // 7 for day, _run in services}), 52)

    def test_six_days(self):
        harm = {(1, 0): 'not saved', (3, 1): 'died', (4, 2): 'not started'}
        with mock.patch.object(year, 'plan', return_value=(harm, {})), mock.patch.object(year, 'OFFLINE', (2, 3)), mock.patch.object(year, 'KEY_ENDS', 4), mock.patch.object(year, 'KEY_NEW', 6):
            found = year.play(6)
        self.assertEqual((found['runs lost'], found['most lost runs in a row'], found['days without a good run']), (3, 1, []))
        self.assertEqual((found['crashes'], found['products twice'], found['pins twice'], found['message in quiet hours']), ({}, {}, 0, 0))
        if "safety_watch').urgent" in (ROOT / 'message_diet.py').read_text():  # docs/Y5-HANDOFF-y3.patch
            self.assertEqual(sum('Pinterest key pani cheyatledu' in text for text in found['key messages']), 1)
        if 'safety_adopt' in (ROOT / 'gumroad_autolist.py').read_text():       # docs/Y5-HANDOFF-y6.patch
            self.assertEqual(found['sales the robot does not know'], [])


if __name__ == '__main__':
    unittest.main()
