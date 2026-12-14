"""CUC-1 / CUC-2: Cowork articles -> gated article drafts -> owner approval -> article pages with title, meta,
3 FAQ and a related product card. Links only to a live product the robot can verify; broken / hidden links
removed; product sentences pass the claim check against the pack's real files."""
import datetime as dt
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("CHILLI_TEST", "1")

import auto_approve  # noqa: E402
import cowork_gate  # noqa: E402
import guardrails  # noqa: E402
import gumroad_autolist as auto  # noqa: E402
import listed_site  # noqa: E402
import mockups  # noqa: E402
import site_articles  # noqa: E402
import site_seo  # noqa: E402
import tg_listed  # noqa: E402
from tests.test_cxcd_listing import ReadyPacksFixture  # noqa: E402
from tools import import_cowork_articles as importer  # noqa: E402

NOW = dt.datetime(2026, 12, 14, 7, tzinfo=dt.timezone.utc)
FILLER = " ".join(["Write each row on the same day so the details stay fresh and easy to find later."] * 30)

ARTICLE = """# How to Track Weekly Costs in a Simple Sheet

**Meta description:** Track weekly costs in one simple sheet: one row per cost, a weekly check and a short list of mistakes to avoid.

A weekly cost sheet keeps every cost in one place. """ + FILLER + """

This method will get you hired and is guaranteed to work.
It costs $10 a month.

## Step 1: Make one row per cost

Add a row for every cost the same day you pay it. Keep the date, the item and the amount column together.

## Step 2: Check it once a week

Once a week, sort the sheet by date and look at the newest rows.

## Common mistakes

- Waiting days before adding a cost.
- Using different words for the same category.

## Where a ready-made sheet fits

Our pack includes 12 tabs and a PDF guide. Open the sheet and add your first row. Here is the pack: [weekly sheet](https://example.gumroad.com/l/p51). Also see [an old pack](https://example.gumroad.com/l/pack-99).

## Another product

Try [the resume pack](https://example.gumroad.com/l/p52) for job search records.
"""


class Gate(unittest.TestCase):
    def test_untrusted_sentences_removed_whole(self):
        article, report = importer.gate(importer.parse(ARTICLE))
        self.assertIsNotNone(article)
        self.assertNotIn("hired", article["body"])
        self.assertNotIn("$", article["body"])
        reasons = " ".join(report)
        self.assertIn("promise", reasons)
        self.assertIn("money amount", reasons)
        self.assertIn("Step 2: Check it once a week", article["body"])

    def test_title_with_condition_word_or_short_text_not_imported(self):
        article, report = importer.gate(importer.parse(ARTICLE.replace("Simple Sheet", "ADHD Sheet")))
        self.assertIsNone(article)
        self.assertIn("title", report[-1])
        article, report = importer.gate(importer.parse("# Short\n\nToo short to be useful."))
        self.assertIsNone(article)

    def test_gate_words(self):
        self.assertIn("off-limits topic", cowork_gate.sentence_problems("Plan your fish farm costs."))
        self.assertTrue(cowork_gate.sentence_problems("This planner treats ADHD."))
        self.assertEqual(cowork_gate.sentence_problems("It does not promise any result."), [])

    def test_importer_writes_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            src, out = Path(tmp) / "src", Path(tmp) / "out"
            src.mkdir()
            (src / "Weekly Costs.md").write_text(ARTICLE)
            importer.main([str(src), "--out", str(out)])
            self.assertEqual([p.name for p in out.glob("*.md")], ["weekly-costs.md"])
            loaded = site_articles.load(out)[0]
            self.assertEqual(loaded["slug"], "weekly-costs")
            self.assertTrue(loaded["meta"].startswith("Track weekly costs"))

    def test_committed_articles_pass_the_gate_again(self):
        articles = site_articles.load()
        self.assertGreaterEqual(len(articles), 15)
        for article in articles:
            self.assertEqual(cowork_gate.title_problems(article["title"]), [], article["slug"])
            kept, removed = cowork_gate.clean(article["body"])
            self.assertEqual(removed, [], article["slug"])
            self.assertLessEqual(len(article["meta"]), 155)


