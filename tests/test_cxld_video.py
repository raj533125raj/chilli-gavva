"""CXLD-1/2: short vertical videos from real pages (ffmpeg when present) and owner-switched YouTube uploads."""
import datetime as dt
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import gumroad_autolist as auto
import mockups
import telegram_inbox as inbox
import tg_listed
import youtube_upload
from marketing import captain, team
from tests.test_cxcd_listing import ReadyPacksFixture, CHAT
from tools import short_video

NOW = dt.datetime(2026, 11, 26, 7, tzinfo=dt.timezone.utc)
YT_ENV = {name: 'fake-' + name.lower() for name in youtube_upload.SECRETS}


class Plan(unittest.TestCase):
    def test_length_always_12_to_20_seconds(self):
        for pages in range(0, 6):
            seconds = short_video.plan(pages)
            self.assertTrue(12 <= sum(seconds) <= 20, (pages, seconds))
        self.assertEqual(short_video.plan(3), [2.5, 3.5, 3.5, 3.5, 3.0])

    def test_ffmpeg_path_from_env_or_none(self):
        self.assertEqual(short_video.ffmpeg_path({'SHORT_VIDEO_FFMPEG': '/no/such/ffmpeg'}), '')


def caption_tags(out):
    return len([w for w in (out / 'caption.txt').read_text().split() if w.startswith('#')])


class Response(io.BytesIO):
    def __init__(self, payload=b'', headers=None):
        super().__init__(payload if isinstance(payload, bytes) else json.dumps(payload).encode())
        self.headers = headers or {}
        self.status = 200


class FakeYouTube:
    def __init__(self, fail_put=False):
        self.calls, self.fail_put = [], fail_put

    def __call__(self, request, timeout=None):
        self.calls.append((request.get_method(), request.full_url, request.data))
        if request.full_url == youtube_upload.TOKEN_URL:
            return Response({'access_token': 'access'})
        if request.full_url == youtube_upload.UPLOAD_URL:
            return Response(b'', {'Location': 'https://www.googleapis.com/upload/youtube/v3/videos?upload_id=abc'})
        if request.get_method() == 'PUT':
            if self.fail_put:
                raise OSError('timeout')
            return Response({'id': 'vid' + str(len(self.calls))})
        raise AssertionError(request.full_url)


def fake_ffmpeg(command, cwd=None, **kwargs):
    """Stand-in for ffmpeg: checks the real command and writes the output file; '-i file' reports a duration."""
    if '-f' in command:
        assert '-an' in command and 'libx264' in command and command[command.index('-f') + 1] == 'image2', command
        pictures = Path(command[command.index('-i') + 1]).parent
        assert len(list(pictures.glob('m-*.jpg'))) >= 12, 'no moving pictures'
        Path(cwd, command[-1]).write_bytes(b'\x00' * 4096)
        return subprocess.CompletedProcess(command, 0, '', '')
    return subprocess.CompletedProcess(command, 1, '', '  Duration: 00:00:16.00, start: 0.000000, bitrate: 900 kb/s\n'
                                                      '    Stream #0:0: Video: h264, yuv420p, 1080x1920, 30 fps\n')


