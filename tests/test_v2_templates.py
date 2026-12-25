"""Job V2, paths C, D, F and I: the pages of the free templates, their shelf, their plan and the counted comparison."""
import datetime as dt
import html
import re
import sys
import zipfile
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gumroad_autolist as auto
import site_extras
import site_finish
import template_pages as tp
import template_plan as plan
from test_t4_a_extras import BASE, MODELS, Site

ITEMS = tp.everything()


def text_of(page):
    body = re.sub(r'<(script|style)[^>]*>.*?</\1>', ' ', page[page.find('<main'):page.find('</main>')], flags=re.S)
    return html.unescape(re.sub(r'<[^>]+>', ' ', body))


class Pages(Site):
    def ready(self):
        plan.all_online(self.db)
        with patch.object(site_extras, 'PARTS', (('template_pages', 'templates'),)):
            return self.build()

    def read(self, slug):
        return (self.site / 'templates' / slug / 'index.html').read_text() if slug else (self.site / 'templates' / 'index.html').read_text()

    def test_every_page_is_complete_and_light(self):
        upload = self.products / 'upload' / 'p1'
        upload.mkdir(parents=True)
        with zipfile.ZipFile(upload / 'product.zip', 'w') as z:
            z.write(site_extras.ASSETS / 'templates/net-worth-sheet/net-worth-sheet.xlsx', 'budget.xlsx')
            z.writestr('README.md', 'x')
        urls = self.ready()
        self.assertEqual(auto.get(site_extras.LEFT_OUT_KEY, {}, self.db), {})
        self.assertEqual(len(urls), len(ITEMS) + 1)
        titles = set()
        for item in ITEMS:
            page = self.read(item['slug'])
            with self.subTest(item['slug']):
                self.assertEqual(site_finish.detail_problems(page, self.site, BASE), [])
                titles.add(re.search(r'<title>(.*?)</title>', page)[1])
                main = page[page.find('<main'):]
                self.assertLess(main.find(' download>'), main.find('class="shot"'), 'the button comes before the picture')
                before = len(re.sub(r'<[^>]+>', '', re.sub(r'<style>.*?</style>|<nav.*?</nav>', '', main[:main.find(' download>')], flags=re.S)))
                self.assertLess(before, 280, 'the button must be on the first phone screen')
                useful = main[main.find('class="lead"'):main.find('</section>')]
                count = len(re.sub(r'<[^>]+>', ' ', useful).split())
                self.assertTrue(150 <= count <= 290, count)
                self.assertEqual(page.count('class="faq-question"'), 3)
                self.assertLessEqual(page.count('class="one-pack"'), 1)
                self.assertEqual(page.count('rel="noopener" href="https://example.gumroad.com'), 1, 'one product, never more')
                self.assertIn('utm_', page)
                mine = self.site / 'templates' / item['slug']
                self.assertLess(len(page.encode()) + (mine / 'picture.jpg').stat().st_size, 200 * 1024)
                more = re.search(r'<h2>More free files</h2><ul>(.*?)</ul>', page, re.S)[1]
                self.assertEqual(more.count('<li>'), 3)
                for link in re.findall(r'href="' + re.escape(BASE) + r'/([^"#?]+)"', more) + re.findall(r'href="' + re.escape(BASE) + r'/(templates/[^"#?]+)" download', page):
                    self.assertTrue((self.site / link).exists(), link)
        self.assertEqual(len(titles), len(ITEMS))
        counted = self.read('grocery-list')
        self.assertIn('<td>Tabs</td><td>2</td><td>2</td>', counted)
        self.assertNotIn('Counted in the files', self.read('gradebook'))       # that pack has no file here: no numbers, no claim

    def test_shelf_groups_search_and_links(self):
        self.ready()
        page = self.read('')
        self.assertEqual(site_finish.script_problem(page), '')
        for item in ITEMS:
            self.assertIn(f'{BASE}/templates/{item["slug"]}/', page)
        self.assertEqual(page.count('<section class="shelf">'), len({i['group'] for i in ITEMS}))
        self.assertIn('type="search"', page)
        self.assertNotIn('New this week', page)        # nothing is new when everything came on one day
        first = len(page.encode()) + 6 * 20 * 1024
        self.assertLess(first, 250 * 1024)
        home = (self.site / 'index.html').read_text()
        self.assertIn('templates/', home)

    def test_a_missing_file_leaves_out_one_page_only(self):
        real = site_extras.copy_asset
        with patch.object(site_extras, 'copy_asset', lambda ctx, name, target: '' if name == 'templates/fuel-log/fuel-log.xlsx' else real(ctx, name, target)):
            with self.assertLogs('site_extras', 'WARNING'):
                self.ready()
        self.assertFalse((self.site / 'templates' / 'fuel-log' / 'index.html').exists())
        for path in (self.site / 'templates').rglob('index.html'):
            self.assertNotIn('templates/fuel-log/', path.read_text())


