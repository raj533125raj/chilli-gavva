"""CXLG-1: the 7-day marketing rehearsal (real robot code, fake outside services) and pin pre-send refusals."""
import datetime as dt
from pathlib import Path
import tempfile
import unittest
import unittest.mock
from urllib.parse import parse_qs, urlsplit

import mockups
from tools import marketing_rehearsal
import test_cache


def setUpModule():
    unittest.enterModuleContext(test_cache.small_site())     # the website is built here, its free pages are not the question


@unittest.skipUnless(mockups.available(), 'Pillow and Poppler required')
class Rehearsal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.result = marketing_rehearsal.rehearse(cls.temp.name)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_site_pages_published_checked_and_announced(self):
        r = self.result
        for page in ('index.html', 'listed-51/index.html', 'listed-52/index.html', 'blog/51/index.html', 'blog/52/index.html'):
            self.assertIn(page, r['site_pages'])
        self.assertTrue(any(p.startswith('sample-') for p in r['site_pages']))
        self.assertEqual(r['site_problems'], [])
        self.assertGreaterEqual(r['dispatches'], 1)
        self.assertLessEqual(r['dispatches'], 7)                  # never more than one publish request a day
        self.assertEqual(r['indexnow_pings'], 7)
        self.assertIn('https://raj533125raj.github.io/chilli-gavva/blog/51/', r['indexnow_urls'])

    def test_pins_posts_videos_and_drafts(self):
        r = self.result
        self.assertEqual(r['pins'], 6)                            # 2 listings x 3 variants over 3 days
        for link in r['pin_links']:
            self.assertEqual(parse_qs(urlsplit(link).query)['utm_source'], ['pins'])
        self.assertTrue(any('free51' in link for link in r['pin_links']))
        self.assertTrue(any('/listed-52/' in link for link in r['pin_links']))
        self.assertEqual(len(r['channel_posts']), 3)
        self.assertTrue(all('utm_source=channel' in post for post in r['channel_posts']))
        self.assertFalse(any('raw title' in post for post in r['channel_posts']))   # buyer titles, not draft titles
        self.assertEqual(len(r['videos']), 2)
        self.assertEqual(r['youtube_uploads'], 2)                 # 1 per day max, owner switched ON
        self.assertEqual(r['community_drafts'], 3)
        self.assertEqual(r['email_drafts'], 2)

    def test_sale_credited_to_pinterest_and_sunday_card(self):
        r = self.result
        self.assertEqual(r['channels']['pinterest']['sales'], 1)
        self.assertGreater(r['channels']['pinterest']['visits'], 0)
        card = r['sunday_card']
        both = card + '\n' + r.get('sunday_more', '')              # the card keeps its few lines; the rest is one tap away
        self.assertIn('Marketing week: ', both)
        self.assertIn('/next', both)
        self.assertIn('6 pins', both)
        self.assertIn('Best channel: Pinterest (', card + '\n' + r.get('sunday_more', ''))  # CC-BIG-11 E-1: Sunday extras in /more sunday
        self.assertIn('1 sale)', card + '\n' + r.get('sunday_more', ''))
        self.assertLessEqual(len(card.splitlines()), 5)
        self.assertTrue(card.splitlines()[-1].startswith('Next:'))
        self.assertNotRegex(card, r'[$₹€£]\s*\d')
        for day in r['days']:
            self.assertNotIn('failed', day['result'], day)


class PinPreSend(unittest.TestCase):
    def test_refusal_before_sending_frees_the_slot_and_can_retry(self):
        import gumroad_autolist as auto
        from gumroad_api import APIError
        from marketing import channels
        with tempfile.TemporaryDirectory() as temp:
            db = str(Path(temp) / 'robot.db')
            auto.put('probe', {'ok': True}, db)
            auto.put('enabled', True, db)
            folder = Path(temp) / 'pinterest'
            folder.mkdir()
            image = folder / 'pin-1.png'
            image.write_bytes(b'\x89PNG\r\n\x1a\n' + b'\x00' * 64)
            (folder / 'pins.json').write_text('{"pins":[{"file":"pin-1.png","title":"T","description":"D","board":""}]}')

            class Refusing:
                site_base = 'https://example.com/site'
                board_id = 'b'

                def create_pin(self, *a):
                    raise APIError('Pin listed Pack link sari ledu')
            ctx = {'db_path': db, 'now': dt.datetime(2026, 11, 26, 7, tzinfo=dt.timezone.utc), 'pinterest_client': Refusing()}
            with unittest.mock.patch.object(channels, 'pin_link', return_value=('https://example.gumroad.com/l/x', 'store')):
                self.assertEqual(channels.post_pin({'aid': 51, 'job': 'pin-1'}, ctx, image),
                                 ('failed', 'Pin listed Pack link sari ledu'))
                with auto.connect(db) as conn:
                    self.assertEqual(conn.execute('SELECT state FROM pinterest_posts').fetchone()[0], 'failed')
                    self.assertEqual(conn.execute('SELECT COUNT(*) FROM pinterest_daily').fetchone()[0], 0)

                class Accepting(Refusing):
                    def create_pin(self, *a):
                        return 'pin9'
                ctx['pinterest_client'] = Accepting()
                self.assertEqual(channels.post_pin({'aid': 51, 'job': 'pin-1'}, ctx, image), ('done', 'posted pin9 -> store'))


if __name__ == '__main__':
    unittest.main()


class RunnerStateIsolation(unittest.TestCase):
    def test_test_runner_never_passes_the_real_runner_temp(self):
        import subprocess
        from tools import run_tests_chunked
        seen = []

        def fake(cmd, **kwargs):
            seen.append(kwargs.get('env') or {})
            return subprocess.CompletedProcess(cmd, 0, 'Ran 1 test in 0.01s\n\nOK\n', '')
        with tempfile.TemporaryDirectory() as temp:
            tests = Path(temp) / 'tests'
            tests.mkdir()
            (tests / 'test_one.py').write_text('import unittest\nclass T(unittest.TestCase):\n def test_x(self): pass\n')
            run_tests_chunked.run_all_chunked(tests_dir=str(tests), env={'RUNNER_TEMP': '/real/runner', 'PATH': '/bin'},
                                              runner=fake, log_func=lambda *a: None)
        self.assertTrue(seen)
        self.assertTrue(all('RUNNER_TEMP' not in env for env in seen))
