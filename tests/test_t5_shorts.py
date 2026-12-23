"""T5-C: moving video, 30 January scripts, one video a day in the owner's chat; ffmpeg and Telegram are fakes."""
import datetime as dt
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import gumroad_autolist as auto
import guardrails
import mockups
import short_scripts
import tg_shorts
from tests.test_cxld_video import fake_ffmpeg
from tests.test_cxcd_listing import ReadyPacksFixture, CHAT

NOW = dt.datetime(2026, 12, 24, 6, tzinfo=dt.timezone.utc)
ENV = {'SHORT_VIDEO_FFMPEG': '/bin/sh', 'SHORT_VIDEO_FPS': '2'}
KEYS = ('hook', 'on_screen', 'caption', 'hashtags')


class Scripts(unittest.TestCase):
    def test_thirty_january_scripts_pass_every_gate_unchanged(self):
        rows = short_scripts.january()
        self.assertEqual(len(rows), 30)
        self.assertEqual(len({r['hook'] for r in rows}), 30)
        self.assertEqual({r['topic'] for r in rows}, {'budget', 'debt', 'resume', 'habits', 'study', 'business'})
        for row in rows:
            script = {k: row[k] for k in KEYS}
            self.assertEqual(short_scripts.gate(script), script, row['key'])
            self.assertEqual((len(row['on_screen']), len(row['hashtags'])), (3, 5), row['key'])

    def test_topic_season_and_no_repeat(self):
        jan = dt.date(2027, 1, 5)
        first = short_scripts.for_topic('ATS Resume Bundle', jan)
        self.assertEqual(first['key'], 'resume-1')
        self.assertEqual(short_scripts.for_topic('ATS Resume Bundle', jan, ['resume-1'])['key'], 'resume-2')
        self.assertIsNone(short_scripts.for_topic('ATS Resume Bundle', dt.date(2027, 3, 1)))
        self.assertIsNone(short_scripts.for_topic('Wall art', jan))


class Switch(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db = str(Path(temp.name) / 'robot.db')
        guardrails.connect(self.db).close()
        self.enterContext(patch.dict(os.environ, TELEGRAM_CHAT_ID=CHAT))

    def test_off_by_default_and_owner_only(self):
        self.assertFalse(tg_shorts.is_on(self.db))
        self.assertIsNone(tg_shorts.daily(self.db, NOW, (self.fail, self.fail)))
        ctx = {'chat_id': CHAT, 'db_path': self.db, 'now': NOW}
        self.assertIsNone(tg_shorts.handle('/shorts daily on', dict(ctx, chat_id='99')))
        for text in ('/shorts', '/shorts daily on', '/shorts', 'shorts daily off', '/shorts daily off'):
            reply = tg_shorts.handle(text, ctx)['text']
            self.assertLessEqual(len(reply.splitlines()), 5)
            self.assertEqual(reply.count('Next:'), 1)
        self.assertFalse(tg_shorts.is_on(self.db))


@unittest.skipUnless(mockups.available(), 'Pillow and Poppler required')
class Daily(ReadyPacksFixture):
    PACKS = ((51, 'sheets'), (52, 'resume'))

    def setUp(self):
        super().setUp()
        for aid, _kind in self.PACKS:
            with auto.connect(self.db) as conn:
                conn.execute('INSERT INTO gumroad_attempts VALUES(?,?,?,?,?,?,?,?)',
                             (aid, 1, '2026-12-20', 'listed', f'p{aid}', f'https://gumroad.com/l/pack-{aid}', 'x', 'Pack'))
        self.videos = []

    def video(self, path, caption):
        self.assertTrue(Path(path).is_file())
        self.videos.append(caption)
        return True

    def day(self, n):
        return tg_shorts.daily(self.db, NOW + dt.timedelta(days=n), (self.video, self.fail), str(self.products), ENV, fake_ffmpeg)

    def test_one_a_day_other_product_other_words_and_ready_caption(self):
        auto.put(tg_shorts.SWITCH, True, self.db)
        got = [self.day(0), self.day(0), self.day(1), self.day(2)]
        self.assertEqual(got[1], None)
        self.assertEqual({got[0], got[2]}, {51, 52})
        self.assertEqual(len(self.videos), 3)
        self.assertEqual(len({c.splitlines()[0] for c in self.videos}), 3)
        for caption in self.videos:
            self.assertLessEqual(len(caption), 1024)
            self.assertEqual(sum(w.startswith('#') for w in caption.split()), 5)
            self.assertIn('utm_source=video', caption)

    def test_now_command_and_no_ffmpeg_reason(self):
        ctx = dict(self.ctx, now=NOW, send_video=self.video, env=ENV, ffmpeg_runner=fake_ffmpeg)
        self.assertIn('✅', tg_shorts.handle('/shorts 51 now', ctx)['text'])
        self.assertEqual(len(self.videos), 1)
        reply = tg_shorts.handle('/shorts 51 now', dict(ctx, env={'PATH': ''}))['text']
        self.assertIn('ffmpeg', reply)
        self.assertEqual(len(self.videos), 1)
        self.assertIn('listed kaadu', tg_shorts.handle('/shorts 99 now', ctx)['text'])


if __name__ == '__main__':
    unittest.main()
