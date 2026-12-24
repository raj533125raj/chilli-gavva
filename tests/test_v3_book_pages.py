"""V3-E: /books/ - one page for each book with a whole free chapter; nothing is said to be for sale before it is."""
import re
import sys
from unittest.mock import patch

import book_pages
import ebook_kit
import ebook_words
from test_t4_a_extras import BASE, MODELS, Site as _Site, model


class Pages(_Site):
    def text(self, slug):
        return (self.site / "books" / slug / "index.html").read_text(encoding="utf-8")

    def test_all_pages_with_a_whole_chapter(self):
        with patch.dict(sys.modules, {"PIL": None, "PIL.Image": None}):          # publish.yml has no Pillow
            urls = self.build()
        self.assertIn(f"{BASE}/books/", urls)
        hub = (self.site / "books" / "index.html").read_text(encoding="utf-8")
        sitemap = (self.site / "sitemap.xml").read_text(encoding="utf-8")
        for key, data in ebook_words.BOOKS.items():
            with self.subTest(key):
                self.assertIn(f"{BASE}/books/{key}/", urls)
                self.assertIn(f"{BASE}/books/{key}/", hub)
                self.assertIn(f"{BASE}/books/{key}/", sitemap)
                page = self.text(key)
                chapter = ebook_kit.load(key)["chapters"][data["sample"] - 1]
                for kind, words in ebook_kit.strings(chapter):
                    if kind != "pic":
                        self.assertIn(book_pages.words(words), page)
                self.assertIn("not for sale yet", page)
                self.assertIn("AI tool", page)
                self.assertEqual(page.count("<h1"), 1)
                self.assertGreaterEqual(page.count('class="cards tiles"'), 1)
                for picture in re.findall(re.escape(BASE) + r'/(books/[^"]+\.jpg)', page):
                    self.assertTrue((self.site / picture).is_file(), picture)

    def test_a_shop_is_named_only_when_the_book_is_there(self):
        with patch("book_pages.shop_links", lambda ctx, key: {"Amazon Kindle": "https://www.amazon.com/dp/B0TEST"} if key == "study-plans" else {}):
            self.build()
        self.assertIn("See it at Amazon Kindle", self.text("study-plans"))
        self.assertNotIn("not for sale yet", self.text("study-plans"))
        self.assertIn("not for sale yet", self.text("small-budgets"))

    def test_our_own_listing_is_used(self):
        import site_extras
        mine = model(9, "A Calm Job Search: eBook")
        urls = site_extras.build(self.site, MODELS + [mine], BASE, self.db, self.products)
        self.assertIn(f"{BASE}/books/calm-job-search/", urls)
        self.assertIn("See it at our shop", self.text("calm-job-search"))


del _Site
