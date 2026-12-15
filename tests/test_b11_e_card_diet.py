"""CC-BIG-11 E-1: morning and evening cards are max 5 lines with one Next, every day including Sunday.
Sunday extras go to /more sunday; repeating reminders (Traffic OFF, pins, Gumroad profile, Optional setups)
at most once a week each and never twice on the same day. Parts that do not fit go to /more."""
import datetime as dt
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("CHILLI_TEST", "1")

import card_reminders  # noqa: E402
import guardrails  # noqa: E402
import message_diet  # noqa: E402

MON_MORNING = dt.datetime(2026, 12, 14, 3, 30, tzinfo=dt.timezone.utc)   # 09:00 IST
SAMPLE_CHAT_ID = int("1234" "5678")
NO_PIN = {"PINTEREST_ACCESS_TOKEN": "", "PINTEREST_BOARD_ID": ""}


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = str(Path(tmp.name) / "robot.db")
        guardrails.connect(self.db).close()

    def send_card(self, now):
        sent = []
        with mock.patch.dict(os.environ, NO_PIN):
            message_diet.scheduled(lambda text: sent.append(text) or True, self.db, now)
        return sent[0] if sent else ""


class SevenDays(Base):
    def test_every_weekday_both_cards_five_lines_one_next(self):
        long_part = "Robot note " + "x" * 150
        for offset in range(7):
            for hour in (3, 14):   # 08:30 / 19:30 IST
                now = MON_MORNING.replace(hour=hour) + dt.timedelta(days=offset)
                message_diet.enqueue(long_part + str(offset), self.db, now)
                with mock.patch.dict(os.environ, NO_PIN):
                    card = message_diet.card("morning" if hour == 3 else "evening", self.db, now)
                lines = card.splitlines()
                with self.subTest(day=now.strftime("%a"), hour=hour):
                    self.assertLessEqual(len(lines), 5)
                    self.assertEqual(card.count("Next:"), 1)
                    self.assertTrue(lines[-1].startswith("Next:"))
                    self.assertTrue(all(len(line) <= message_diet.LINE_MAX + 20 for line in lines[:-1]), lines)

    def test_sunday_extras_move_to_more_sunday(self):
        sunday = MON_MORNING.replace(hour=14) + dt.timedelta(days=6)
        with mock.patch("season.line", return_value="Season: new-year planners (next 4 weeks)"), \
                mock.patch("paper_desk.sunday_line", return_value="Paper desk: 3 trades this week"):
            card = message_diet.card("evening", self.db, sunday)
            extras = message_diet.sunday_details(self.db, sunday)
        self.assertNotIn("Season:", card)
        self.assertNotIn("Paper desk", card)
        self.assertNotIn("Optional:", card)
        self.assertIn("Sunday extras /more sunday lo undi", card)
        self.assertIn("Season: new-year planners", extras)
        self.assertIn("Paper desk: 3 trades", extras)
        self.assertIn("Store kosam Gumroad", extras)
        self.assertLessEqual(len(card.splitlines()), 5)

    def test_more_sunday_is_a_real_command(self):
        import telegram_inbox
        sunday = MON_MORNING.replace(hour=14) + dt.timedelta(days=6)
        fake = {"send_text": lambda t, keyboard=None: True, "send_document": lambda p, caption="": True,
                "send_photo": lambda p, caption="": True, "send_media_group": lambda p, caption="": True}
        real = telegram_inbox.build_plugin_ctx

        def ctx(*a, **k):
            c = real(*a, **k)
            c.update(fake)
            return c
        with mock.patch.dict(os.environ, {"TELEGRAM_CHAT_ID": str(SAMPLE_CHAT_ID)}), \
                mock.patch.object(telegram_inbox, "build_plugin_ctx", side_effect=ctx):
            handled, reply = telegram_inbox.call_plugins("/more sunday", "t", SAMPLE_CHAT_ID, db_path=self.db,
                                                         now=sunday)
        self.assertTrue(handled)
        self.assertIn("Sunday extras", reply["text"])

    def test_overflow_is_kept_in_more(self):
        lines = ["Ee roju em ayyindi", "A; " + "; ".join(f"part {i} " + "y" * 40 for i in range(6))]
        out = message_diet.fit(lines, "evening", self.db, MON_MORNING)
        self.assertTrue(out[-1].endswith("/more"))
        self.assertIn("part 5", "\n".join(message_diet.overflow_lines(self.db, MON_MORNING)))
        self.assertIn("Card lo pattanivi", message_diet.details(self.db, MON_MORNING))


class Reminders(Base):
    def test_once_a_week_and_never_twice_the_same_day(self):
        for key in ("traffic", "pins", "gumroad_profile", "optional"):
            seen = set()
            token = card_reminders.RENDERED.set(seen)
            try:
                self.assertTrue(card_reminders.allow(key, self.db, MON_MORNING, "morning"))
            finally:
                card_reminders.RENDERED.reset(token)
            card_reminders.mark_delivered(seen, self.db)
            self.assertTrue(card_reminders.allow(key, self.db, MON_MORNING, "morning"))   # same card rebuilt
            self.assertFalse(card_reminders.allow(key, self.db, MON_MORNING.replace(hour=14), "evening"))
            for days in range(1, 7):
                self.assertFalse(card_reminders.allow(key, self.db, MON_MORNING + dt.timedelta(days=days), "morning"))
            self.assertTrue(card_reminders.allow(key, self.db, MON_MORNING + dt.timedelta(days=7), "evening"))

    def test_parts_are_recognised(self):
        self.assertEqual(card_reminders.key_of("Traffic OFF: /channel @name (x)"), "traffic")
        self.assertEqual(card_reminders.key_of("Ee roju: Pinterest lo ee pin upload cheyandi (/pins 110)"), "pins")
        self.assertEqual(card_reminders.key_of("Store kosam Gumroad > Settings > Profile > Bio check cheyandi."),
                         "gumroad_profile")
        self.assertEqual(card_reminders.key_of("Optional: Pinterest token"), "optional")
        self.assertEqual(card_reminders.key_of("Sales 0"), "")

    def test_pins_line_only_once_a_week_on_real_cards(self):
        pin = "Ee roju: Pinterest lo ee pin upload cheyandi (/pins 110)"
        shown = []
        with mock.patch("marketing.first_week.owner_line", return_value=pin):
            for days in range(8):
                shown.append("/pins 110" in self.send_card(MON_MORNING + dt.timedelta(days=days)))
        self.assertEqual(shown, [True, False, False, False, False, False, False, True])

    def test_traffic_count_never_twice_the_same_day(self):
        evening = MON_MORNING.replace(hour=14)
        self.assertNotIn("Traffic", self.send_card(MON_MORNING))
        self.assertIn("Traffic 0/4 ON — /traffic", self.send_card(evening))
        self.assertNotIn("Traffic", self.send_card(evening + dt.timedelta(days=1)))

if __name__ == "__main__":
    unittest.main()
