"""B12-D: a card no run sent by its window + 2 h goes out once, marked (late); /status shows the last card time."""
import datetime as dt
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
os.environ.setdefault("CHILLI_TEST", "1")

import guardrails  # noqa: E402
import message_diet as diet  # noqa: E402

DAY1 = dt.datetime(2026, 12, 14, tzinfo=dt.timezone.utc)      # a Monday; IST = UTC + 5:30


def at(day, hour, minute=0):
    return day.replace(hour=hour, minute=minute)


class Watchdog(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = str(Path(tmp.name) / "robot.db")
        guardrails.connect(self.db).close()
        self.sent = []

    def send(self, text):
        self.sent.append(text)
        return True

    def test_missed_evening_rides_on_next_morning_card_once(self):
        self.assertTrue(diet.scheduled(self.send, self.db, at(DAY1, 3)))          # 08:30 IST morning card
        # No run between 19:30 and 22:00 IST: the evening card was never sent.
        self.assertFalse(diet.scheduled(self.send, self.db, at(DAY1, 17)))        # 22:30 IST: quiet
        day2 = DAY1 + dt.timedelta(days=1)
        self.assertFalse(diet.scheduled(self.send, self.db, at(day2, 2, 30)))     # 08:00 IST: before the window
        self.assertTrue(diet.scheduled(self.send, self.db, at(day2, 3)))          # 08:30 IST: one message
        self.assertTrue(self.sent[-1].startswith("Ee roju (late) — ninna sayantram card raaledu"))
        self.assertIn("Next:", self.sent[-1])
        self.assertFalse(diet.scheduled(self.send, self.db, at(day2, 4)))         # never twice
        self.assertEqual(diet.missed_evening(self.db, at(day2, 4)), "")
        self.assertEqual(sum("(late)" in t for t in self.sent), 1)
        self.assertTrue(diet.scheduled(self.send, self.db, at(day2, 14)))         # today's evening as usual
        self.assertEqual(self.sent[-1].splitlines()[0], "Ee roju em ayyindi")

    def test_late_inside_the_window_is_marked(self):
        self.assertTrue(diet.scheduled(self.send, self.db, at(DAY1, 3, 30)))      # 09:00 IST: on time
        self.assertNotIn("(late)", self.sent[-1].splitlines()[0])
        self.assertTrue(diet.scheduled(self.send, self.db, at(DAY1, 16, 10)))     # 21:40 IST: window + 2 h passed
        self.assertEqual(self.sent[-1].splitlines()[0], "Ee roju em ayyindi (late)")
        day2 = DAY1 + dt.timedelta(days=1)
        self.assertTrue(diet.scheduled(self.send, self.db, at(day2, 5, 30)))      # 11:00 IST morning
        self.assertEqual(self.sent[-1].splitlines()[0], "Ee roju (late)")

    def test_no_late_card_when_the_robot_was_not_running_yesterday(self):
        self.assertEqual(diet.missed_evening(self.db, at(DAY1, 2, 30)), "")
        self.assertFalse(diet.scheduled(self.send, self.db, at(DAY1, 2, 30)))     # 08:00 IST, before the window
        self.assertEqual(self.sent, [])

    def test_a_tried_but_unconfirmed_evening_is_not_sent_again(self):
        diet.scheduled(self.send, self.db, at(DAY1, 3))
        diet.scheduled(lambda text: False, self.db, at(DAY1, 14))                 # Telegram did not confirm
        day2 = DAY1 + dt.timedelta(days=1)
        self.assertEqual(diet.missed_evening(self.db, at(day2, 2, 30)), "")
        self.assertTrue(diet.scheduled(self.send, self.db, at(day2, 3)))
        self.assertNotIn("(late)", self.sent[-1].splitlines()[0])

    def test_status_shows_last_card_time(self):
        self.assertIsNone(diet.last_card(self.db))
        diet.scheduled(self.send, self.db, at(DAY1, 3))
        diet.scheduled(self.send, self.db, at(DAY1, 14, 5))
        self.assertEqual(diet.last_card(self.db)[0], "evening")
        import telegram_inbox
        self.assertIn("Last card: evening, 2026-12-14 19:35:00 IST", telegram_inbox.status_text(self.db))


if __name__ == "__main__":
    unittest.main()
