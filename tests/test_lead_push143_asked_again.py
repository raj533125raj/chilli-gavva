"""31 December: the phone asked four things that were answered the evening before."""
import datetime as dt
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import gumroad_autolist as auto
import newyear_offer
import owner_lines_check
import owner_setup
import public_store
import tg_growth
import today_tasks
import verification_paste

NOW = dt.datetime(2026, 12, 31, 3, tzinfo=dt.timezone.utc)


class AskedAgain(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db = str(Path(temp.name) / 'robot.db')
        auto.put('enabled', True, self.db)
        self.enterContext(mock.patch.dict('os.environ', TELEGRAM_CHAT_ID='77'))
        self.enterContext(mock.patch.object(today_tasks, 'shop_live', return_value=True))

    def say(self, text, now=NOW):
        return tg_growth.handle(text, {'chat_id': '77', 'db_path': self.db, 'now': now})['text']

    def test_a_no_to_the_new_year_code_is_an_answer(self):
        self.assertFalse(today_tasks.newyear(self.db, NOW, None)['done'])
        text = self.say('/newyear no')
        self.assertIn('malli adaganu', text)
        self.assertEqual(owner_lines_check.problems(text), [])
        self.assertTrue(today_tasks.newyear(self.db, NOW, None)['done'])
        self.assertEqual((newyear_offer.active(self.db, NOW), newyear_offer.run(self.db, NOW, mock.Mock())), ('', ''))
        self.assertFalse(today_tasks.newyear(self.db, NOW.replace(year=2027), None)['done'])       # next season is a new question
        self.say('/newyear yes 10')                                                                 # he may still change his mind
        self.assertEqual(newyear_offer.state(self.db)['state'], 'yes')

    def test_a_no_takes_a_running_code_back(self):
        newyear_offer._put({}, self.db, name='NEWYEAR2027', percent=10, state='ready')
        self.say('/newyear no')
        self.assertEqual(newyear_offer.state(self.db)['state'], 'stop')

    def test_products_behind_load_more_are_not_hidden(self):
        def done(reason):
            auto.put(public_store.STATE_KEY, {'hidden': [{'id': '1', 'name': 'Pack', 'reason': reason}]}, self.db)
            return next(row for row in owner_setup.steps(self.db) if row['key'] == 'hidden')['done']
        self.assertTrue(done(public_store.LOAD_MORE))
        self.assertTrue(done("page lo 'load more' tarvata undi (max-per-page)"))
        self.assertFalse(done('profile section lo ledu (section hidden / not added)'))

    def test_a_claimed_pinterest_is_not_asked_to_verify(self):
        import tg_pinterest
        for claim, calls in ((True, 0), (False, 1)):
            rows = [('business', True), ('tag', True), ('claim', claim), ('feeds', claim)]
            with mock.patch.object(tg_pinterest, 'progress', return_value=rows), \
                    mock.patch.object(verification_paste.verification, 'ENGINES', {'pinterest': ('Pinterest', 'pin_key', lambda db: '<meta x>', None)}), \
                    mock.patch.object(verification_paste, 'tell_live', return_value=True) as tell:
                auto.put('pin_key', f'code{calls}', self.db)
                self.assertEqual(verification_paste.observe('<head><meta x></head>', self.db, NOW)['pinterest'], 'live')
                verification_paste.observe('<head><meta x></head>', self.db, NOW)
                self.assertEqual(tell.call_count, calls)


if __name__ == '__main__':
    unittest.main()
