"""U4-C: the weekly video pack: off by default, one table, seven videos with three texts each, never sent twice. No ffmpeg, no network."""
import datetime as dt
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import gumroad_autolist as auto
import guardrails
import mockups
import social_plan
import social_week as week
import tg_shorts
import tg_week

CHAT = '4242'
NOW = dt.datetime(2026, 12, 24, 6, tzinfo=dt.timezone.utc)


def fake_make(clip, path, tool):
    Path(path).write_bytes(b'video')


class Base(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db, self.log = str(Path(temp.name) / 'robot.db'), []
        guardrails.connect(self.db).close()
        self.enterContext(patch.dict(os.environ, TELEGRAM_CHAT_ID=CHAT))
        self.enterContext(patch.object(tg_shorts, 'products', return_value=[]))
        self.answer = True
        self.send = {k: (lambda *a, k=k: self.log.append((k, *a)) or self.answer) for k in ('video', 'text', 'photo')}
        self.ctx = dict(chat_id=CHAT, db_path=self.db, now=NOW, send_video=self.send['video'], send_text=self.send['text'],
                        send_photo=self.send['photo'], env={'SHORT_VIDEO_FFMPEG': '/bin/sh'}, make_video=fake_make)

    def say(self, text, **more):
        reply = tg_week.handle(text, dict(self.ctx, **more))
        if reply is not None:
            lines = reply['text'].splitlines()
            self.assertLessEqual(len(lines), 5, reply)
            self.assertTrue(lines[-1].startswith('Next:') and reply['text'].count('Next:') == 1, reply)
        return reply and reply['text']

    def live(self):
        import site_health
        auto.put(site_health.STATE_KEY, {'state': 'live'}, self.db)


class Rules(Base):
    def test_off_by_default_and_plain_week_stays_the_summary(self):
        self.assertFalse(week.is_on(self.db))
        self.assertIsNone(self.say('/week'))
        self.assertEqual(week.run(self.db, NOW, self.send, '/bin/sh'), [])
        self.assertFalse(tg_shorts.due(self.db, NOW))
        self.assertIsNone(tg_week.handle('/week on', dict(self.ctx, chat_id='1')))
        self.say('/week on')
        self.assertTrue(week.is_on(self.db))
        self.assertTrue(tg_shorts.due(self.db, NOW))         # the workflow fetches the video tool
        self.assertIn('ON', self.say('/week off') and self.say('/week on'))

    def test_whole_plan_in_five_packs_each_video_once(self):
        now, sizes = NOW, []
        while week.pack_due(self.db, now):
            sizes.append(week.plan_pack(self.db, now))
            now += dt.timedelta(days=7)
        got = week.rows(self.db)
        self.assertEqual((sizes, len(got), len({r['entry'] for r in got})), ([7, 7, 7, 7, 2], 30, 30))
        self.assertEqual((got[0]['day'], got[-1]['day']), ('2026-12-26', '2027-01-24'))
        self.assertTrue(week.finished(self.db))
        self.assertEqual(week.plan_pack(self.db, now), 0)

    def test_the_name_in_the_help_list_is_always_answered(self):
        self.assertIn('/week on', self.say('/weekpack'))

    def test_a_late_start_keeps_dates_in_the_future(self):
        week.plan_pack(self.db, NOW + dt.timedelta(days=20))
        self.assertEqual(week.rows(self.db)[0]['day'], '2027-01-14')
        self.assertFalse(week.pack_due(self.db, NOW + dt.timedelta(days=20)))

    def test_without_the_tool_it_waits_for_the_next_run(self):
        self.say('/week on')
        with patch('tools.short_video.ffmpeg_path', return_value=None):
            self.assertIn('next round', self.say('/week videos'))
            self.assertEqual(week.run(self.db, NOW, self.send), [])
        self.assertTrue(auto.get(week.WANTED, None, self.db))
        self.assertEqual(self.log, [])


@unittest.skipUnless(mockups.available(), 'Pillow and Poppler required')
class Sending(Base):
    def test_table_then_seven_videos_with_three_copy_texts(self):
        self.live()
        self.say('/week on')
        self.assertEqual(week.run(self.db, NOW, self.send, '/bin/sh', make=fake_make), list(range(1, 8)))
        kinds = [k for k, *_ in self.log]
        self.assertEqual(kinds, ['photo'] + ['video', 'text', 'text', 'text'] * 7 + ['text'])
        for n in range(7):
            video, title, text, tags = self.log[1 + 4 * n:5 + 4 * n]
            row = social_plan.entry(n + 1)
            self.assertIn(f'Video {n + 1} ', video[2])
            self.assertEqual(title[1], row['title'])
            self.assertLessEqual(len(title[1]), 100)
            self.assertIn(f'utm_source=video&utm_medium=social&utm_campaign=day{n + 1:02d}', text[1])
            self.assertEqual(sum(w.startswith('#') for w in text[1].split()), 5)
            self.assertEqual(len(tags[1].split(', ')), 5)
        self.assertEqual(self.log[-1][1].count('Next:'), 1)
        self.assertIn('7 kotha videos', week.evening_line(self.db))
        week.mark_reported(self.db)
        self.assertEqual(week.evening_line(self.db), '')
        self.assertEqual(week.run(self.db, NOW, self.send, '/bin/sh', make=fake_make), [])      # not twice
        self.assertIn('7 videos', self.say('/week done'))
        self.assertIn('Schedule ayinavi 7', self.say('/week'))

    def test_site_down_promises_nothing_free_and_gives_no_link(self):
        for number in range(1, 31):
            ready = week.prepare({'entry': number}, self.db)
            words = ' '.join([ready['title'], ready['text'], *ready['clip'].texts()]).lower()
            self.assertNotRegex(words, r'\bfree\b|http|\blink\b', number)

    def test_a_sheet_day_needs_a_product_or_becomes_its_stand_in(self):
        self.live()
        number = next(n for n in range(1, 31) if social_plan.entry(n)['kind'] == 'sheet')
        ready = week.prepare({'entry': number}, self.db)
        self.assertEqual(ready['title'], social_plan.entry(number)['other']['title'])
        with tempfile.TemporaryDirectory() as folder:
            from tests.test_u4_kinds import workbook
            path = workbook(Path(folder), 'budget')
            with patch.object(week, 'product', return_value=(5, 'https://gumroad.com/l/x?utm_source=video', path)):
                ready = week.prepare({'entry': number}, self.db)
        self.assertEqual((ready['kind'], ready['title']), ('sheet', social_plan.entry(number)['title']))
        self.assertIn('https://gumroad.com/l/x', ready['text'])

    def test_time_budget_skip_send_and_a_lost_video(self):
        self.live()
        week.plan_pack(self.db, NOW)
        ticks = iter(range(0, 10000, 90))
        self.assertEqual(week.deliver(self.send, 'x', self.db, None, NOW, fake_make, lambda: next(ticks)), [1, 2])
        self.say('/week skip 3')
        self.answer = False                                  # Telegram did not confirm
        ticks = iter([0, 1, 9999])
        self.assertEqual(week.deliver(self.send, 'x', self.db, None, NOW, fake_make, lambda: next(ticks)), [])
        self.assertEqual([r['state'] for r in week.rows(self.db)][:5], ['sent', 'sent', 'skip', 'uncertain', 'planned'])
        self.answer = True
        self.assertIn('/week send 4', self.say('/week status'))
        self.say('/week send 4')
        self.assertNotIn('uncertain', {r['state'] for r in week.rows(self.db)})
        self.assertEqual(sum('Video 3 ' in str(m) for m in self.log), 0)
        self.assertIn('ledu', self.say('/week skip 99'))

    def test_help_pictures(self):
        self.say('/week help')
        self.assertEqual([k for k, *_ in self.log], ['photo', 'photo'])


if __name__ == '__main__':
    unittest.main()
