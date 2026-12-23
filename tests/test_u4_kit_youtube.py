"""U4-D and U4-E: the channel kit goes out once with true words; YouTube gets ONE test video before anything daily. Fake API only."""
import datetime as dt
import io
import os
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch

import cowork_gate
import gumroad_autolist as auto
import mockups
import sell_ready
import social_art
import social_kit
import tg_listed
import tg_youtube
import youtube_upload as yt
from tests.test_cxld_video import FakeYouTube
from tests.test_u4_week import Base, CHAT, NOW


class Kit(Base):
    def setUp(self):
        super().setUp()
        self.ctx['send_document'] = lambda path, caption='': self.log.append(('file', path, Path(path).stat().st_size)) or True

    @unittest.skipUnless(mockups.available(), 'Pillow required')
    def test_sizes_and_sent_once(self):
        from PIL import Image, ImageChops
        self.live()
        reply = self.say('/week kit')
        self.assertIn('✅', reply)
        files = [m for m in self.log if m[0] == 'file']
        self.assertEqual(len(files), 2)
        self.assertTrue(all(size < 6 * 1024 * 1024 for _f, _p, size in files))
        count = len(self.log)
        self.assertIn('kit again', self.say('/week kit'))
        self.assertEqual(len(self.log), count)
        self.say('/week kit again')
        self.assertEqual(len(self.log), 2 * count)
        with tempfile.TemporaryDirectory() as folder:
            a, b = Path(folder) / 'a.png', Path(folder) / 'b.png'
            social_art.banner(a)
            social_art.banner(b, name=' ', line=' ', small=' ')
            with Image.open(a) as one, Image.open(b) as two:
                self.assertEqual(one.size, (2560, 1440))
                box = ImageChops.difference(one, two).getbbox()          # where the words are
            self.assertTrue(box[0] >= 507 and box[1] >= 508 and box[2] <= 2053 and box[3] <= 931, box)
            with Image.open(social_art.round_picture(a)) as mark:
                self.assertEqual(mark.size, (800, 800))

    def test_words_are_true_and_fit_the_boxes(self):
        for live in (False, True):
            if live:
                self.live()
            texts = dict(social_kit.texts(self.db))
            self.assertEqual(sum(k.startswith('Playlist') for k in texts), 3)
            self.assertLessEqual(len(texts['Instagram bio']), 150)
            self.assertLessEqual(len(texts['YouTube description']), 1000)
            self.assertEqual(live, 'free pages' in ' '.join(texts.values()).lower())
            for text in texts.values():
                self.assertFalse(sell_ready.check_money_text(text))
                for line in text.splitlines():
                    if line and 'http' not in line:
                        self.assertEqual(cowork_gate.sentence_problems(line.lstrip('- ')), [], line)
        self.assertEqual(len({n for n, _ in social_kit.NAMES}), 5)


class Public:
    """YouTube's public embed address: code 200 or an error code."""
    def __init__(self, code):
        self.code, self.calls = code, 0

    def __call__(self, request, timeout=None):
        self.calls += 1
        if self.code != 200:
            raise urllib.error.HTTPError(request.full_url, self.code, 'x', {}, io.BytesIO())
        return io.BytesIO(b'{"title": "x"}')


class OneTestVideo(Base):
    def setUp(self):
        super().setUp()
        self.enterContext(patch.object(tg_listed, 'get_listed', side_effect=lambda aid, db=None: {'id': aid, 'url': f'https://example.gumroad.com/l/p{aid}'}))
        self.enterContext(patch('gumroad_samples.lead_link', return_value=''))
        self.video = Path(self.db).with_name('v.mp4')
        self.video.write_bytes(b'\0' * 100)

    def tube(self, text):
        reply = tg_youtube.handle(text, dict(self.ctx))['text']
        self.assertLessEqual(len(reply.splitlines()), 5)
        self.assertEqual(reply.count('Next:'), 1)
        return reply

    def upload(self, aid, days):
        network = FakeYouTube()
        got = yt.upload_short(aid, self.video, 'Weekly Planner', self.db, NOW + dt.timedelta(days=days), client=yt.Client('i', 's', 'r', opener=network))
        return got, len(network.calls)

    def later(self, hours, code):
        return yt.check_test(self.db, NOW + dt.timedelta(hours=hours), Public(code))

    def test_one_video_then_public_then_the_owner_says_yes_again(self):
        self.assertIn('okka test video', self.tube('/youtube on'))
        self.assertEqual(self.upload(1, 0)[0][0], 'done')
        self.assertEqual(self.upload(2, 1)[0][0], 'skipped')             # nothing before the answer
        self.assertEqual(self.later(23, 200), '')
        self.assertEqual(self.later(25, 503), '')                        # no clear answer: ask again later
        self.assertEqual(self.later(26, 200), 'public')
        self.assertFalse(yt.is_on(self.db))
        self.assertEqual(self.upload(2, 2), (('skipped', 'YouTube OFF (/youtube on)'), 0))
        self.tube('/youtube on')
        self.assertEqual([self.upload(2, 2)[0][0], self.upload(3, 2)[0][0], self.upload(3, 3)[0][0]], ['done', 'skipped', 'done'])

    def test_locked_means_off_and_upload_by_hand(self):
        self.tube('/youtube on')
        self.upload(1, 0)
        self.assertEqual(self.later(25, 401), 'locked')
        self.assertIn('/week on', self.tube('/youtube on'))
        self.assertFalse(yt.is_on(self.db))
        yt.set_on(True, self.db)                                         # even a switch left ON uploads nothing
        self.assertEqual(self.upload(2, 3)[1], 0)
        self.assertIn('okka test video', self.tube('/youtube test'))
        self.assertEqual(self.upload(2, 3)[0][0], 'done')

    def test_no_network_in_a_test_database_and_off_by_default(self):
        self.assertFalse(yt.is_on(self.db))
        self.assertEqual(yt.check_test(self.db, NOW), '')
        self.assertIn('OFF', self.tube('/youtube status'))


if __name__ == '__main__':
    unittest.main()
