"""S1-E: every live product has a page on the site (or its reason in /site), and links 2 related products + its bundle."""
import re
import shutil
import sys
import os
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("CHILLI_TEST", "1")

import gumroad_autolist as auto  # noqa: E402
import gumroad_bundles  # noqa: E402
import listed_site  # noqa: E402
import tg_listed  # noqa: E402
import tg_site  # noqa: E402
import mockups  # noqa: E402
from test_cxcd_listing import NOW, ReadyPacksFixture  # noqa: E402


@unittest.skipUnless(mockups.available(), "Pillow and Poppler required")
class EveryListedProductHasAPage(ReadyPacksFixture):
    PACKS = ((51, "sheets"), (52, "resume"), (53, "biz_sheets"))

    def setUp(self):
        super().setUp()
        for aid in (51, 52, 53):
            tg_listed.set_listed(aid, f"https://example.gumroad.com/l/p{aid}", self.db, NOW)
        self.site = self.products / "public"

    def build(self):
        return listed_site.build(self.db, self.site, self.products)

    def page(self, aid):
        return (self.site / f"listed-{aid}" / "index.html").read_text()

    def upload(self, aid):
        return next((self.products / "upload").glob(f"{aid}-*"))

    def reasons(self):
        return {r["aid"]: (r["page"], r["reason"], r["why"]) for r in auto.get(listed_site.PAGES_KEY, [], self.db)}

    def test_every_pack_has_a_page_with_two_other_products(self):
        self.assertEqual(set(self.build()), {"listed-51", "listed-52", "listed-53"})
        for aid in (51, 52, 53):
            box = re.search(r'<section id="related">.*?</section>', self.page(aid)).group(0)
            self.assertEqual(set(re.findall(r"/listed-(\d+)/", box)), {"51", "52", "53"} - {str(aid)})
        self.assertEqual(listed_site.pages_line(self.db), "Product pages: 3/3 ✅")

    def test_a_refused_pack_gets_a_page_from_its_files_and_never_stops_the_others(self):
        real = listed_site.selltest_site.page_model

        def refuse(aid, *a, **k):
            if aid == 52:
                raise ValueError("Listing gate: page count/size")
            return real(aid, *a, **k)
        with mock.patch.object(listed_site.selltest_site, "page_model", side_effect=refuse):
            built = self.build()
        self.assertEqual(set(built), {"listed-51", "listed-52", "listed-53"})
        page = self.page(52)
        self.assertIn("https://example.gumroad.com/l/p52", page)
        self.assertIn('<link rel="canonical"', page)
        self.assertIn("/listed-52/", (self.site / "sitemap.xml").read_text())

    def test_missing_files_broken_link_and_hold_show_their_reason_in_site(self):
        shutil.rmtree(self.upload(52))
        with mock.patch("site_health.broken_links", return_value={"https://example.gumroad.com/l/p53"}):
            built = self.build()
        self.assertEqual(built, ["listed-51"])
        self.assertEqual(self.reasons()[52], (False, "files robot daggara levu", listed_site.DEFECT))
        self.assertEqual(self.reasons()[53], (False, "Gumroad link pani cheyyatledu", listed_site.HIDDEN))
        card = tg_site.short_card(self.db, NOW)
        self.assertIn("Product pages: 1/3; page lenivi: ", card)
        self.assertIn("files robot daggara levu 1 (#52)", card)
        self.assertLessEqual(len(card.splitlines()), 5)
        self.assertTrue(card.splitlines()[-1].startswith("Next:"))
        with mock.patch("product_builder.is_held", side_effect=lambda aid, db=None: aid == 51):
            self.build()
        self.assertEqual(self.reasons()[51], (False, "meeru hold lo pettaru", listed_site.HIDDEN))
        self.assertFalse((self.site / "listed-51").exists())

    def test_bundle_has_its_own_page_and_its_packs_link_to_it(self):
        folder = self.products / "bundles" / "60-home-bundle"
        folder.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(self.upload(51), folder)
        row = {"buyer": "home", "aid": 60, "members": [51, 53], "url": "https://example.gumroad.com/l/b60"}
        real = auto.records
        receipt = {"state": "listed", "product_id": "b60", "title": "Home Budget Bundle", "url": row["url"]}
        with mock.patch.object(gumroad_bundles, "rows", return_value=[row]), \
                mock.patch.object(auto, "records", side_effect=lambda db=None: {**real(db), 60: receipt}):
            built = self.build()
        self.assertIn("listed-60", built, self.reasons())
        self.assertIn("Packs in this bundle", self.page(60))
        box = re.search(r'<section id="related">.*?</section>', self.page(60)).group(0)
        self.assertEqual(set(re.findall(r"/listed-(\d+)/", box)), {"51", "53"})
        self.assertRegex(self.page(51), r'/listed-60/">In a bundle: ')
        self.assertNotIn("In a bundle: ", self.page(52))


if __name__ == "__main__":
    unittest.main()
