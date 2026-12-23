"""Lead push139: GitHub has no ffmpeg, so the workflow fetches it only in a run that may send a video."""
import datetime as dt
import re
import unittest
from pathlib import Path
from unittest.mock import patch

import gumroad_autolist as auto
import guardrails
import mockups
import tg_shorts
from tests.test_cxld_video import fake_ffmpeg
from tests.test_cxcd_listing import ReadyPacksFixture

ROOT = Path(__file__).resolve().parents[1]
NOW = dt.datetime(2026, 12, 24, 6, tzinfo=dt.timezone.utc)          # 11:30 in India
NIGHT = dt.datetime(2026, 12, 24, 20, 30, tzinfo=dt.timezone.utc)   # 02:00 in India
TOOL = {'SHORT_VIDEO_FFMPEG': '/bin/sh', 'SHORT_VIDEO_FPS': '2', 'GITHUB_ACTIONS': 'true'}
NO_TOOL = {'PATH': '', 'GITHUB_ACTIONS': 'true'}


@unittest.skipUnless(mockups.available(), 'Pillow and Poppler required')
class VideoToolTests(ReadyPacksFixture):
    PACKS = ((51, 'sheets'),)

    def setUp(self):
        super().setUp()
        with auto.connect(self.db) as conn:
            conn.execute('INSERT INTO gumroad_attempts VALUES(?,?,?,?,?,?,?,?)',
                         (51, 1, '2026-12-20', 'listed', 'p51', 'https://gumroad.com/l/pack-51', 'x', 'Pack'))
        self.videos = []

    def video(self, path, caption):
        self.assertTrue(Path(path).is_file())
        self.videos.append(caption)
        return True

    def daily(self, env, when=NOW):
        return tg_shorts.daily(self.db, when, (self.video, self.fail), str(self.products), env, fake_ffmpeg)

    def test_due_only_when_a_video_may_go_out(self):
        self.assertFalse(tg_shorts.due(self.db, NOW))                      # switch OFF = nothing is fetched
        auto.put(tg_shorts.SWITCH, True, self.db)
        self.assertTrue(tg_shorts.due(self.db, NOW))
        self.assertFalse(tg_shorts.due(self.db, NIGHT))                    # quiet hours
        self.assertEqual(self.daily(TOOL), 51)
        self.assertFalse(tg_shorts.due(self.db, NOW))                      # today's video is out
        self.assertTrue(tg_shorts.due(self.db, NOW + dt.timedelta(days=1)))
        with patch.object(guardrails, 'automation_allowed', return_value=False):   # robot paused
            self.assertFalse(tg_shorts.due(self.db, NOW + dt.timedelta(days=1)))

    def test_a_video_asked_without_the_tool_comes_in_the_next_run_once(self):
        ctx = dict(self.ctx, now=NOW, send_video=self.video, env=NO_TOOL, ffmpeg_runner=fake_ffmpeg)
        reply = tg_shorts.handle('/shorts 51 now', ctx)['text']
        self.assertIn('next round', reply)
        self.assertEqual(reply.count('Next:'), 1)
        self.assertEqual(self.videos, [])
        self.assertTrue(tg_shorts.due(self.db, NOW))                       # the daily switch is still OFF
        self.assertIsNone(self.daily(NO_TOOL))                             # still no tool: the wish stays
        self.assertTrue(tg_shorts.due(self.db, NOW))
        self.assertEqual(self.daily(TOOL), 51)
        self.assertEqual(len(self.videos), 1)
        self.assertFalse(tg_shorts.due(self.db, NOW))
        self.assertIsNone(self.daily(TOOL))
        self.assertEqual(len(self.videos), 1)


class WorkflowTests(unittest.TestCase):
    def test_the_step_is_small_pinned_and_never_stops_the_robot(self):
        text = (ROOT / '.github/workflows/agent.yml').read_text(encoding='utf-8')
        name = '      - name: Get the free video tool when a short video is due\n'
        self.assertEqual(text.count(name), 1)
        step = text.split(name, 1)[1].split('\n      - name: ', 1)[0]
        self.assertIn('continue-on-error: true', step)
        self.assertIn('if python3 tg_shorts.py --due; then', step)
        self.assertRegex(step, r'imageio-ffmpeg==\d+\.\d+\.\d+\n')
        self.assertIn('SHORT_VIDEO_FFMPEG=', step)
        self.assertNotIn('secrets.', step)
        self.assertLess(text.index(name), text.index('- name: Telegram inbox (buttons'))
        self.assertLess(text.index(name), text.index('- name: Gumroad autolist and free traffic'))
        self.assertTrue(re.search(r"__name__ == '__main__'", (ROOT / 'tg_shorts.py').read_text(encoding='utf-8')))


if __name__ == '__main__':
    unittest.main()
