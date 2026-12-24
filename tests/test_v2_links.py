"""Job V2, path F: titles, descriptions, links in and out, and the 85 guides that name a fitting free file."""
import json
import re
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import page_links
import public_catalog
import site_articles
import site_finish
import template_links
import template_pages
import template_plan as plan
from test_t4_a_extras import BASE, Site

MINE = ('templates', 'spreadsheet-help', 'which', 'es')


class Whole(Site):
    def test_the_whole_plan_online(self):
        plan.all_online(self.db)
        guides = [a['slug'] for a in site_articles.load()]
        for a in site_articles.load():
            folder = self.site / 'blog' / a['slug']
            folder.mkdir(parents=True)
            (folder / 'index.html').write_text(public_catalog.page(a['title'], a['meta'], f"{BASE}/blog/{a['slug']}/", '<p>Text.</p>', base=BASE, db_path=self.db))
        self.build()
        mine = [p.parent.relative_to(self.site).as_posix() for m in MINE for p in (self.site / m).rglob('index.html')]
        self.assertEqual(set(mine), set(plan.waiting_line()))
        self.assertEqual([p for p in page_links.problems(self.site, BASE) if p.startswith(MINE)], [])     # three ways in, three ways out
        titles, abouts, leads = {}, {}, {}
        dates = {u.find('{%s}loc' % site_finish.NS).text: u.find('{%s}lastmod' % site_finish.NS) for u in ET.parse(self.site / 'sitemap.xml').getroot()}
        for rel in mine:
            text = (self.site / rel / 'index.html').read_text()
            for store, found in ((titles, re.search('<title>(.*?)</title>', text)[1]), (abouts, re.search('name="description" content="(.*?)"', text)[1]),
                                 (leads, re.search(r'<main.*?</h1>.*?<p[^>]*>(.*?)</p>', text, re.S)[1])):
                self.assertNotIn(found, store, rel)
                store[found] = rel
            self.assertIsNotNone(dates[f'{BASE}/{rel}/'], rel)
            for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, re.S):
                data = json.loads(block)
                self.assertNotIn(data['@type'], ('HowTo', 'Product', 'Review', 'AggregateRating'))         # nothing that is not on the page
                for q in data.get('mainEntity', []) if data['@type'] == 'FAQPage' else ():
                    self.assertIn('>' + q['name'].replace('&', '&amp;'), text.replace('&#x27;', "'").replace('&quot;', '"'))
        done = 0
        for slug in guides:
            text = (self.site / 'blog' / slug / 'index.html').read_text()
            found = re.findall(r'<section class="more text">.*?href="' + re.escape(BASE) + r'/(templates|spreadsheet-help)/', text, re.S)
            self.assertEqual(len(found), 1, slug)
            done += 1
        self.assertGreaterEqual(done, 85)
        self.assertEqual(template_links.link_guides(self.site, BASE), 0)      # a second run changes nothing

    def test_a_guide_names_a_file_only_when_it_is_online(self):
        folder = self.site / 'blog' / 'how-to-number-invoices'
        folder.mkdir(parents=True)
        (folder / 'index.html').write_text('<main></main>')
        self.assertEqual(template_links.link_guides(self.site, BASE), 0)
        known = {i['slug'] for i in template_pages.everything()}
        self.assertLessEqual({s for v in template_links.FITS.values() for s in v}, known)


if __name__ == '__main__':
    unittest.main()
