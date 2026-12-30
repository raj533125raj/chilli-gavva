"""CNE-1: a live-shaped day sends at most 6 automatic Telegram messages (+ owner replies).

Found: Doctor cards went straight to Telegram, outside the daily budget. New lines of this round
(repair, ready queue, marketing first-week action, buyers / price advice) live in the morning/evening cards.
"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import message_day_count  # noqa: E402


class LiveShapedDay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.result = message_day_count.run(cls.tmp.name)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_at_most_six_automatic_messages(self):
        self.assertLessEqual(len(self.result["automatic"]), 6, self.result["automatic"])
        self.assertEqual(len(self.result["replies"]), 3)            # owner replies are never held back

    def test_cards_and_immediate_kinds_only(self):
        firsts = [text.splitlines()[0] for text in self.result["automatic"]]
        self.assertEqual(sum(f == "Ee roju" for f in firsts), 1)
        self.assertEqual(sum(f == "Ee roju em ayyindi" for f in firsts), 1)
        for text in self.result["automatic"]:
            self.assertFalse(text.startswith(("Pack #", "AI providers", "Product repair", "Draft #", "Promise")), text)

    def test_non_urgent_doctor_case_waits_for_the_card(self):
        doctor_cards = [t for t in self.result["automatic"] if t.startswith("🩺 Doctor:")]          # Y5: plain words
        self.assertEqual(len(doctor_cards), 1)                       # the code-error card only
        self.assertIn("code lo tappu undi", doctor_cards[0])     # short_notice keeps it short
        self.assertIn("kotha rakam problem", self.result["card_waiting"])

    def test_held_items_are_in_more_details(self):
        waiting = self.result["card_waiting"]
        self.assertIn("Pack #33 READY", waiting)
        self.assertIn("AI providers", waiting)


if __name__ == "__main__":
    unittest.main()
