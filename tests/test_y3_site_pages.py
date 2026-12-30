"""The launch check looks at every page of the site, and says so when it could not."""
import unittest
from unittest.mock import patch

import site_launch_check as lc

BASE = 'https://example.github.io/shop/'
PAGE = (200, '<html><title>Chilli Gavva</title></html>')


class EveryPage(unittest.TestCase):
    def setUp(self):
        self.asked = []
        quiet = patch('site_health.classify', side_effect=lambda code, body: 'live' if code == 200 else 'down')
        quiet.start()
        self.addCleanup(quiet.stop)

    def check(self, urls, answer):
        def fetch(url):
            self.asked.append(url)
            return answer(url)
        return lc.live_check(urls, fetch)

    def test_a_broken_page_far_down_the_list_is_found(self):
        urls = [f'{BASE}{n}/' for n in range(157)]
        ok, bad, _ = self.check(urls, lambda u: (404, '') if u == urls[150] else PAGE)
        self.assertEqual(self.asked, urls)
        self.assertEqual((len(ok), bad), (156, [urls[150] + ' (404)']))

    def test_pages_above_the_limit_are_never_taken_as_fine(self):
        with patch.object(lc, 'MAX_PAGES', 3):
            ok, bad, _ = self.check([f'{BASE}{n}/' for n in range(5)], lambda u: PAGE)
        self.assertEqual((len(ok), bad), (3, [f'{BASE}3/ (not checked, and 1 more)']))

    def test_a_silent_site_is_not_asked_157_times(self):
        ok, bad, _ = self.check([f'{BASE}{n}/' for n in range(157)], lambda u: (0, ''))
        self.assertEqual((ok, len(self.asked), len(bad)), ([], lc.SILENT_STOP, lc.SILENT_STOP + 1))

    def test_one_slow_page_does_not_stop_the_check(self):
        urls = [f'{BASE}{n}/' for n in range(20)]
        ok, bad, _ = self.check(urls, lambda u: (0, '') if u in urls[2:6] else PAGE)
        self.assertEqual((len(self.asked), len(ok), len(bad)), (20, 16, 4))


if __name__ == '__main__':
    unittest.main()
