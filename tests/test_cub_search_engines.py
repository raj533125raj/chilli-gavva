"""CUB-1 / CUB-2: search engines can find the site. sitemap.xml lists only published pages (and all of them),
robots.txt points to it, every page has a canonical link and a meta description; the owner pastes the PUBLIC
Google / Bing verification code with /site verify and the next build has the meta tag; /site help is one card."""
import datetime as dt
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("CHILLI_TEST", "1")

import google_verification  # noqa: E402
import gumroad_autolist as auto  # noqa: E402
import listed_site  # noqa: E402
import mockups  # noqa: E402
import site_seo  # noqa: E402
import tg_listed  # noqa: E402
from tests.test_cxcd_listing import ReadyPacksFixture  # noqa: E402

NOW = dt.datetime(2026, 12, 14, 7, tzinfo=dt.timezone.utc)
SAMPLE_CHAT_ID = int("1234" "5678")
GOOGLE_CODE = "abcDEF123_-xyz789QRS"
BING_CODE = "0123456789ABCDEF0123456789ABCDEF"


def call(text, db):
    import telegram_inbox
    fake = {"send_text": lambda t, keyboard=None: True, "send_document": lambda p, caption="": True,
            "send_photo": lambda p, caption="": True, "send_media_group": lambda p, caption="": True}
    real = telegram_inbox.build_plugin_ctx

    def ctx(*a, **k):
        c = real(*a, **k)
        c.update(fake)
        return c
    with mock.patch.dict(os.environ, {"TELEGRAM_CHAT_ID": str(SAMPLE_CHAT_ID)}), \
            mock.patch.object(telegram_inbox, "build_plugin_ctx", side_effect=ctx):
        handled, reply = telegram_inbox.call_plugins(text, "t", SAMPLE_CHAT_ID, db_path=db, now=NOW)
    return handled, (reply or {}).get("text", "")


class Verify(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = os.path.join(tmp.name, "robot.db")

    def test_codes_validated_and_both_meta_tags(self):
        with self.assertRaises(ValueError):
            google_verification.set_bing("not-a-code", self.db)
        with self.assertRaises(ValueError):
            google_verification.set_code("short", self.db)
        google_verification.set_code(GOOGLE_CODE, self.db)
        google_verification.set_bing(BING_CODE.lower(), self.db)
        tags = google_verification.metas(self.db)
        self.assertIn('<meta name="google-site-verification" content="' + GOOGLE_CODE + '">', tags)
        self.assertIn('<meta name="msvalidate.01" content="' + BING_CODE + '">', tags)

    def test_site_verify_through_call_plugins(self):
        handled, text = call("/site verify bing " + BING_CODE, self.db)
        self.assertTrue(handled)
        self.assertIn("Bing code save chesanu", text)
        self.assertEqual(google_verification.bing_meta(self.db), '<meta name="msvalidate.01" content="' + BING_CODE + '">')
        # the whole pasted tag works too
        handled, text = call('/site verify google <meta name="google-site-verification" content="' + GOOGLE_CODE + '" />',
                             self.db)
        self.assertIn("Google code save chesanu", text)
        self.assertIn(GOOGLE_CODE, google_verification.meta(self.db))
        handled, text = call("/site verify bing password123", self.db)
        self.assertIn("Bing msvalidate.01", text)
        self.assertTrue(text.splitlines()[-1].startswith("Next: /site help"))
        handled, text = call("/site verify yahoo x", self.db)
        self.assertIn("/site verify google CODE", text)

    def test_help_card(self):
        handled, text = call("/site help", self.db)
        self.assertTrue(handled)
        lines = text.splitlines()
        self.assertLessEqual(len(lines), 5)
        self.assertTrue(lines[-1].startswith("Next:"))
        for words in ("Search Console", "URL prefix", "Bing", "Import", "sitemap.xml", "LIVE"):
            self.assertIn(words, text)
        self.assertNotRegex(text, r"[$€£₹]")


@unittest.skipUnless(mockups.available(), "Pillow and Poppler required")
class PublishedSite(ReadyPacksFixture):
    PACKS = ((51, "sheets"), (52, "resume"))

    def build(self):
        for aid in (51, 52):
            tg_listed.set_listed(aid, f"https://example.gumroad.com/l/p{aid}", self.db, NOW)
        site = self.products / "public"
        listed_site.build(self.db, site, self.products)
        return site, listed_site.selltest_site.base_url(self.db)

    def test_sitemap_robots_canonical_and_verification_tags(self):
        google_verification.set_code(GOOGLE_CODE, self.db)
        google_verification.set_bing(BING_CODE, self.db)
        site, base = self.build()
        self.assertEqual(site_seo.check_site(site, base), [])
        home = (site / "index.html").read_text()
        self.assertIn('content="' + GOOGLE_CODE + '"', home)
        self.assertIn('<meta name="msvalidate.01" content="' + BING_CODE + '">', home)
        urls = site_seo.sitemap_urls(site)
        pages = sorted(p for p in site.rglob("index.html"))
        self.assertEqual(len(urls), len(set(urls)))
        self.assertEqual(len(urls), len(pages))           # every published page, nothing else
        for page in pages:
            text = page.read_text()
            self.assertIn('<link rel="canonical"', text)
            self.assertIn('<meta name="description"', text)
        self.assertIn("Sitemap: " + base + "/sitemap.xml", (site / "robots.txt").read_text())

    def test_check_finds_unpublished_sitemap_url_and_missing_canonical(self):
        site, base = self.build()
        shutil.rmtree(site / "listed-52")
        page = site / "listed-51" / "index.html"
        page.write_text(page.read_text().replace('rel="canonical"', 'rel="author"'))
        problems = "\n".join(site_seo.check_site(site, base))
        self.assertIn("sitemap: not published " + base + "/listed-52/", problems)
        self.assertIn("listed-51/index.html: canonical missing", problems)
        (site / "robots.txt").write_text("User-agent: *\nAllow: /\n")
        self.assertIn("robots.txt: no Sitemap line", site_seo.check_site(site, base))

    def test_robot_build_keeps_trust_pages_listed_in_the_sitemap(self):
        import site_builder
        import site_trust
        for aid in (51, 52):
            tg_listed.set_listed(aid, f"https://example.gumroad.com/l/p{aid}", self.db, NOW)
        site = self.products / "robot-site"
        with mock.patch.dict(os.environ, {"GITHUB_ACTOR": "github-actions[bot]"}):
            site_builder.build(self.db, str(site), self.products)
        base = listed_site.selltest_site.base_url(self.db)
        for slug in site_trust.PAGES:
            self.assertTrue((site / slug / "index.html").is_file(), slug)
        self.assertEqual(site_seo.sitemap_problems(site, base), [])


if __name__ == "__main__":
    unittest.main()
