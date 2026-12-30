"""V5-E: at most 6 messages a day with everything switched on, a short evening card, nothing twice, unchanged facts stay behind /more."""
import datetime as dt
import sys
import tempfile
import unittest
from pathlib import Path

import message_diet
import social_week
import today_card
import today_quiet
from tests.test_v5_today import Chat, MORNING

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import message_day_count as counter  # noqa: E402

EVENING = MORNING + dt.timedelta(hours=11)


class WholeDay(unittest.TestCase):
    @unittest.skipUnless(hasattr(social_week, 'by_itself'), 'needs docs/old/V5-HANDOFF-videos.patch')
    def test_six_messages_with_everything_on(self):
        with tempfile.TemporaryDirectory() as temp:
            found = counter.run(temp, everything=True, daily_card=True)['automatic']
        self.assertLessEqual(len(found), 6, found)
        self.assertEqual(counter.told_twice(found), [])
        self.assertTrue(any('Sale vachindi' in t for t in found), found)              # a sale is never pushed out by a video
        evening = next(t for t in found if t.startswith('Ee roju em ayyindi'))
        self.assertLessEqual(len(evening.splitlines()), 5)
        self.assertNotIn('/setup', evening)


class Evening(Chat):
    def test_places_for_files_leave_room_for_a_sale(self):
        self.assertTrue(message_diet.claim('short video', self.db, self.now))
        self.assertFalse(message_diet.claim('short video', self.db, self.now))         # once a day
        self.assertTrue(message_diet.claim('other', self.db, self.now))
        self.assertFalse(message_diet.claim('third', self.db, self.now))

    def test_same_fact_is_told_once_and_waits_in_more(self):
        lines = ['Ee roju em ayyindi', 'Setup 1/7 — /setup; Drafts 0 waiting; Refund rule store lo undi', 'Listed 0/2; Sales 0; 3 pages kothaga unnayi']
        out, more = today_quiet.split(lines, self.db, EVENING)
        self.assertEqual(out[1:], ['Refund rule store lo undi', 'Listed 0/2; Sales 0; 3 pages kothaga unnayi'])
        self.assertIn('Setup 1/7 — /setup', more)
        today_quiet.remember('\n'.join(out), self.db, EVENING)
        out, more = today_quiet.split(lines, self.db, EVENING + dt.timedelta(days=1))
        self.assertEqual(out[1:], ['Listed 0/2; Sales 0'])
        changed = today_quiet.split(['x', '4 pages kothaga unnayi'], self.db, EVENING + dt.timedelta(days=1))[0]
        self.assertEqual(changed[1:], ['4 pages kothaga unnayi'])

    def test_card_off_changes_nothing(self):
        self.shop()
        before = message_diet.card('evening', self.db, EVENING)
        self.assertIn('/setup', before)
        today_card.set_on(True, self.db)
        after = message_diet.card('evening', self.db, EVENING)
        self.assertLessEqual(len(after), len(before))
        self.assertIn('Next: /today', after)
        self.assertIn('Setup', message_diet.details(self.db, EVENING))


if __name__ == '__main__':
    unittest.main()
