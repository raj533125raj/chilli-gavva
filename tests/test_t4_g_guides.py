"""T4-G: ten January guides: each answers one question, names one free tool or page that exists, links one real product,
and passes the same truth gate as every article. They wait for the owner's yes like all others."""
import re
import unittest

import cowork_gate
import free_printables
import free_tools
import public_catalog
import site_articles
import site_extras
from tests.test_t4_a_extras import BASE, Site

GUIDES = {
    'how-many-hours-a-day-to-study-for-an-exam': 'study-hours-planner',
    'how-to-set-a-freelance-hourly-rate': 'freelance-hourly-rate',
    'how-to-split-rent-with-roommates-by-income': 'rent-and-bills-split',
    'how-much-to-save-each-month-for-yearly-bills': 'sinking-fund-calculator',
    'how-to-calculate-a-late-fee-on-an-invoice': 'invoice-late-fee',
    'does-your-resume-match-the-job-ad': 'resume-keyword-match',
    'what-to-write-in-a-job-application-tracker': 'job-application-list',
    'how-to-fill-in-a-monthly-budget-worksheet': 'monthly-budget',
    'how-to-start-a-habit-tracker-in-january': 'habit-grid',
    'how-long-will-it-take-to-pay-off-my-debt': 'debt-payoff-calculator',
}
SHORT = {i['slug']: i['short'] for i in free_tools.TOOLS + free_printables.PRINTABLES}


class Guides(Site):
    def test_each_guide_is_true_and_has_one_tool_and_one_product(self):
        articles = {a['slug']: a for a in site_articles.load()}
        for slug, item in GUIDES.items():
            article = articles[slug]
            self.assertEqual(cowork_gate.title_problems(article['title']), [], slug)
            self.assertEqual(cowork_gate.clean(article['body'])[1], [], slug)
            self.assertTrue(80 <= len(article['meta']) <= 155, slug)
            self.assertGreaterEqual(len(article['body'].split()), 300, slug)
            self.assertEqual(article['body'].count('ur free ' + SHORT[item]), 1, slug)
            self.assertEqual(len(re.findall(r'\]\(product:pack-\d+\)', article['body'])), 1, slug)

    def test_the_named_tool_becomes_a_link_only_when_it_is_online(self):
        for slug in GUIDES:
            article = next(a for a in site_articles.load() if a['slug'] == slug)
            folder = self.site / 'blog' / slug
            folder.mkdir(parents=True)
            body = ''.join(site_articles._block_html(t) for _h, t in site_articles._sections(article['body']))
            (folder / 'index.html').write_text(public_catalog.page(article['title'], article['meta'], f'{BASE}/blog/{slug}/',
                                               re.sub(r'<a href="product:[^>]*>([^<]*)</a>', r'\1', body), base=BASE, db_path=self.db))
        self.assertEqual(site_extras.link_guides(self.site, BASE), 0)
        self.build()
        for slug, item in GUIDES.items():
            text = (self.site / 'blog' / slug / 'index.html').read_text()
            self.assertEqual(len(re.findall(r'href="' + BASE + r'/(?:tools|printables)/' + item + '/"', text)), 1, slug)
        self.assertEqual(site_extras.link_guides(self.site, BASE), 0)   # a second run changes nothing
        self.assertTrue((self.site / 'guides' / 'index.html').is_file())


if __name__ == '__main__':
    unittest.main()