class Pack(Site):
    def test_no_strange_pack(self):
        def m(n, title):
            return dict(MODELS[0], pack_id=n, title=title)
        models = [m(1, 'Pet Care Expense Tracker Spreadsheet for Owners'), m(2, 'Home Maintenance Budget Spreadsheet'), m(3, 'Budget Spreadsheet - See your totals clearly'),
                  m(4, 'Inventory Order Tracker Spreadsheet for Small Shops'), m(5, 'College Textbook Expense Tracker Spreadsheet for Students')]
        self.assertEqual(tp.pick_pack(models, ('expense', 'budget'), 'budget')['pack_id'], 3)
        self.assertEqual(tp.pick_pack(models, ('home', 'maintenance', 'budget'), 'budget')['pack_id'], 2)
        self.assertEqual(tp.pick_pack(models, ('inventory', 'order'), 'small-business')['pack_id'], 4)
        self.assertEqual(tp.pick_pack(models, ('student', 'study', 'college', 'textbook'), 'students')['pack_id'], 5)
        self.assertIsNone(tp.pick_pack(models, ('guitar',), ''))


class Visits(Site):
    def test_a_sale_from_a_new_page_is_counted_under_its_own_kind(self):
        import datetime as dt
        import guardrails
        import sale_sources
        import site_visits
        now = dt.datetime(2027, 1, 10, 12, tzinfo=dt.timezone.utc)
        for n, (medium, page) in enumerate((('printable', 'invoice-template'), ('template', 'invoice-template'), ('guide', 'sum-by-month'), ('printable', 'habit-grid')), 1):
            with guardrails.connect(self.db) as conn:
                conn.execute('CREATE TABLE IF NOT EXISTS sales(id INTEGER PRIMARY KEY, ts TEXT, count INTEGER)')
                conn.execute('INSERT INTO sales(id,ts,count) VALUES(?,?,1)', (n, now.isoformat()))
                sale_sources.record(conn, f's{n}', n, dict(utm_source='site', utm_medium=medium, utm_campaign=page, price=500))
        self.assertEqual(site_visits.rows(self.db, now), {('template', 'invoice-template'): 2, ('answer', 'sum-by-month'): 1, ('printable', 'habit-grid'): 1})
        self.assertIn('site sales: invoice-template template 2, sum-by-month answer 1, habit-grid printable 1', site_visits.weekly_line(self.db, now))


class Plan(Site):
    def test_forty_days_ten_a_day_best_first(self):
        line = plan.waiting_line()
        self.assertEqual(len(line), len(set(line)))
        start, day_of, before = dt.datetime(2027, 1, 1, 6, tzinfo=dt.timezone.utc), {}, set()
        for n in range(40):
            now = start + dt.timedelta(days=n)
            state = plan.release(self.db, now)
            self.assertEqual(state, plan.release(self.db, now + dt.timedelta(hours=5)))       # a second build of the day changes nothing
            fresh = set(state) - before
            self.assertLessEqual(len(fresh), plan.PER_DAY)
            self.assertTrue(len(fresh) == plan.PER_DAY or len(state) == len(line))
            self.assertLessEqual(before, set(state))
            before, day_of = set(state), dict(state)
        self.assertEqual(set(day_of), set(line))
        self.assertIn('templates', line[:3])
        easy = [p for p in line if p.startswith('templates/') and p.split('/')[1] not in plan.HARD]
        self.assertLess(line.index(easy[0]), line.index('templates/invoice-template'))
        self.assertEqual(max(day_of.values()), f'{(start + dt.timedelta(days=-(-len(line) // plan.PER_DAY) - 1)).date()}')

    def test_only_released_pages_are_built_and_linked(self):
        with patch.object(site_extras, 'PARTS', (('template_pages', 'templates'),)):
            self.build()
        online = {p.parent.name for p in (self.site / 'templates').glob('*/index.html')}
        wanted = {p.split('/')[1] for p in auto.get(plan.STATE_KEY, {}, self.db) if p.startswith('templates/')}
        self.assertEqual(online, wanted)
        self.assertTrue(0 < len(online) <= plan.PER_DAY)
        for path in self.site.rglob('*.html'):
            for slug in re.findall(re.escape(BASE) + r'/templates/([a-z0-9-]+)/', path.read_text()):
                self.assertIn(slug, online)


del Site