@unittest.skipUnless(mockups.available(), 'Pillow and Poppler required')
class RealPackVideo(ReadyPacksFixture):
    PACKS = ((51, 'sheets'), (52, 'resume'))

    def pack(self, aid=51):
        from marketing import runners
        tg_listed.set_listed(aid, f'https://example.gumroad.com/l/p{aid}', self.db, NOW)
        return runners.pack_dir(aid, {'db_path': self.db, 'products_dir': str(self.products), 'cache': {}})

    def test_frames_caption_and_clean_skip_without_ffmpeg(self):
        from PIL import Image
        out = Path(self.products) / 'short-test'
        result = short_video.make(self.pack(), out, sample=True, env={'PATH': ''})
        self.assertIsNone(result['video'])
        self.assertIn('ffmpeg ledu', result['reason'])
        self.assertIn(len(result['frames']), (4, 5))                      # hook + 2-3 different real pages + end card
        self.assertEqual(caption_tags(out), 5)
        for frame in result['frames']:
            with Image.open(frame) as image:
                self.assertEqual(image.size, (1080, 1920))
        self.assertEqual(result['end_card'], 'Free sample — link in bio')
        caption = (out / 'caption.txt').read_text()
        self.assertIn('Free sample — link in bio', caption)
        self.assertNotRegex(caption, r'[$₹€£]|\bprice\b|music')
        self.assertEqual(short_video.make(self.pack(), out, sample=False, env={'PATH': ''})['end_card'],
                         short_video.END_FULL)                              # no sample -> no sample promise

    def test_encode_command_and_duration_check_with_stand_in(self):
        out = Path(self.products) / 'short-test'
        result = short_video.make(self.pack(), out, env={'SHORT_VIDEO_FPS': '2', 'SHORT_VIDEO_FFMPEG': shutil.which('python3') or '/usr/bin/python3'},
                                  runner=fake_ffmpeg)
        self.assertEqual(Path(result['video']).name, 'short.mp4')
        self.assertEqual(result['measured'], 16.0)
        self.assertEqual(sorted(p.name for p in out.iterdir()),
                         ['caption.txt'] + [f'frame-{n}.png' for n in range(1, len(result['frames']) + 1)]
                         + ['short.mp4', 'video.json'])                      # the numbered pictures are gone again

    @unittest.skipUnless(shutil.which('ffmpeg'), 'ffmpeg not installed here (GitHub Ubuntu runners have it)')
    def test_real_ffmpeg_video_is_vertical_silent_and_12_to_20_seconds(self):
        out = Path(self.products) / 'short-real'
        result = short_video.make(self.pack(), out)
        video = Path(result['video'])
        self.assertGreater(video.stat().st_size, 10000)
        self.assertLessEqual(video.stat().st_size, short_video.MAX_BYTES)
        self.assertTrue(12 <= result['measured'] <= 20, result['measured'])
        probe = subprocess.run([shutil.which('ffmpeg'), '-i', str(video)], capture_output=True, text=True).stderr
        self.assertIn('1080x1920', probe)
        self.assertNotIn('Audio:', probe)

    def test_captain_video_job_and_owner_youtube_upload(self):
        self.pack(51)
        self.pack(52)
        ctx = captain.context(self.db, str(self.products), NOW)
        ctx.update(env={'SHORT_VIDEO_FPS': '2', 'SHORT_VIDEO_FFMPEG': shutil.which('python3') or '/usr/bin/python3'}, ffmpeg_runner=fake_ffmpeg)
        captain.run_day(self.db, str(self.products), NOW, ctx)
        videos = team.jobs(None, self.db, cube='short_video', state='done')
        self.assertEqual(len(videos), 2)
        for row in videos:                                    # 2 different pages: 12 s, 3 different pages: 16 s
            self.assertRegex(row['detail'], r'^video short\.mp4 1[26]s$')
        import message_diet
        texts = [r[0] for r in message_diet.connect(self.db).execute('SELECT text FROM message_events')]
        self.assertEqual(sum(t.startswith('Short video ready') for t in texts), 2)
        # YouTube stays OFF by default: no upload job is planned.
        day2 = NOW + dt.timedelta(days=1)
        self.assertFalse([j for j in captain.plan_day(self.db, str(self.products), day2) if j['cube'] == 'short_video'])
        # Owner turns it on: max 1 upload per day, real API shape, UTM youtube, #Shorts.
        youtube_upload.set_on(True, self.db)
        network = FakeYouTube()
        client = youtube_upload.Client('id', 'secret', 'refresh', opener=network)
        day3 = NOW + dt.timedelta(days=2)
        ctx = captain.context(self.db, str(self.products), day3)
        ctx['youtube_client'] = client
        captain.run_day(self.db, str(self.products), day3, ctx)
        uploads = [c for c in network.calls if c[0] == 'PUT']
        self.assertEqual(len(uploads), 1)
        start = json.loads(next(c[2] for c in network.calls if c[1] == youtube_upload.UPLOAD_URL))
        self.assertTrue(start['snippet']['title'].endswith('#Shorts'))
        link = next(line for line in start['snippet']['description'].splitlines() if 'http' in line).split(' — ')[1]
        self.assertEqual(parse_qs(urlsplit(link).query)['utm_source'], ['video'])
        details = [r['detail'] for r in team.jobs(auto.local_day(day3), self.db, cube='short_video')]
        self.assertIn('ee roju 1 YouTube upload ayyindi', details)

    def test_uncertain_upload_is_never_repeated(self):
        self.pack(51)
        video = Path(self.products) / 'v.mp4'
        video.write_bytes(b'\x00' * 2048)
        youtube_upload.set_on(True, self.db)
        client = youtube_upload.Client('id', 'secret', 'refresh', opener=FakeYouTube(fail_put=True))
        self.assertEqual(youtube_upload.upload_short(51, video, 'Pack', self.db, NOW, client=client),
                         ('failed', 'YouTube upload result confirm kaaledu'))
        later = NOW + dt.timedelta(days=1)
        state, detail = youtube_upload.upload_short(51, video, 'Pack', self.db, later, client=youtube_upload.Client(
            'id', 'secret', 'refresh', opener=FakeYouTube()))
        self.assertEqual(state, 'skipped')
        self.assertIn('repeat cheyanu', detail)


class Switch(unittest.TestCase):
    def test_youtube_default_off_and_owner_command(self):
        with tempfile.TemporaryDirectory() as temp:
            db = str(Path(temp) / 'robot.db')
            video = Path(temp) / 'v.mp4'
            video.write_bytes(b'\x00' * 2048)
            self.assertEqual(youtube_upload.upload_short(51, video, 'Pack', db, NOW, env=YT_ENV)[1], 'YouTube OFF (/youtube on)')
            ctx = {'chat_id': CHAT, 'db_path': db, 'now': NOW}
            with patch.dict(os.environ, TELEGRAM_CHAT_ID=CHAT), patch.object(inbox, 'build_plugin_ctx', return_value=ctx):
                for text, expect in (('/youtube', 'YouTube: OFF'), ('/youtube on', 'YouTube auto ON'), ('/youtube off', 'OFF')):
                    handled, reply = inbox.call_plugins(text, 't', CHAT, db_path=db, now=NOW)
                    self.assertTrue(handled)
                    self.assertIn(expect, reply['text'])
                    lines = reply['text'].splitlines()
                    self.assertLessEqual(len(lines), 5)
                    self.assertTrue(lines[-1].startswith('Next:'))
            self.assertFalse(youtube_upload.is_on(db))
            youtube_upload.set_on(True, db)
            self.assertIn('setup ledu', youtube_upload.upload_short(51, video, 'Pack', db, NOW, env={})[1])


if __name__ == '__main__':
    unittest.main()
