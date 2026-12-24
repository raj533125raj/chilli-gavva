"""U4-F to J: picture sets, loops, QR, ready texts, answers and learning from views. No network, no ffmpeg."""
import re
import tempfile
import unittest
from pathlib import Path

import channel_plan
import mockups
import social_plan
import social_qr
import social_sets
import social_texts
import social_week as week
import tg_insta
from tests.test_u4_week import Base, NOW



class Words(Base):
    def setUp(self):
        super().setUp()
        self.ctx['send_document'] = lambda path, caption='': self.log.append(('file', path, Path(path).stat().st_size)) or True

    def test_every_public_text_passes_the_gates(self):
        self.assertEqual(social_texts.problems(), [])
        self.assertEqual((len(social_texts.FACEBOOK_POSTS), len(social_texts.LINKEDIN), len(social_texts.INVITES), len(social_texts.GROUPS),
                          len(social_texts.ANSWERS)), (14, 5, 10, 5, 40))
        self.assertLessEqual(max(len(a) for _w, _q, a in social_texts.ANSWERS), 170)

    def test_no_link_to_a_place_that_does_not_exist(self):
        self.say('/week linkedin')
        self.assertEqual(len(self.log), 4)                   # the fifth needs the website
        self.assertNotIn('{', str(self.log))
        self.assertNotRegex(str(self.log), 'http')
        self.assertIn('link inka ledu', self.say('/week invite'))
        self.live()
        self.log.clear()
        self.say('/week linkedin')
        self.assertEqual(len(self.log), 5)
        self.assertIn('utm_source=linkedin', str(self.log))

    def test_answers(self):
        self.live()
        self.say('/week answers')
        self.assertEqual(sum(m[1].count('❓') for m in self.log), 40)
        self.log.clear()
        self.say('/week answers is it free?')
        self.assertIn('free to print', self.log[0][1])
        self.assertIn('ledu', self.say('/week answers qqqq'))

    def test_too_early_then_more_of_what_works(self):
        self.live()
        week.plan_pack(self.db, NOW)
        for r in week.rows(self.db):
            week._set(r['no'], self.db, state='sent')
        self.assertIn('too early', self.say('/week seen 3 1200'))
        self.assertEqual(week.rows(self.db, 'no=3')[0]['views'], 1200)
        self.say('/week seen 3 1.2k')
        self.assertEqual(week.rows(self.db, 'no=3')[0]['views'], 1200)
        self.assertIn('inka pampaledu', self.say('/week seen 20 5'))
        kinds = {r['no']: r['kind'] for r in week.rows(self.db)}
        for no, kind in kinds.items():
            reply = self.say(f"/week seen {no} {900 if kind == 'tips' else 100}")
        self.assertIn('3 tips', reply)
        self.assertEqual(week.winner(self.db), 'tips')
        import datetime as dt
        week.plan_pack(self.db, NOW + dt.timedelta(days=7))
        fresh = [r['kind'] for r in week.rows(self.db, 'pack=2')]
        self.assertEqual(fresh.count('tips'), 5, fresh)
        got = [r['entry'] for r in week.rows(self.db)]
        topics = [social_plan.PLAN[n - 1]['topic'] for n in got]
        self.assertEqual(len(set(got)), 14)
        self.assertTrue(all(a != b for a, b in zip(topics, topics[1:])))

    def test_no_winner_without_a_clear_difference(self):
        week.plan_pack(self.db, NOW)
        for r in week.rows(self.db):
            week._set(r['no'], self.db, state='sent', views=100 + r['no'])
        self.assertEqual(week.winner(self.db), '')


class Code(unittest.TestCase):
    def test_known_qr_code(self):
        """Read back once with the Mac's own QR reader for versions 1 to 9 (24 Dec 2026); here: the fixed shape and a stored result."""
        import hashlib
        rows = social_qr.matrix('https://t.me/chilligavvaplanners')
        self.assertEqual(len(rows), 29)
        self.assertEqual(hashlib.sha1(''.join(map(str, sum(rows, []))).encode()).hexdigest(), QR)
        with self.assertRaises(ValueError):
            social_qr.matrix('x' * 400)


QR = 'b1e4b1d665b84af27460c95c6c7cc47c7de95b55'


@unittest.skipUnless(mockups.available(), 'Pillow and Poppler required')
class Pictures(Base):
    def test_thirty_sets_in_a_good_order(self):
        rows = social_sets.order()
        self.assertEqual([r[0] for r in rows], list(range(1, 31)))
        self.assertEqual(len({r[1] for r in rows}), 30)
        self.assertEqual([r[0] for r in rows if r[2]], [4, 11, 18, 25])
        topics = [social_plan.PLAN[r[1] - 1]['topic'] for r in rows]
        self.assertTrue(all(a != b for a, b in zip(topics, topics[1:])), topics)

    def test_week_of_sets_once(self):
        self.live()
        albums = []
        self.ctx['send_media_group'] = lambda paths, caption='': albums.append((len(paths), caption)) or True
        import social_sets as s
        one = s.make_set
        calls = []
        s.make_set = lambda entry, folder, site: calls.append(entry) or (one(entry, folder, site) if len(calls) == 1 else (['p'] * 5, 'c #a #b #c #d #e'))
        try:
            reply = tg_insta.handle('/insta week', self.ctx)['text']
            tg_insta.handle('/insta week', self.ctx)
        finally:
            s.make_set = one
        self.assertIn('7 Instagram sets', reply)
        self.assertEqual((len(albums), len(set(calls))), (14, 14))
        self.assertTrue(all(count == 5 and len(caption) <= 1024 for count, caption in albums))
        self.assertEqual(len(re.findall(r'#\w', albums[0][1])), 5)

    def test_sizes_of_set_loop_and_pin(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as folder:
            paths, _caption = social_sets.make_set(6, folder, site=False)
            for path in paths:
                with Image.open(path) as image:
                    self.assertEqual(image.size, (1080, 1350))
            clip = social_plan.clip(social_plan.entry(2))
            for name in ('a.gif', 'a.webp'):
                path = Path(social_sets.loop(clip, Path(folder) / name, fps=2))
                self.assertLess(path.stat().st_size, social_sets.LOOP_MAX)
                with Image.open(path) as image:
                    self.assertTrue(6 <= image.n_frames <= 12)           # equal pictures are stored once
            with Image.open(social_sets.pin_still(clip, Path(folder) / 'p.jpg')) as image:
                self.assertEqual(image.size, (1000, 1500))

    def test_channel_post_shows_the_real_page(self):
        with tempfile.TemporaryDirectory() as folder:
            for slug in ('bill-list', 'packing-list'):
                item = dict(kind='free', n=1, text='Free: Page. One line about it.', link=f'https://x.example/printables/{slug}/', picture='')
                from unittest.mock import patch
                with patch('channel_art.tool_card', side_effect=AssertionError):
                    self.assertEqual(len(channel_plan.images(item, folder)), 1)


if __name__ == '__main__':
    unittest.main()
