"""Y5 list: a run posted a Pin and died before it could save. The next run finds the Pin on the board and posts no second one."""
import datetime as dt
import io
import json
from pathlib import Path
import tempfile
import unittest

import pinterest_api

NOW = dt.datetime(2027, 1, 5, 6, tzinfo=dt.timezone.utc)
LINK = 'https://gumroad.com/l/pack-1'


@unittest.skipUnless('_made_today' in Path(pinterest_api.__file__).read_text(), 'needs docs/Y5-HANDOFF-y6.patch')
class Once(unittest.TestCase):
    def setUp(self):
        from PIL import Image
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.image = Path(folder.name) / 'pin.png'
        Image.new('RGB', (10, 15)).save(self.image)
        self.board, self.posts, self.reads = [], 0, 0

    def open(self, request, timeout=30):
        if request.get_method() == 'GET':
            self.reads += 1
            return io.BytesIO(json.dumps(self.board if isinstance(self.board, dict) else {'items': self.board}).encode())
        self.posts += 1
        self.sent = json.loads(request.data)
        return io.BytesIO(json.dumps({'id': f'new-{self.posts}'}).encode())

    def pin(self, title='A calm planner'):
        client = pinterest_api.Client('fixture', 'board', self.open)
        client.look_first, client.now = True, NOW
        return client, client.create_pin(title, 'Plan your day.', LINK, self.image)

    def left(self, **other):
        self.pin()
        return dict({key: self.sent[key] for key in ('title', 'description', 'link')}, id='left', created_at=(NOW - dt.timedelta(hours=5)).isoformat(), **other)

    def test_the_pin_of_the_dead_run_is_taken_and_only_once(self):
        self.board, self.posts, self.reads = [self.left()], 0, 0
        client, first = self.pin()
        self.assertEqual((first, self.posts), ('left', 0))
        self.assertEqual(client.create_pin('A calm planner', 'Plan your day.', LINK, self.image), 'new-1')
        self.assertEqual(self.reads, 1)

    def test_anything_unsure_is_posted_as_before(self):
        good = self.left()
        old = (NOW - dt.timedelta(days=3)).isoformat()
        for change in ({'created_at': old}, {'created_at': None}, {'title': 'Other'}, {'link': LINK}, {'description': ''}, {'id': None}):
            self.board, self.posts = [dict(good, **change)], 0
            self.pin()
            self.assertEqual(self.posts, 1, change)
        for answer in ({}, {'items': None}, {'items': ['x']}):
            self.board, self.posts = answer, 0
            self.pin()
            self.assertEqual(self.posts, 1, answer)


if __name__ == '__main__':
    unittest.main()
