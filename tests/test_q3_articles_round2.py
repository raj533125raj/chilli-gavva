"""Q3-D-1: articles round 2 — 10 January drafts (budget reset, habit start, debt plan), each linking 1-2 real
products from the product facts sheet; same truth gate as every Cowork article; owner approves (3 a day, never
auto); a page is published only with a verified live + visible product."""
import datetime as dt
from pathlib import Path
import re
import shutil
import sys
import tempfile
import unittest
from unittest import mock

import cowork_gate
import guardrails
import mockups
import sell_ready
import site_articles
from tests.test_cxcd_listing import ReadyPacksFixture

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'cowork_content' / 'articles-q3'
sys.path.insert(0, str(ROOT / 'tools'))
import import_cowork_articles as articles_tool  # noqa: E402

NOW = dt.datetime(2026, 12, 17, 7, tzinfo=dt.timezone.utc)
ROUND2 = sorted(p.stem for p in SOURCE.glob('*.md'))
REAL_PACKS = {'pack-12', 'pack-13', 'pack-16', 'pack-17', 'pack-22', 'pack-31', 'pack-32'}   # product-facts.md launch list
TOPICS = {'budget': r'budget|spending|costs?\b', 'habit': r'habit', 'debt': r'debt'}


class Drafts(unittest.TestCase):
    def test_ten_january_drafts_cover_the_three_topics(self):
        self.assertEqual(len(ROUND2), 10)
        titles = ' '.join(site_articles.parse((SOURCE / (s + '.md')).read_text())['title'].lower() for s in ROUND2)
        for topic, rx in TOPICS.items():
            self.assertRegex(titles, rx, topic)
        self.assertGreaterEqual(sum('january' in s or 'new-year' in s or 'new-term' in s or 'the-year' in s
                                    for s in ROUND2), 7)

    def test_each_imported_article_passes_the_gate_with_nothing_removed(self):
        for slug in ROUND2:
            text = (SOURCE / (slug + '.md')).read_text()
            article, report = articles_tool.gate(articles_tool.parse(text))
            self.assertIsNotNone(article, slug)
            self.assertEqual(report, [], slug)
            self.assertGreaterEqual(len(re.findall(r"[A-Za-z']+", article['body'])), articles_tool.MIN_WORDS)
            self.assertFalse(sell_ready.check_money_text(article['body']), slug)

    def test_each_links_one_or_two_real_products_and_is_in_site_articles(self):
        for slug in ROUND2:
            committed = ROOT / 'site_articles' / (slug + '.md')
            self.assertTrue(committed.is_file(), slug)
            body = committed.read_text()
            packs = set(re.findall(r'\(product:(pack-\d+)\)', body))
            self.assertTrue(1 <= len(packs) <= 2, (slug, packs))
            self.assertLessEqual(packs, REAL_PACKS, slug)
            self.assertNotIn('gumroad.com', body)
            for sentence in cowork_gate.sentences(body):
                self.assertEqual(cowork_gate.sentence_problems(sentence), [], (slug, sentence))

    def test_no_new_slug_repeats_an_older_article(self):
        older = {p.stem for p in (ROOT / 'site_articles').glob('*.md')} - set(ROUND2)
        self.assertFalse(set(ROUND2) & older)
        self.assertEqual(len(older) + 10, len(list((ROOT / 'site_articles').glob('*.md'))))


@unittest.skipUnless(mockups.available(), 'Pillow and Poppler required')
class OwnerApproval(ReadyPacksFixture):
    def setUp(self):
        super().setUp()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name) / 'articles'
        self.folder.mkdir()
        for slug in ROUND2:
            shutil.copy(ROOT / 'site_articles' / (slug + '.md'), self.folder / (slug + '.md'))
        self.enterContext(mock.patch.object(site_articles, 'ARTICLES_DIR', self.folder))
        import tg_listed
        tg_listed.set_listed(51, 'https://example.gumroad.com/l/pack-12', self.db, NOW)   # the debt sheet
        tg_listed.set_listed(52, 'https://example.gumroad.com/l/pack-32', self.db, NOW)   # the subscription sheet

    def test_three_a_day_owner_only_and_published_only_with_a_verified_product(self):
        import auto_approve
        import listed_site
        import site_seo
        days = []
        for n in range(4):
            days.append(site_articles.queue(self.db, NOW + dt.timedelta(days=n)))
        self.assertEqual([len(d) for d in days], [3, 3, 3, 1])
        self.assertEqual(site_articles.queue(self.db, NOW + dt.timedelta(days=3)), [])   # max 3 a day, once each
        ids = [i for d in days for i in d]
        self.assertFalse(any(auto_approve.is_product_draft(i) for i in guardrails.pending(self.db)))
        site = self.products / 'public'
        listed_site.build(self.db, site, self.products)
        self.assertFalse((site / 'blog').exists())                             # nothing before the owner says yes
        for aid in ids:
            guardrails.decide(aid, True, self.db)
        listed_site.build(self.db, site, self.products)
        base = listed_site.selltest_site.base_url(self.db)
        built = {p.parent.name for p in (site / 'blog').glob('*/index.html')} & set(ROUND2)
        linked = {s for s in ROUND2 if re.search(r'product:pack-(?:12|32)\)', (self.folder / (s + '.md')).read_text())}
        self.assertEqual(built, linked)                                        # pack-12 / pack-32 only are live here
        for slug in built:
            page = (site / 'blog' / slug / 'index.html').read_text()
            self.assertRegex(page, re.escape(base) + r'/listed-5[12]/')
            self.assertNotIn('product:', page)
        self.assertEqual(site_seo.check_site(site, base), [])


if __name__ == '__main__':
    unittest.main()
