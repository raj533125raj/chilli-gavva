"""V1-N-5: /free-planners/ on the public site: January 2027 of every year planner as a real file, own words, nothing promised that is not inside."""
import re
from unittest import mock

import planner_2027_shop as shop
import planner_free
import site_extras
import site_seo
import truth_check
from tests import test_t4_a_extras as harness

BASE = harness.BASE


class FreePlanners(harness.Site):
    def ctx(self, models=()):
        return dict(base=BASE, models=list(models), items=[], site=self.site, db=self.db, products=self.products, skip=set())

    def test_every_planner_has_its_page_and_two_real_files(self):
        self.assertEqual(set(planner_free.PAGES), set(shop.ORDER))
        parts = tuple(p for p in site_extras.PARTS if p[0] != "planner_free") + (("planner_free", planner_free.FOLDER),)
        with mock.patch.object(site_extras, "PARTS", parts):
            urls = self.build()
        hub, seen = (self.site / planner_free.FOLDER / "index.html").read_text(), set()
        for edition, (slug, name, _topic, words, own) in planner_free.PAGES.items():
            folder, url = self.site / planner_free.FOLDER / slug, f"{BASE}/{planner_free.FOLDER}/{slug}/"
            text = (folder / "index.html").read_text()
            with self.subTest(edition):
                self.assertIn(url, urls)
                self.assertIn(url, hub)
                self.assertIn(url, site_seo.sitemap_urls(self.site))
                files = sorted(folder.glob("*.pdf"))
                self.assertEqual(len(files), 2)
                for file in files:
                    self.assertIn(url + file.name, text)
                    self.assertLess(file.stat().st_size, 260_000)                      # a phone opens it at once
                pages = truth_check._pdf_pages(str(files[0]))
                printed = {item[4] for page in pages for item in page["items"]}
                self.assertIn(len(pages), (14, 15))
                for title in planner_free.free_pages(edition) + ["January 2027", "My day"]:
                    self.assertIn(title, printed)
                self.assertTrue(all(title.replace("'", "&#x27;") in text for title in planner_free.free_pages(edition)))
                sentences = {s for p in (*words, own[1]) for s in re.split(r"(?<=[.?!]) ", p) if len(s.split()) > 3}
                self.assertFalse(sentences & seen)                                     # no sentence is used twice
                seen |= sentences
                self.assertGreaterEqual(sum(len(p.split()) for p in words), 75)
                self.assertNotIn("full planner", text)
                self.assertNotIn("The whole year</h2>", text)                          # nothing for sale yet
        self.assertEqual([p for p in site_seo.check_site(self.site, BASE) if planner_free.FOLDER in p], [])

    def test_the_shop_button_leads_to_the_right_planner(self):
        model = harness.model(9, shop.title("teacher"), "dated_planner")
        with mock.patch.object(shop, "ORDER", ["teacher", "music"]):
            planner_free.build_pages(self.ctx([model]))
        teacher, music = ((self.site / planner_free.FOLDER / slug / "index.html").read_text() for slug in ("teacher", "music-practice"))
        self.assertRegex(teacher, r"gumroad\.com/l/p9\?")
        self.assertNotIn("/l/p9", music)

    def test_a_missing_picture_leaves_only_this_page_out(self):
        real = site_extras.copy_asset
        with mock.patch.object(shop, "ORDER", ["teacher", "music"]), \
                mock.patch.object(site_extras, "copy_asset", side_effect=lambda ctx, name, target: "" if "music" in name else real(ctx, name, target)):
            with self.assertRaises(site_extras.PageProblem) as problem:
                planner_free.build_pages(self.ctx())
            self.assertEqual(problem.exception.slug, "free-planners/music-practice")
            self.assertEqual(len(planner_free.build_pages(dict(self.ctx(), skip={problem.exception.slug}))), 2)


if __name__ == "__main__":
    import unittest
    unittest.main()
