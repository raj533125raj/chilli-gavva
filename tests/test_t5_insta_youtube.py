"""T5-D and T5-E: the Instagram album (tip first, product last) and /youtube status with ONE missing thing."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import os

import gumroad_autolist as auto
import mockups
import tg_insta
import tg_youtube
import youtube_upload
from tests.test_cxcd_listing import ReadyPacksFixture, CHAT


@unittest.skipUnless(mockups.available(), 'Pillow and Poppler required')
class Insta(ReadyPacksFixture):
    PACKS = ((51, 'sheets'), (52, 'resume'))

    def test_album_of_five_and_nothing_for_unlisted(self):
        from PIL import Image
        with auto.connect(self.db) as conn:
            conn.execute("INSERT INTO gumroad_attempts VALUES(52,1,'2026-12-20','listed','p','https://gumroad.com/l/pack-52','x','P')")
        sent = []

        def size(path):
            with Image.open(path) as picture:
                return picture.size

        def album(paths, caption=''):
            sent.append(([Path(p).name for p in paths], [size(p) for p in paths], caption))
            return True
        ctx = dict(self.ctx, send_media_group=album)
        reply = tg_insta.handle('/insta 52', ctx)['text']
        self.assertIn('✅', reply)
        names, sizes, caption = sent[0]
        self.assertEqual(names, [f'insta-{n}.png' for n in range(1, 6)])
        self.assertEqual(set(sizes), {(1080, 1350)})
        self.assertLessEqual(len(caption), 1024)
        self.assertEqual(sum(w.startswith('#') for w in caption.split()), 5)
        self.assertNotIn('http', caption)
        self.assertLess(caption.index('Steps:'), caption.index('Ready-made file'))
        self.assertIn('cheyalenu', tg_insta.handle('/insta 51', ctx)['text'])       # not listed
        self.assertEqual(len(sent), 1)
        self.assertIsNone(tg_insta.handle('/insta 52', dict(ctx, chat_id='99')))
        self.assertIsNone(tg_insta.handle('/instagram status', ctx))
        for text in (reply, tg_insta.handle('/insta', ctx)['text']):
            self.assertLessEqual(len(text.splitlines()), 5)
            self.assertEqual(text.count('Next:'), 1)

    def test_every_topic_has_a_true_tip(self):
        import short_scripts
        for title in ('Budget Sheet', 'Debt Payoff Tracker', 'Resume Kit', 'Weekly Planner', 'Student Plan', 'Freelancer Log',
                      'Pet Expense Tracker', 'Wedding Checklist'):
            for aid in range(4):
                tip, steps, _tags = tg_insta.tip_for(title, aid)
                self.assertTrue(short_scripts._ok(tip), tip)
                self.assertIn(len(steps), (0, 3))


class YouTube(unittest.TestCase):
    def test_one_missing_thing_at_a_time(self):
        with tempfile.TemporaryDirectory() as folder:
            db, env = str(Path(folder) / 'robot.db'), {}
            for name in youtube_upload.SECRETS:
                text = youtube_upload.status_text(db, env)
                self.assertEqual([s for s in youtube_upload.SECRETS if s in text], [name])
                self.check(text)
                env[name] = 'fake'
            self.assertIn('/youtube on', self.check(youtube_upload.status_text(db, env)))
            youtube_upload.set_on(True, db)
            self.assertIn('ON', self.check(youtube_upload.status_text(db, env)))
            with patch.dict(os.environ, {'TELEGRAM_CHAT_ID': CHAT}):
                self.check(tg_youtube.handle('/youtube status', {'chat_id': CHAT, 'db_path': db})['text'])

    def check(self, text):
        self.assertLessEqual(len(text.splitlines()), 5, text)
        self.assertEqual(text.count('Next:'), 1, text)
        return text


if __name__ == '__main__':
    unittest.main()
