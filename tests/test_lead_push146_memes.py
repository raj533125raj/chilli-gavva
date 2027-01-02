"""Lead push146, 2 January 2027: thousands of memes, kept by Telegram, looked at by an AI, posted at the hour that suits. Telegram is fake."""
import datetime as dt
import json
import unittest
from unittest import mock

import meme_channel
import meme_store
from tests import test_cuc1_memes as memes
from tests.only_own import only_own_tests

NINE = dt.datetime(2026, 12, 9, 3, 45, tzinfo=dt.timezone.utc)      # 09:15 IST


def photo(n):
    return {'file_id': f'AgAC{n}', 'file_unique_id': f'u{n}', 'width': 800}


def says(kind='work', when='any', risk='none'):
    return 'Sure: ' + json.dumps({'kind': kind, 'when': when, 'risk': risk, 'about': 'a tired man at a desk'})


@only_own_tests
class Store(memes.Base):
    def setUp(self):
        super().setUp()
        meme_channel.put('channel', '@my_memes', self.db)
        self.sent = []

    def go(self, now):
        return meme_channel.run(lambda target, place, text: self.sent.append((target, place)) or True, self.db, str(self.products), now)

    def test_a_thousand_photos_cost_no_room_and_few_answers(self):
        answers = [meme_store.quiet_reply(meme_store.keep(photo(n), self.db), self.db) for n in range(1000)]
        self.assertEqual(meme_channel.counts(self.db)['waiting'], 1000)
        self.assertEqual(meme_channel.waiting_bytes(self.db), 0)
        self.assertFalse((self.products / '.memes').exists())
        self.assertEqual(sum('text' in a for a in answers), 21)          # the first and every 50th
        self.assertEqual(meme_store.keep(photo(5), self.db), 'duplicate')
        self.assertNotIn('text', meme_store.quiet_reply('duplicate', self.db))

    def test_never_posted_before_an_ai_has_looked(self):
        meme_store.keep(photo(1), self.db)
        self.assertEqual(self.go(NINE), 'empty')
        self.assertEqual(meme_store.look(self.db, lambda _f: b'jpg', lambda _d: says()), 1)
        self.assertEqual(self.go(NINE), 'posted')
        self.assertEqual(self.sent, [('@my_memes', 'tg:AgAC1')])

    def test_the_hour_chooses_and_the_subject_changes(self):
        for n, (kind, when) in enumerate((('food', 'night'), ('work', 'morning'), ('work', 'morning'), ('study', 'any'))):
            meme_store.keep(photo(n), self.db, NINE + dt.timedelta(seconds=n))
            meme_store.look(self.db, lambda _f: b'x', lambda _d, a=(kind, when): says(*a))
        self.assertEqual(self.go(NINE), 'posted')
        self.assertEqual(self.go(NINE + dt.timedelta(hours=2)), 'later')
        self.assertEqual(self.go(NINE + dt.timedelta(hours=4)), 'posted')
        self.assertEqual(self.go(NINE + dt.timedelta(hours=11)), 'posted')
        self.assertEqual([p for _t, p in self.sent], ['tg:AgAC1', 'tg:AgAC3', 'tg:AgAC0'])

    def test_a_risky_one_waits_for_the_owner(self):
        meme_store.keep(photo(1), self.db)
        meme_store.look(self.db, lambda _f: b'x', lambda _d: says(risk='hate'))
        self.assertEqual(self.go(NINE), 'empty')
        self.assertIn('/memes release', meme_channel.status_text(self.db, NINE))
        self.assertEqual(meme_store.release(self.db), 1)
        self.assertEqual(self.go(NINE), 'posted')

    def test_an_answer_out_of_form_is_asked_again_not_guessed(self):
        meme_store.keep(photo(1), self.db)
        for bad in (None, 'I cannot see it', '{"kind":"work"}', '{broken', '{"kind":"work","when":"now","risk":"none"}'):
            self.assertEqual(meme_store.look(self.db, lambda _f: b'x', lambda _d, b=bad: b), 0)
        self.assertEqual(meme_store.look(self.db, lambda _f: None, lambda _d: says()), 0)
        self.assertEqual(meme_store.read_answer(says(kind='space travel'))['kind'], 'other')

    def test_it_goes_out_by_its_id(self):
        calls = []
        with mock.patch('telegram_inbox._call', lambda token, method, fields: calls.append((method, fields)) or {'ok': True, 'result': {'message_id': 31}}):
            self.assertEqual(31, meme_store.send('t', '@my_memes', 'tg:AgAC7'))
        self.assertEqual(calls[0][0], 'sendPhoto')
        self.assertEqual((calls[0][1]['chat_id'], calls[0][1]['photo']), ('@my_memes', 'AgAC7'))
        with mock.patch('telegram_inbox._call', lambda *_a: {'ok': False}):
            self.assertFalse(meme_store.send('t', '@my_memes', 'tg:AgAC7'))

    def test_the_plugin_keeps_a_photo_without_downloading(self):
        import tg_memes
        meme_channel.put('mode', True, self.db)
        ctx = {'message': {'photo': [dict(photo(1), width=90, file_id='small'), photo(1)]}, 'db_path': self.db, 'chat_id': memes.SAMPLE_CHAT_ID,
               'download_file': lambda *a, **k: self.fail('no download needed'), 'now': NINE}
        self.assertIn('save chesanu', tg_memes.handle('', ctx)['text'])
        with meme_channel.connect(self.db) as conn:
            self.assertEqual(conn.execute('SELECT file FROM meme_queue').fetchone()[0], 'tg:AgAC1')


if __name__ == '__main__':
    unittest.main()
