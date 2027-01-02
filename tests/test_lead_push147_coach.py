"""Lead push147, 3 January 2027: the meme channel looked at like a professional. The page is written like Telegram's own (read that day)."""
import datetime as dt
import unittest

import meme_channel
import meme_coach
import meme_store
from tests import test_cuc1_memes as memes
from tests.only_own import only_own_tests
from tests.test_lead_push146_memes import NINE, photo, says


def page(followers, rows):
    """rows = [(post, views, [reaction counts])]"""
    return ('<div class="tgme_header_counter">%s subscribers</div>' % followers + ''.join(
        '<div class="tgme_widget_message js-widget_message" data-post="My_Memes/%d"><div class="tgme_widget_message_reactions js-message_reactions before_footer">%s</div>'
        '<a href="https://t.me/my_memes/%d"><time datetime="2026-12-09T03:45:00+00:00">09:15</time></a><span class="tgme_widget_message_views">%s</span></div>'
        % (n, ''.join('<span class="tgme_reaction%s"><i class="emoji" style="background:url(//telegram.org/img/emoji/40/F09F9882.png)"><b>\U0001f602</b></i>%s</span>'
                      % (' tgme_reaction_paid' if not k else '', c) for k, c in enumerate(likes)), n, views) for n, views, likes in rows)).encode()


@only_own_tests
class Coach(memes.Base):
    def setUp(self):
        super().setUp()
        meme_channel.put('channel', '@my_memes', self.db)
        self.net = []

    def read(self, body, now=NINE, status=200):
        return meme_coach.daily(self.db, now, lambda url: self.net.append(url) or (status, 'text/html', body))

    def fill(self, rows, now=NINE):
        """rows = [(post, kind, views, likes)], all sent two days before now"""
        with meme_coach.connect(self.db) as conn:
            conn.executemany('INSERT INTO meme_results VALUES(?,?,?,?,?,?)',
                             [(n, kind, 'night', meme_channel._stamp(now - dt.timedelta(days=2)), v, r) for n, kind, v, r in rows])

    def test_the_page_is_read_like_telegram_writes_it(self):
        followers, posts = meme_coach.read(page('1.28K', [(7, '990', ['3', '12']), (8, '1.47M', [])]).decode(), '@my_memes')
        self.assertEqual((followers, posts), (1280, {7: (990, 15), 8: (1470000, 0)}))
        self.assertEqual(meme_coach.read('<html>private</html>', '@my_memes'), (None, {}))
        self.assertEqual(meme_coach.read(page('5', [(7, '9', [])]).decode(), '@other')[1], {})

    def test_once_a_day_and_a_dead_line_stops_nothing(self):
        def dead(_url):
            raise OSError('no line')
        self.assertFalse(meme_coach.daily(self.db, NINE, dead))
        self.assertFalse(self.read(page('5', [])))                       # the same day: not again
        self.assertTrue(self.read(page('5', []), NINE + dt.timedelta(days=1)))
        self.assertEqual(self.net, ['https://t.me/s/my_memes'])

    def test_too_few_posts_decide_nothing(self):
        self.fill([(n, 'work', 100, 9) for n in range(5)] + [(n, 'food', 1, 0) for n in range(5, 11)])
        self.assertEqual(meme_coach.averages('kind', self.db, NINE), [])
        self.assertEqual(meme_coach.liking(self.db, NINE), {})

    def test_what_people_like_goes_first_and_every_fifth_tries_another(self):
        self.fill([(n, 'food', 20, 0) for n in range(6)] + [(n, 'work', 20, 4) for n in range(6, 12)])
        self.assertEqual(meme_coach.liking(self.db, NINE), {'work': 0, 'food': 1})
        for n, kind in enumerate(('food', 'work')):
            meme_store.keep(photo(n), self.db, NINE + dt.timedelta(seconds=n))
            meme_store.look(self.db, lambda _f: b'x', lambda _d, k=kind: says(k))
        sent = []
        meme_channel.run(lambda _t, place, _x: sent.append(place) or 77, self.db, str(self.products), NINE)
        self.assertEqual(sent, ['tg:AgAC1'])                             # work, though food came earlier
        with meme_coach.connect(self.db) as conn:
            self.assertEqual(conn.execute('SELECT kind, part FROM meme_results WHERE post=77').fetchone(), ('work', 'morning'))
        self.fill([(100, 'work', 1, 0)])
        self.assertEqual(meme_coach.liking(self.db, NINE), {})           # 14 posts so far: the fifteenth tries something else

    def test_sunday_report(self):
        sunday = dt.datetime(2026, 12, 13, 3, 45, tzinfo=dt.timezone.utc)
        self.fill([(n, 'food', 20, 0) for n in range(6)] + [(n, 'work', 20, 4) for n in range(6, 12)], sunday)
        self.read(page('40', []), sunday - dt.timedelta(days=3))
        self.read(page('52', [(6, '30', ['5'])]), sunday)
        import message_diet
        with message_diet.connect(self.db) as conn:
            said = [t for (t,) in conn.execute('SELECT text FROM message_events')]
        self.assertEqual(len(said), 1)
        self.assertIn('52 followers (+12', said[0])
        self.assertIn('Baaga nachindi: work', said[0])
        self.assertLessEqual(len(said[0].split('\n')), 6)

    def test_private_channel_is_said(self):
        self.read(b'<html>nothing</html>')
        self.assertIn('private', meme_coach.text(self.db, NINE))

    def test_share_button(self):
        self.assertEqual(meme_coach.button('@my_memes')['inline_keyboard'][0][0]['url'], 'https://t.me/share/url?url=https://t.me/my_memes')


if __name__ == '__main__':
    unittest.main()
