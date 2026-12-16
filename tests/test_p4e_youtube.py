"""P4-E-1: YouTube Shorts upload — official API behind the owner switch, truth-gated text, utm link, AI disclosure.

Fake YouTube API only (no network).
"""
import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from urllib.parse import parse_qs, urlsplit

import tg_listed
import youtube_upload
from test_cxld_video import FakeYouTube

ROOT = Path(__file__).resolve().parent.parent
NOW = dt.datetime(2026, 12, 15, 6, 0, tzinfo=dt.timezone.utc)


class Upload(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = str(Path(tmp.name) / 'robot.db')
        self.video = Path(tmp.name) / 'short.mp4'
        self.video.write_bytes(b'\x00' * 2048)
        listed = {51: {'id': 51, 'url': 'https://example.gumroad.com/l/p51', 'title': 'Weekly Planner'}}
        patch = mock.patch.object(tg_listed, 'get_listed', side_effect=lambda aid, db=None: listed.get(int(aid)))
        patch.start()
        self.addCleanup(patch.stop)

    def upload(self, title='Weekly Budget Planner Pages', on=True):
        if on:
            youtube_upload.set_on(True, self.db)
        network = FakeYouTube()
        client = youtube_upload.Client('id', 'secret', 'refresh', opener=network)
        with mock.patch('gumroad_samples.lead_link', return_value=''):
            result = youtube_upload.upload_short(51, self.video, title, self.db, NOW, client=client)
        return result, network

    def start_body(self, network):
        return json.loads(next(c[2] for c in network.calls if c[1] == youtube_upload.UPLOAD_URL))

    def test_off_by_default_no_api_call(self):
        result, network = self.upload(on=False)
        self.assertEqual(result[0], 'skipped')
        self.assertIn('OFF', result[1])
        self.assertEqual(network.calls, [])

    def test_ai_disclosure_utm_and_truth_ok(self):
        result, network = self.upload()
        self.assertEqual(result[0], 'done')
        body = self.start_body(network)
        self.assertIs(body['status']['containsSyntheticMedia'], True)
        desc = body['snippet']['description']
        self.assertIn(youtube_upload.AI_LINE, desc)
        link = next(line for line in desc.splitlines() if 'http' in line).split(' — ')[1]
        query = parse_qs(urlsplit(link).query)
        self.assertEqual(query['utm_source'], ['video'])
        self.assertEqual(query['utm_medium'], ['social'])

    def test_hype_or_medical_title_never_uploaded(self):
        for title in ('Guaranteed income planner', 'Planner that cures anxiety', 'Budget sheet for $5'):
            with self.subTest(title=title):
                result, network = self.upload(title)
                self.assertEqual(result[0], 'skipped')
                self.assertIn('truth check', result[1])
                self.assertEqual(network.calls, [])
                self.assertIsNone(youtube_upload.state(51, self.db))

    def test_unlisted_pack_skipped(self):
        youtube_upload.set_on(True, self.db)
        result = youtube_upload.upload_short(99, self.video, 'Weekly Planner', self.db, NOW,
                                             client=youtube_upload.Client('i', 's', 'r', opener=FakeYouTube()))
        self.assertEqual(result, ('skipped', 'listed kaadu'))

    def test_description_lines_all_pass_gate(self):
        text = youtube_upload.description('Weekly Planner', 'https://example.gumroad.com/l/p1?utm_source=video', False)
        self.assertTrue(all(youtube_upload.truth_ok(l) for l in text.splitlines() if 'http' not in l))
        self.assertEqual(len(text.splitlines()), 5)

    def test_steps_doc_tenglish_and_referenced(self):
        doc = (ROOT / 'docs' / 'YOUTUBE-STEPS.md').read_text()
        for word in ('/youtube on', '/youtube off', 'YOUTUBE_REFRESH_TOKEN', 'utm', 'AI', 'Default **OFF**'):
            self.assertIn(word, doc)
        self.assertIn('docs/YOUTUBE-STEPS.md', youtube_upload.status_text(self.db, env={}))


if __name__ == '__main__':
    unittest.main()
