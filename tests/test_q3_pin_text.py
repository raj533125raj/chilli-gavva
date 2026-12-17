"""Q3-F-1: Pin design 2 per product (text-first) — mockup first, owner approves the exact picture on /pics,
the RSS feed carries it only after approval (and drops it after a reject or when the picture changes)."""
import datetime as dt
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

import gumroad_autolist as auto
import pin_text
import pinterest_rss

try:
    from PIL import Image
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

NOW = dt.datetime(2026, 12, 17, 7, tzinfo=dt.timezone.utc)
BASE = 'https://owner.github.io/shop'
LINK = 'https://example.gumroad.com/l/pack-51'


@unittest.skipUnless(HAS_PIL, 'Pillow needed')
class TextPin(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.db = str(root / 'robot.db')
        auto.put('probe', {'ok': True}, self.db)
        self.folder = root / 'products' / 'weekly-budget-planner'
        premium = self.folder / 'premium'
        premium.mkdir(parents=True)
        Image.new('RGB', (1000, 1000), (30, 90, 80)).save(premium / 'pin-premium.png')
        Image.new('RGB', (1000, 1000), (30, 90, 80)).save(premium / 'cover-premium.png')
        self.site = root / 'site'
        (self.site / 'listed-51').mkdir(parents=True)
        Image.new('RGB', (800, 800), (20, 90, 70)).save(self.site / 'listed-51' / 'cover.png')
        self.enterContext(patch('pin_designs._approved', return_value=[(51, LINK, self.folder)]))
        self.enterContext(patch('pin_designs._hidden', return_value=False))
        self.model = {'pack_id': 51, 'title': 'Weekly Budget Planner Printable', 'url': BASE + '/listed-51/',
                      'description': 'A printable weekly budget planner. Plan each week on one page.',
                      'format': 'planner'}

    def feed_images(self):
        pinterest_rss.build(self.site, [self.model], BASE, self.db, now=NOW)
        images = []
        for xml in (self.site / 'pins').glob('*.xml'):
            for item in ET.parse(xml).getroot().iter('item'):
                images.append(item.find('enclosure').get('url').rsplit('/', 1)[1])
        return sorted(images)

    def test_mockup_is_a_checked_1000x1500_text_first_pin_and_waits_for_the_owner(self):
        self.assertEqual(pin_text.prepare(self.db, NOW), [(51, True)])
        image = self.folder / 'premium' / 'pins' / pin_text.FILE
        with Image.open(image) as pic:
            self.assertEqual(pic.size, (1000, 1500))
        meta = pin_text.meta_for(51, self.db)
        roles = [b['role'] for b in meta['layout']]
        self.assertEqual(roles[0], 'title')                                    # words first, picture below
        self.assertEqual(roles.count('body'), len(pin_text.LINES))
        self.assertEqual(meta['link'], LINK)
        self.assertEqual(pin_text.waiting(self.db), [51])
        self.assertEqual(pin_text.prepare(self.db, NOW), [])                    # same picture: not made again
        self.assertIn('1 mockups waiting', pin_text.pics_line(self.db))

    def test_rss_uses_only_approved_designs(self):
        pin_text.prepare(self.db, NOW)
        self.assertEqual(self.feed_images(), ['51.png'])                        # waiting: not in the feed
        self.assertEqual(pin_text.decide(51, True, self.db, NOW), 'approved')
        self.assertEqual(self.feed_images(), ['51-T.png', '51.png'])
        with Image.open(self.site / 'pins' / '51-T.png') as pic:
            self.assertEqual(pic.size, (1000, 1500))
        self.assertEqual(pin_text.decide(51, False, self.db, NOW), 'rejected')
        self.assertEqual(self.feed_images(), ['51.png'])
        self.assertFalse((self.site / 'pins' / '51-T.png').exists())

    def test_a_changed_picture_needs_a_new_approval(self):
        pin_text.prepare(self.db, NOW)
        pin_text.decide(51, True, self.db, NOW)
        image = self.folder / 'premium' / 'pins' / pin_text.FILE
        Image.new('RGB', (1000, 1500), (255, 255, 255)).save(image)              # picture changed after the yes
        self.assertEqual(pin_text.approved_pins(self.db), {})
        self.assertEqual(self.feed_images(), ['51.png'])
        self.assertEqual(pin_text.decide(51, True, self.db, NOW), '')
        pin_text.prepare(self.db, NOW)                                          # redrawn -> waits again
        self.assertEqual(pin_text.waiting(self.db), [51])

    def test_pics_pin2_commands(self):
        pin_text.prepare(self.db, NOW)
        sent = []
        ctx = {'db_path': self.db, 'now': NOW, 'send_photo': lambda path, caption='': sent.append((path, caption))}
        self.assertIsNone(pin_text.handle('/pics 51', ctx))                    # not for pin2: other /pics code
        self.assertIn('#51', pin_text.handle('/pics pin2', ctx)['text'])
        self.assertEqual(pin_text.handle('/pics pin2 51', ctx), {'handled': True})
        self.assertTrue(sent[0][0].endswith(pin_text.FILE))
        self.assertIn('/pics pin2 approve 51', sent[0][1])
        reply = pin_text.handle('/pics pin2 approve 51', ctx)['text']
        self.assertIn('approve ✅', reply)
        self.assertLessEqual(len(reply.splitlines()), 5)
        self.assertIn('ledu', pin_text.handle('/pics pin2 approve 99', ctx)['text'])


if __name__ == '__main__':
    unittest.main()
