"""P3-D-1: Cowork articles (path-b), comparison pages (path-i), glossary (path-j) and mini-guides (path-g) as site
drafts: same truth gate, owner approval (3 a day, never auto), only visible products linked, no [CHECK] text and no
raw tables on a public page, glossary links to our own published articles only."""
import datetime as dt
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import cowork_gate
import guardrails
import gumroad_autolist as auto
import mockups
import site_articles
import site_seo
from tests.test_cxcd_listing import ReadyPacksFixture

NOW = dt.datetime(2026, 12, 16, 7, tzinfo=dt.timezone.utc)
WORDS = ' '.join(['Write each cost on the day you pay it so the list stays easy to read later.'] * 9)

GUIDE = """# Monthly Records Checklist

**Meta description:**

*Record keeping only.*

- [ ] List every invoice you sent this month.
- [ ] Mark each invoice as paid or unpaid.
- [ ] Keep business costs separate from personal costs.

""" + WORDS + """

It does not treat any condition.
It costs $10 a month.

| Product | Good for | Tabs named on page [CHECK in file] |
|---|---|---|
| Weekly Sheet | weekly costs | Costs, Summary |

The sheet has a summary tab [CHECK].

Get the sheet: [Weekly Sheet](https://example.gumroad.com/l/pack-51)
"""


class CommittedDrafts(unittest.TestCase):
    def test_all_four_cowork_sets_are_drafts(self):
        slugs = {a['slug'] for a in site_articles.load()}
        for slug in ('how-to-list-every-debt-before-a-payment-plan', 'snowball-or-avalanche-how-to-choose-a-payment-order',
                     'which-job-resume-kit', 'debt-snowball-vs-avalanche-tracker', 'glossary',
                     'weekly-focus-planning-routine', 'new-year-money-reset-checklist'):
            self.assertIn(slug, slugs)
        self.assertGreaterEqual(len(slugs), 40)

    def test_every_draft_passes_the_gate_and_has_no_check_or_table_after_tidy(self):
        for article in site_articles.load():
            self.assertEqual(cowork_gate.title_problems(article['title']), [], article['slug'])
            body, _removed = site_articles.tidy(article['body'])
            self.assertEqual(cowork_gate.clean(body)[1], [], article['slug'])
            self.assertNotIn('[CHECK', body, article['slug'])
            self.assertFalse(any(line.strip().startswith('|') for line in body.split('\n')), article['slug'])
            self.assertNotIn('Meta description', body, article['slug'])
            self.assertNotRegex(body, r'gumroad\.com', article['slug'])          # store account never committed
            self.assertIn('(product:pack-', body, article['slug'])


class ShortPages(unittest.TestCase):
    def test_gate_checkboxes_promises_money_and_length(self):
        article, report = site_articles.short_page(GUIDE)
        self.assertIsNotNone(article, report)
        self.assertIn('- List every invoice you sent this month.', article['body'])
        self.assertNotIn('[ ]', article['body'])
        self.assertNotIn('treat any condition', article['body'])
        self.assertNotIn('$10', article['body'])
        self.assertIn('(product:pack-51)', article['body'])
        self.assertIsNone(site_articles.short_page(GUIDE.replace(WORDS, ''))[0])            # too short
        self.assertIsNone(site_articles.short_page(GUIDE.split('Get the sheet')[0] + WORDS)[0])   # no product link
        self.assertIsNone(site_articles.short_page(GUIDE.replace('Monthly Records', 'ADHD Records'))[0])

    def test_hidden_code_loses_its_link_and_names_are_never_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / 'src'
            src.mkdir()
            (src / 'guide.md').write_text(GUIDE.replace('pack-51', 'pack-51') + '\nAlso [Old](https://example.gumroad.com/l/pack-12)\n')
            (src / 'README.md').write_text('# readme')
            done, _ = site_articles.import_short([src], Path(tmp) / 'out', hidden={'pack-12'})
            self.assertEqual(done, ['guide'])
            text = (Path(tmp) / 'out' / 'guide.md').read_text()
            self.assertNotIn('product:pack-12', text)
            self.assertEqual(site_articles.import_short([src], Path(tmp) / 'out')[0], [])

    def test_tidy_tables_and_check_marks(self):
        body, removed = site_articles.tidy(site_articles.parse(GUIDE)['body'])
        self.assertIn('- Weekly Sheet — weekly costs — Costs, Summary', body)
        self.assertNotIn('Tabs named on page', body)
        self.assertNotIn('summary tab', body)
        self.assertEqual(len(removed), 1)

    def test_internal_links_only_to_published_articles(self):
        text = 'Read: [Debts](path-b/articles/how-to-list-debts.md) · [Gone](path-b/articles/not-there.md)'
        out = site_articles.internal_links(text, 'https://o.github.io/s', {'how-to-list-debts'})
        self.assertIn('[Debts](https://o.github.io/s/blog/how-to-list-debts/)', out)
        self.assertIn('Gone', out)
        self.assertNotIn('not-there', out)

    def test_meta_parse_accepts_plain_and_empty_lines(self):
        parsed = site_articles.parse('# T\n\n**Meta description:**\n\nMeta description: Real words.\n\nBody.')
        self.assertEqual(parsed['meta'], 'Real words.')
        self.assertEqual(parsed['body'], 'Body.')


