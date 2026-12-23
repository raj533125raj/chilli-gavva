"""T3-A-1: a Draft goes live only with its cover, previews and square picture read back from the store."""
import datetime as dt
import tempfile
import unittest
import unittest.mock
from pathlib import Path
from types import SimpleNamespace

import guardrails
import shop_pictures as sp
from gumroad_api import APIError
from tests.t3_store import Store

try:
    import mockups
    from PIL import Image, ImageDraw
    READY = mockups.available()
except ImportError:
    READY = False
NOW = dt.datetime(2026, 12, 23, 9, tzinfo=dt.timezone.utc)
NAME = 'Freelance Client Payment Tracker - Spreadsheet Template'


def pictures(folder, previews=3, shade=0):
    folder.mkdir(parents=True)
    for i in range(previews + 1):
        image = Image.new('RGB', (1280, 720), (230 - shade, 240, 236 - 9 * i))
        ImageDraw.Draw(image).rectangle((600, 60, 1200, 660), fill=(40 + 30 * i, 90 + shade, 90))
        image.save(folder / ('cover.png' if i == 0 else f'preview-{i}.png'))
    return folder


@unittest.skipUnless(READY, 'needs Pillow + poppler')
class BeforePublish(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / 'products'
        self.db = str(Path(tmp.name) / 'robot.db')
        guardrails.connect(self.db).close()

    def pack(self, aid=5, previews=3, **kw):
        folder = pictures(self.root / 'upload' / f'{aid}-pack', previews, aid)
        return SimpleNamespace(**dict(dict(aid=aid, pack=folder, name=NAME, cover_url='', bundle_members=(),
                                           sample_parent=0), **kw))

    def go(self, store, pack):
        return sp.before_publish(store, 'p1', pack, self.db, self.root, NOW)

    def test_cover_previews_and_square_are_there_before_it_goes_live(self):
        store = Store([{'id': 'p1', 'published': False}])
        self.assertEqual(self.go(store, self.pack()), 4)
        self.assertEqual([k for k, *_ in store.log], ['cover'] * 4 + ['square'])
        self.assertEqual(store.log[-1][2], (1200, 1200))
        self.assertTrue(sp.square_is_ours(store.get_product('p1'), self.db))

    def test_failed_or_lost_upload_is_an_error_and_the_retry_sends_nothing_twice(self):
        for how in ('before', 'lost'):
            for at in (1, 3, 5):
                with self.subTest(how=how, at=at):
                    self.setUp()
                    store, pack = Store([{'id': 'p1'}], fail_at={at: how}), self.pack()
                    with self.assertRaises(APIError):
                        self.go(store, pack)
                    self.assertEqual(self.go(store, pack), 4)
                    self.assertEqual(len(store.products['p1']['covers']), 4)       # never a double picture
                    self.assertEqual(sum(1 for k, *_ in store.log if k == 'square'), 1)

    def test_store_that_does_not_show_the_pictures_keeps_the_draft(self):
        with self.assertRaisesRegex(APIError, 'kanipinchaledu'):
            self.go(Store([{'id': 'p1'}], hide=True), self.pack())

    def test_too_few_real_pictures_keeps_the_draft(self):
        store = Store([{'id': 'p1'}])
        with self.assertRaisesRegex(APIError, 'tayaru kaaledu'):
            self.go(store, self.pack(previews=1))
        self.assertEqual(store.log, [])

    def test_damaged_pack_file_is_a_plain_reason_not_a_crash(self):
        pack = self.pack(previews=1)
        (pack.pack / 'product.zip').write_bytes(b'not a zip')
        with self.assertRaisesRegex(APIError, 'tayaru kaaledu'):
            self.go(Store([{'id': 'p1'}]), pack)

    def test_bundle_uses_its_members_previews(self):
        for aid in (61, 62, 63):
            pictures(self.root / 'upload' / f'{aid}-member', 3, aid - 50)
        folder = pictures(self.root / 'bundles' / '70-budget-bundle', 0)
        store = Store([{'id': 'p1'}])
        self.assertEqual(self.go(store, self.pack(aid=70, pack=folder, bundle_members=(61, 62, 63))), 6)

    def test_linked_cover_is_not_sent_a_second_time(self):
        store = Store([{'id': 'p1', 'covers': [{'id': 'link', 'url': 'https://x.example/c.png', 'type': 'image'}]}])
        pack = self.pack(cover_url='https://x.example/c.png')
        self.assertEqual(self.go(store, pack), 4)
        self.assertEqual(self.go(store, pack), 4)

    def test_square_shows_the_whole_name(self):
        pack = self.pack()
        drawn = []
        with unittest.mock.patch.object(mockups, 'DRAWN', drawn):
            path = sp.square_from_cover(pack.pack / 'cover.png', NAME, self.root / 's.png')
        self.assertEqual(' '.join(drawn), 'Freelance Client Payment Tracker')
        with Image.open(path) as image:
            self.assertEqual(image.size, (1200, 1200))
        self.assertLess(path.stat().st_size, sp.MAX_BYTES)


if __name__ == '__main__':
    unittest.main()