class Queue(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = os.path.join(tmp.name, "robot.db")
        self.folder = Path(tmp.name) / "articles"
        self.folder.mkdir()
        for n in range(5):
            (self.folder / f"article-{n}.md").write_text(ARTICLE.replace("Simple Sheet", f"Sheet {n}"))

    def test_three_a_day_once_each_owner_decides(self):
        first = site_articles.queue(self.db, NOW, self.folder)
        self.assertEqual(len(first), 3)
        self.assertEqual(site_articles.queue(self.db, NOW, self.folder), [])
        second = site_articles.queue(self.db, NOW + dt.timedelta(days=1), self.folder)
        self.assertEqual(len(second), 2)
        self.assertEqual(site_articles.queue(self.db, NOW + dt.timedelta(days=2), self.folder), [])
        items = guardrails.pending(self.db)
        self.assertEqual({i["kind"] for i in items}, {"site_article"})
        self.assertFalse(any(auto_approve.is_product_draft(i) for i in items))   # never auto-approved
        self.assertEqual(site_articles.approved_slugs(self.db), set())
        guardrails.decide(first[0], True, self.db)
        self.assertEqual(site_articles.approved_slugs(self.db), {"article-0"})


@unittest.skipUnless(mockups.available(), "Pillow and Poppler required")
class Pages(ReadyPacksFixture):
    def setUp(self):
        super().setUp()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name) / "articles"
        self.folder.mkdir()
        article, _ = importer.gate(importer.parse(ARTICLE))
        (self.folder / "weekly-costs.md").write_text(importer.render(article))
        only52 = ARTICLE.replace("https://example.gumroad.com/l/p51", "https://example.gumroad.com/l/gone")
        article, _ = importer.gate(importer.parse(only52.replace("Simple Sheet", "Resume Sheet")))
        (self.folder / "resume-only.md").write_text(importer.render(article))
        self.enterContext(mock.patch.object(site_articles, "ARTICLES_DIR", self.folder))
        for aid in (51, 52):
            tg_listed.set_listed(aid, f"https://example.gumroad.com/l/p{aid}", self.db, NOW)
        with auto.connect(self.db) as conn:
            conn.execute("INSERT INTO gumroad_attempts VALUES(52,1,'2026-12-13','listed','prod52',"
                         "'https://example.gumroad.com/l/p52','paid','Resume')")
        auto.put("public_store_check", {"day": "2026-12-14", "api": 2, "public": 1,
                                        "hidden": [{"id": "prod52", "name": "Resume", "reason": "section"}]}, self.db)

    def build(self):
        ids = site_articles.queue(self.db, NOW)
        for aid in ids:
            guardrails.decide(aid, True, self.db)
        site = self.products / "public"
        listed_site.build(self.db, site, self.products)
        return site, listed_site.selltest_site.base_url(self.db)

    def test_article_page_verified_links_faq_card_and_claims(self):
        site, base = self.build()
        page = (site / "blog" / "weekly-costs" / "index.html").read_text()
        self.assertIn("<title>How to Track Weekly Costs in a Simple Sheet</title>", page)
        self.assertIn('<meta name="description" content="Track weekly costs in one simple sheet', page)
        self.assertIn('href="' + base + '/listed-51/"', page)                # verified link -> our product page
        self.assertNotIn("pack-99", page)                                    # broken link: text only
        self.assertIn("an old pack", page)
        self.assertNotIn("/l/p52", page)                                     # hidden product section removed
        self.assertNotIn("Another product", page)
        self.assertNotIn("12 tabs", page)                                    # claim not in the files
        self.assertNotIn("PDF guide", page)
        self.assertIn("Open the sheet and add your first row.", page)
        self.assertEqual(page.count("<h3>"), 3)
        self.assertIn("FAQPage", page)
        self.assertIn('src="' + base + '/listed-51/cover.png"', page)
        self.assertIn("Related product", page)
        self.assertEqual(site_seo.check_site(site, base), [])
        self.assertIn(base + "/blog/weekly-costs/", (site / "sitemap.xml").read_text())
        self.assertIn(base + "/blog/weekly-costs/", (site / "index.html").read_text())
        with guardrails.connect(self.db) as conn:
            logged = [r[0] for r in conn.execute("SELECT reason FROM claim_removals WHERE key='article:weekly-costs'")]
        self.assertTrue(any("not in files" in r for r in logged))

    def test_article_with_only_a_hidden_or_broken_product_is_held(self):
        site, base = self.build()
        self.assertFalse((site / "blog" / "resume-only").exists())

    def test_unapproved_article_not_published(self):
        site_articles.queue(self.db, NOW)
        site = self.products / "public"
        listed_site.build(self.db, site, self.products)
        self.assertFalse((site / "blog" / "weekly-costs").exists())


if __name__ == "__main__":
    unittest.main()
