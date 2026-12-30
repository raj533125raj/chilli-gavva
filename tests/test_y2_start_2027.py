"""Y2-B: the "Start 2027" shelf of the home page on ten days (was in test_t4_i_finish; one website for each day)."""
import re
import unittest
from unittest.mock import patch

import site_look
import test_cache
from tests.only_own import only_own_tests
from tests.test_t4_a_extras import BASE, Site


def setUpModule():
    unittest.enterModuleContext(test_cache.small_site(keep=('calendar_pages',)))     # only the home page is looked at


@only_own_tests
class Start(Site):
    def home(self, day, look):
        site_look.set_on(look, self.db)
        self.fresh()
        with patch('gumroad_autolist.local_day', lambda now=None: day):
            self.build()
        return (self.site / 'index.html').read_text()

    def test_start_2027_comes_and_goes_by_itself(self):
        for look in (True, False):
            for day, shown in (('2026-12-25', False), ('2026-12-26', True), ('2027-01-15', True), ('2027-01-16', False), ('2027-12-28', False)):
                home = self.home(day, look)
                self.assertEqual('Start 2027' in home, shown, (day, look))
                if shown:
                    block = home[home.index('id="start-2027"'):]
                    block = block[:block.index('</section>')]
                    for part in ('/january-kit/', '/calendar-2027/', '/printables/habit-grid/'):   # U3-J: page_calendar
                        self.assertIn(part, block)
                    self.assertEqual(len(set(re.findall(r'/listed-\d+/"', block))), 3)
                    body = home[home.index('<main>'):home.index('</main>')]
                    self.assertLess(body.index('start-2027'), body.index('free-t'))
                    if look:
                        self.assertEqual(max(body.count(f'href="{BASE}/listed-{n}/"') for n in range(1, 7)), 1)


if __name__ == '__main__':
    unittest.main()
