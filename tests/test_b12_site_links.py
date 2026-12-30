"""B12-C: after a publish the robot reads every page of its own site and every product link (fixture site, no network)."""
import datetime as dt
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
os.environ.setdefault("CHILLI_TEST", "1")

import gumroad_autolist as auto  # noqa: E402
import site_health  # noqa: E402
import site_seo  # noqa: E402

BASE = "https://example.github.io/shop"
NOW = dt.datetime(2026, 12, 16, 14, 0, tzinfo=dt.timezone.utc)
GOOD = "https://example.gumroad.com/l/calm"
GONE = "https://example.gumroad.com/l/gone"


def site(pages):
    calls = []

    def fetch(url):
        calls.append(url)
        if url in pages:
            return 200, pages[url]
        if url.startswith("https://example.gumroad.com/l/"):
            return (200, "<h1>Calm</h1>") if url.startswith(GOOD) else (404, "Page not found")
        return 404, "Site not found"
    return fetch, calls


HOME = (f'<a href="listed-1/">Calm</a><a href="{BASE}/listed-2/">Two</a><a href="style.css">c</a>'
        f'<a href="https://t.me/example">channel</a>')
PAGES = {BASE + "/": HOME,
         BASE + "/listed-1/": f'<a href="{GOOD}?utm_source=site&amp;utm_medium=website">Buy</a><a href="../">Home</a>',
         BASE + "/listed-2/": f'<a href="{GONE}?utm_source=site">Buy</a><a href="/shop/missing/">x</a>'}


class LinkCheck(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = str(Path(tmp.name) / "robot.db")
        base = mock.patch("selltest_site.base_url", return_value=BASE)
        base.start()
        self.addCleanup(base.stop)

    def publish(self, ts="2026-12-16T13:00:00Z"):
        auto.put(site_seo.RESULT_KEY, {"state": "success", "ts": ts}, self.db)

    def test_every_page_and_product_link_once_bounded(self):
        fetch, calls = site(PAGES)
        pages, broken = site_health.link_check(BASE, fetch)
        self.assertEqual(sorted(pages), [BASE + "/", BASE + "/listed-1/", BASE + "/listed-2/"])
        self.assertEqual(sorted(broken), [BASE + "/missing/", GONE])
        self.assertEqual(len(calls), len(set(calls)))                   # one GET per url
        self.assertFalse(any("t.me" in c or c.endswith(".css") for c in calls))
        many = {BASE + "/": "".join(f'<a href="p{n}/">p</a>' for n in range(500))}
        fetch, calls = site(dict(many, **{f"{BASE}/p{n}/": "ok" for n in range(500)}))
        site_health.link_check(BASE, fetch)
        self.assertLessEqual(len(calls), site_health.MAX_PAGES)

    def test_clean_site_evening_line(self):
        self.publish()
        ok = dict(PAGES)
        ok[BASE + "/listed-2/"] = f'<a href="{GOOD}">Buy</a>'
        fetch, _ = site(ok)
        row = site_health.run(self.db, NOW, fetch=fetch)
        self.assertEqual((row["pages"], row["broken"]), (3, 0))
        self.assertEqual(site_health.evening_line(self.db, NOW), f"Website live ✅ {BASE} — 3 pages, 0 broken")
        self.assertIn("Links check", "\n".join(site_health.status_lines(self.db)))

    def test_broken_product_link_is_left_out_of_the_next_build(self):
        self.publish()
        fetch, _ = site(PAGES)
        site_health.run(self.db, NOW, fetch=fetch)
        self.assertIn("2 broken links — next build lo teesestanu", site_health.evening_line(self.db, NOW))
        self.assertEqual(site_health.broken_links(self.db), {GONE})     # only product links are removed by the build

    def test_timeout_on_a_product_link_is_unknown_not_broken(self):
        def fetch(url):
            if "gumroad" in url:
                raise OSError("timeout")
            return 200, PAGES[BASE + "/listed-1/"] if url.endswith("listed-1/") else '<a href="listed-1/">x</a>'
        pages, broken = site_health.link_check(BASE, fetch)
        self.assertEqual(broken, [])



try:
    from tests.test_cxcd_listing import ReadyPacksFixture
except Exception:  # pragma: no cover - the fixture needs the product builder
    ReadyPacksFixture = None


@unittest.skipUnless(ReadyPacksFixture is not None, "ready-pack fixture not importable")
class BrokenLinkRemoved(ReadyPacksFixture if ReadyPacksFixture else unittest.TestCase):
    PACKS = ((51, 'sheets'),)

    def test_next_build_leaves_out_the_page_with_a_broken_buy_link(self):
        import listed_site
        import tg_listed
        tg_listed.set_listed(51, 'https://gumroad.com/l/paid', self.db, self.ctx['now'])
        site_dir = self.products / 'public'
        listed_site.build(self.db, site_dir, self.products)
        self.assertTrue((site_dir / 'listed-51' / 'index.html').is_file())
        auto.put(site_health.BROKEN_KEY, ['https://gumroad.com/l/paid'], self.db)
        built = listed_site.build(self.db, site_dir, self.products)
        self.assertNotIn('listed-51', str(built))
        auto.put(site_health.BROKEN_KEY, [], self.db)          # link works again -> page comes back
        listed_site.build(self.db, site_dir, self.products)
        self.assertTrue((site_dir / 'listed-51' / 'index.html').is_file())
        # Y2: only the cover may be another picture (the premium one, after the owner's yes); the pages inside stay what they are.
        import shop_front
        pack = next((self.products / 'upload').glob('51-*'))
        other = pack / 'preview-1.png'
        with mock.patch.object(shop_front, 'cover_source', return_value=other) as ask:
            listed_site.build(self.db, site_dir, self.products)
        self.assertEqual({call.args[0] for call in ask.call_args_list}, {51})
        page = site_dir / 'listed-51'
        self.assertEqual((page / 'cover.png').read_bytes(), other.read_bytes())
        for picture in page.glob('preview*.png'):
            self.assertEqual(picture.read_bytes(), (pack / picture.name).read_bytes(), picture.name)


if __name__ == "__main__":
    unittest.main()
