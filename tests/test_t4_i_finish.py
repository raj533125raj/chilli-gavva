"""T4-H/I/K: every page has its search details, the sitemap has dates and pictures, and the site check says what is missing."""
import re
import shutil
import unittest
import xml.etree.ElementTree as ET
from unittest.mock import patch

import site_extras
import site_finish
import site_look
import site_seo
from tests.test_t4_a_extras import BASE, Site

LOC, MOD, IMG = '{' + site_finish.NS + '}loc', '{' + site_finish.NS + '}lastmod', '{' + site_finish.IMAGE_NS + '}image'


class Finish(Site):
    def rows(self):
        return {r.findtext(LOC)[len(BASE) + 1:]: r for r in ET.parse(self.site / 'sitemap.xml').getroot()}

    def test_every_page_has_all_details(self):
        self.build()
        titles = set()
        for path in self.site.rglob('*.html'):
            text = path.read_text()
            rel = path.relative_to(self.site).as_posix()
            self.assertTrue(0 < len(site_finish._title(text)) <= 60, rel)
            self.assertTrue(0 < len(site_finish._meta(text, 'description')) <= 155, rel)
            self.assertIn('rel="canonical"', text, rel)
            picture = site_finish._meta(text, 'og:image')
            self.assertTrue((self.site / picture[len(BASE) + 1:]).is_file(), rel + picture)
            if rel not in ('index.html', '404.html'):
                self.assertEqual(text.count('BreadcrumbList'), 1, rel)
            titles.add(site_finish._title(text))
        self.assertEqual(len(titles), len(list(self.site.rglob('*.html'))))
        self.assertEqual(site_finish.problems(self.site, BASE), [])

    def test_sitemap_dates_change_only_with_the_content(self):
        with patch('gumroad_autolist.local_day', lambda now=None: '2026-12-23'):
            self.build()
        first = (self.site / 'sitemap.xml').read_bytes()
        rows = self.rows()
        self.assertTrue(all(r.findtext(MOD) == '2026-12-23' for r in rows.values()))
        self.assertGreaterEqual(len(rows['tools/debt-payoff-calculator/'].findall(IMG)), 1)
        with patch('gumroad_autolist.local_day', lambda now=None: '2026-12-24'), patch('template_plan.PER_DAY', 0):   # V2: no new pages on this day
            self.build()
            self.assertEqual((self.site / 'sitemap.xml').read_bytes(), first)      # nothing changed: same file
            page = self.site / 'tools' / 'debt-payoff-calculator' / 'index.html'
            page.write_text(page.read_text().replace('</main>', '<p>New words.</p></main>'))
            site_finish.sitemap(self.site, BASE, self.db)
        rows = self.rows()
        self.assertEqual(rows['tools/debt-payoff-calculator/'].findtext(MOD), '2026-12-24')
        self.assertEqual(rows['tools/invoice-late-fee/'].findtext(MOD), '2026-12-23')
        self.assertTrue(all(u.startswith(BASE) and not u.endswith('.jpg') for u in site_seo.sitemap_urls(self.site)))

    def test_check_names_what_is_missing(self):
        self.build()
        page = self.site / 'printables' / 'habit-grid' / 'index.html'
        good = page.read_text()
        for old, new, words in (('<title>', '<title>' + 'x' * 70, 'title missing or longer'), ('BreadcrumbList', 'Thing', 'breadcrumb missing'),
                                ('property="og:image" content="', 'property="og:image" content="x', 'share picture missing')):
            page.write_text(good.replace(old, new, 1))
            self.assertTrue(any(words in p for p in site_seo.check_site(self.site, BASE)), words)
        page.write_text(re.sub(r'FAQPage|CreativeWork|ItemList', 'Thing', good))
        self.assertTrue(any('schema missing' in p for p in site_finish.problems(self.site, BASE)))
        page.write_text(good)
        sitemap = self.site / 'sitemap.xml'
        sitemap.write_text(re.sub(r'<lastmod>.*?</lastmod>|<image:image>.*?</image:image>', '', sitemap.read_text()))
        found = ' '.join(site_finish.problems(self.site, BASE))
        self.assertIn('date missing', found)
        self.assertIn('picture missing in the sitemap', found)
        with patch.object(site_finish, 'SITE_MAX', 1000):
            self.assertTrue(any('site too large' in p for p in site_finish.problems(self.site, BASE)))

    def test_owner_approved_text_page_is_never_changed(self):
        page = self.site / 'my-words' / 'index.html'
        page.parent.mkdir()
        page.write_text('<!doctype html><html><head><title>My words</title></head><body><main><p>Hello</p></main></body></html>')
        before = page.read_bytes()
        self.build()
        self.assertEqual(page.read_bytes(), before)

    def test_long_texts_end_at_a_word(self):
        self.assertEqual(site_finish.short('ATS Kit with Job Application Tracker, Cover Letter and Resume', 60), 'ATS Kit with Job Application Tracker')
        self.assertEqual(site_finish.short('Short one', 60), 'Short one')
        for n in range(20, 80):
            out = site_finish.short('Home Maintenance Budget Spreadsheet with Repairs and Costs for the Family Home', n)
            self.assertTrue(0 < len(out) <= n)
            self.assertNotIn('...', out)

    @unittest.skipUnless(shutil.which('node'), 'Node is needed')
    def test_page_with_a_script_error_is_left_out_with_its_reason(self):
        import free_tools
        import gumroad_autolist as auto
        tools = [dict(t, js=t['js'] + 'function (') if t['slug'] == 'invoice-late-fee' else t for t in free_tools.TOOLS]
        with patch.object(free_tools, 'TOOLS', tools):
            urls = self.build()
        self.assertNotIn(BASE + '/tools/invoice-late-fee/', urls)
        self.assertIn(BASE + '/tools/invoice-due-date/', urls)
        self.assertIn('script error', auto.get(site_extras.LEFT_OUT_KEY, {}, self.db)['tools/invoice-late-fee'])


class Weight(Site):
    def test_pictures_are_light_and_never_move_the_page(self):
        from PIL import Image
        for n in range(1, 7):
            Image.effect_noise((1280, 720), 60).convert('RGB').save(self.site / f'listed-{n}' / 'cover.png')
        site_look.set_on(True, self.db)
        self.build()
        for path in self.site.rglob('*.html'):
            tags = re.findall(r'<img [^>]*>', path.read_text())
            for n, tag in enumerate(tags):
                rel = path.relative_to(self.site).as_posix() + ' ' + tag[:120]
                self.assertRegex(tag, r'width="\d+" height="\d+"', rel)
                source = re.search(r'src="([^"]+)"', tag).group(1)
                self.assertLessEqual((self.site / source[len(BASE) + 1:]).stat().st_size, 120 * 1024, rel)
                if n:
                    self.assertIn('loading="lazy"', tag, rel)


class NewYear(Site):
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