@unittest.skipUnless(mockups.available(), 'Pillow and Poppler required')
class Published(ReadyPacksFixture):
    def setUp(self):
        super().setUp()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name) / 'articles'
        self.folder.mkdir()
        article, report = site_articles.short_page(GUIDE)
        self.assertIsNotNone(article, report)
        (self.folder / 'monthly-records.md').write_text('# ' + article['title'] + '\n\n' + article['body'] + '\n')
        (self.folder / 'glossary.md').write_text(
            '# Record Keeping Words\n\n**Debt list.** A list of every debt in one place. ' + WORDS
            + '\nRead: [Monthly records](path-g/mini-guides/monthly-records.md) · [Missing](path-b/articles/missing.md)'
            + ' · Product: [Weekly Sheet](product:pack-51)\n')
        (self.folder / 'hidden-only.md').write_text(GUIDE.replace('Monthly Records', 'Quarterly Records')
                                                    .replace('pack-51', 'pack-52').replace('**Meta description:**', ''))
        self.enterContext(mock.patch.object(site_articles, 'ARTICLES_DIR', self.folder))
        import tg_listed
        for aid in (51, 52):
            tg_listed.set_listed(aid, f'https://example.gumroad.com/l/pack-{aid}', self.db, NOW)
        with auto.connect(self.db) as conn:
            conn.execute("INSERT INTO gumroad_attempts VALUES(52,1,'2026-12-15','listed','prod52',"
                         "'https://example.gumroad.com/l/pack-52','paid','Resume')")
        auto.put('public_store_check', {'day': '2026-12-16', 'hidden': [{'id': 'prod52', 'reason': 'section'}]}, self.db)

    def test_owner_approval_visible_product_only_clean_pages(self):
        import auto_approve
        import listed_site
        ids = site_articles.queue(self.db, NOW)
        self.assertEqual(len(ids), 3)
        self.assertFalse(any(auto_approve.is_product_draft(i) for i in guardrails.pending(self.db)))
        site = self.products / 'public'
        listed_site.build(self.db, site, self.products)
        self.assertFalse((site / 'blog').exists())                              # nothing before the owner says yes
        for aid in ids:
            guardrails.decide(aid, True, self.db)
        listed_site.build(self.db, site, self.products)
        base = listed_site.selltest_site.base_url(self.db)
        guide = (site / 'blog' / 'monthly-records' / 'index.html').read_text()
        self.assertIn('href="' + base + '/listed-51/"', guide)
        for bad in ('[CHECK', '| ', '[ ]', 'Meta description', '$10'):
            self.assertNotIn(bad, guide)
        self.assertIn('<meta name="description" content="Monthly Records Checklist: ', guide)
        glossary = (site / 'blog' / 'glossary' / 'index.html').read_text()
        self.assertIn('href="' + base + '/blog/monthly-records/"', glossary)   # link to our own published page
        self.assertNotIn('path-b', glossary)
        self.assertNotIn('missing', glossary)
        self.assertFalse((site / 'blog' / 'hidden-only').exists())              # only a hidden product: held
        self.assertEqual(site_seo.check_site(site, base), [])


if __name__ == '__main__':
    unittest.main()
