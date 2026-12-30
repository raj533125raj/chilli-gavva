"""U3-G, H, J: every page has three ways in and out, the January kit is complete, the front page follows the months."""
import datetime as dt
import io
import re
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import calendar_2028
import january_kit
import page_calendar
import page_links
import pin_factory
import site_extras
import site_finish
import site_look
import test_cache
from tests.test_t4_a_extras import BASE, Site

ASSETS = site_extras.ASSETS


class Links(Site):
    def test_three_in_three_out_and_no_new_date(self):
        for look in (True, False):
            site_look.set_on(look, self.db)
            self.fresh()
            self.build()
            names = page_links.pages(self.site)
            self.assertGreaterEqual(len(names), 60)
            self.assertEqual(page_links.problems(self.site, BASE), [], look)
            for rel in names:
                text = (self.site / rel / 'index.html').read_text()
                self.assertEqual(text.count('<section class="next">'), 1, rel)
                block = page_links.BLOCK.search(text)[0]
                links = re.findall(r'href="([^"]+)"', block)
                self.assertTrue(1 <= len(links) <= page_links.MOST, (rel, len(links)))
                self.assertNotIn(f'{BASE}/{rel}/', links)
                for link in links:
                    self.assertTrue((self.site / link[len(BASE) + 1:] / 'index.html').is_file(), link)
        page = self.site / 'tools' / 'meal-plan-maker' / 'index.html'
        known = {'x': site_finish._day(page, 'x', {}, '2027-01-01')}
        page.write_text(page_links.BLOCK.sub('', page.read_text()))
        self.assertEqual(site_finish._day(page, 'x', known, '2027-02-02')[1], '2027-01-01')

    def test_all_guides_too(self):
        import site_articles
        self.build()
        names = page_links.pages(self.site)
        names.update({'blog/' + a['slug']: a['title'] for a in site_articles.load()})
        self.assertGreater(len(names), 100)
        out = page_links.choose(names, {r: set() for r in names})
        self.assertGreaterEqual(min(len(v) for v in out.values()), 3)
        self.assertLessEqual(max(len(v) for v in out.values()), page_links.MOST)
        self.assertGreaterEqual(min(sum(r in v for v in out.values()) for r in names), 3)

    def test_twice_is_the_same(self):
        self.build()
        page_links.apply(self.site, BASE)
        first = {r: (self.site / r / 'index.html').read_text() for r in page_links.pages(self.site)}
        page_links.apply(self.site, BASE)
        self.assertEqual(first, {r: (self.site / r / 'index.html').read_text() for r in first})


class Kit(Site):
    def test_zip_files(self):
        for size in january_kit.SIZES:
            with zipfile.ZipFile(ASSETS / january_kit.ROOT / january_kit.zip_name(size)) as pack:
                names = pack.namelist()
                self.assertEqual((len(names), names[0]), (6, 'READ-ME.txt'))
                self.assertEqual(pack.read('READ-ME.txt').decode(), january_kit.readme(size))
                for name, (_slug, stem, _line) in zip(names[1:], january_kit.PAGES):
                    self.assertEqual(pack.read(name), (ASSETS / 'printables' / f'{stem}-{size}.pdf').read_bytes(), name)

    def test_page(self):
        self.build()
        text = (self.site / 'january-kit' / 'index.html').read_text()
        for size in january_kit.SIZES:
            self.assertIn(f'{BASE}/january-kit/{january_kit.zip_name(size)}', text)
            self.assertTrue(zipfile.is_zipfile(io.BytesIO((self.site / 'january-kit' / january_kit.zip_name(size)).read_bytes())))
        self.assertIn('&lt;a href=&quot;' + BASE + '/january-kit/&quot;&gt;' + january_kit.LINK_TEXT, text)
        for slug, _s, _l in january_kit.PAGES:
            self.assertIn(f'{BASE}/printables/{slug}/', text)


class Year(Site):
    def test_rows_follow_each_other_until_december(self):
        day = dt.date(2026, 12, 26)
        while day <= dt.date(2027, 12, 31):
            self.assertEqual(sum(r[0] <= day.isoformat() <= r[1] for r in page_calendar.ROWS), 1, day)
            day += dt.timedelta(1)
        for day in ('2026-12-25', '2028-01-01'):
            self.assertIsNone(page_calendar.front(day))
            self.assertEqual(page_calendar.pin_pages(day), ())
        self.assertIn('students', page_calendar.pin_pages(dt.date(2027, 8, 20)))

    def test_every_name_is_a_page_and_moves_pins(self):
        with patch('gumroad_autolist.local_day', lambda now=None: '2027-07-02'):
            self.build()
        rows = pin_factory.pins()
        for first, _last, head, pages, topics, pins in page_calendar.ROWS:
            for page in pages:
                self.assertTrue((self.site / page / 'index.html').is_file(), (head, page))
            for page in pins:
                self.assertTrue(any(r['page'].startswith(page) for r in rows), (head, page))
            self.assertLessEqual(set(topics), set(site_extras.TOPICS))

    def test_home_page_changes_by_itself(self):
        self.enterContext(test_cache.small_site(keep=('calendar_pages', 'calendar_2028')))      # eight websites for eight home pages
        site_look.set_on(True, self.db)
        for day, head in (('2026-12-25', None), ('2027-01-16', 'Exams and new terms'), ('2027-05-20', 'Weddings, trips and first jobs'), ('2027-06-30', 'Weddings, trips and first jobs'),
                          ('2027-07-01', 'Summer plans'), ('2027-08-15', 'Back to school'), ('2027-12-31', 'Ready for 2028'), ('2028-01-01', None)):
            self.fresh()
            with patch('gumroad_autolist.local_day', lambda now=None: day):
                self.build()
            home = (self.site / 'index.html').read_text()
            self.assertEqual('id="start-2027"' in home, bool(head), day)
            self.assertEqual((self.site / 'calendar-2028' / 'index.html').is_file(), day >= calendar_2028.FROM_DAY, day)
            if head:
                block = home[home.index('id="start-2027"'):].split('</section>')[0]
                self.assertIn(head, block)
                self.assertEqual(len(set(re.findall(re.escape(BASE) + r'/(?:tools|printables|calendar-202\d|january-kit)[^"]*/"', block))), 3, day)

    def test_2028_facts(self):
        self.assertIn('366 days', calendar_2028.facts())
        self.assertIn('starts on a Saturday and ends on a Sunday', calendar_2028.facts())
        for name in calendar_2028.files():
            self.assertTrue(Path(ASSETS / calendar_2028.ROOT / (name + '.pdf')).is_file(), name)
        import calendar_pages
        self.assertEqual(calendar_pages.YEAR, 2027)


if __name__ == '__main__':
    unittest.main()
