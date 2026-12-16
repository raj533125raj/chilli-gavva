"""B12-B: every outbound product link carries the one utm.py source tag (site, pins, channel, video, community)."""
import sys
import types
import unittest
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import utm  # noqa: E402

LINK = "https://example.gumroad.com/l/calm"


def tags(url):
    query = parse_qs(urlsplit(url).query)
    return {k: v[0] for k, v in query.items()}


class UtmLinks(unittest.TestCase):
    def test_tag_only_touches_gumroad_product_links(self):
        self.assertEqual(tags(utm.tag(LINK, "pinterest"))["utm_source"], "pins")
        self.assertEqual(utm.tag(utm.tag(LINK, "site"), "site"), utm.tag(LINK, "site"))   # never duplicated
        self.assertEqual(utm.tag("https://example.github.io/shop/listed-3/", "site"), "https://example.github.io/shop/listed-3/")
        self.assertEqual(utm.tag("https://example.gumroad.com/", "site"), "https://example.gumroad.com/")

    def test_site_channel_video_community_names(self):
        import selltest_site
        for old, new in (("site", "site"), ("pinterest", "pins"), ("telegram", "channel"), ("youtube", "video"),
                         ("community", "community")):
            found = tags(selltest_site.tracked_link(LINK, old))
            self.assertEqual(found["utm_source"], new)
            self.assertIn("utm_medium", found)
            self.assertEqual(found["utm_campaign"], "selltest")
        self.assertEqual(tags(selltest_site.tracked_link(LINK, "email"))["utm_source"], "email")   # email stays

    def test_public_channel_post_is_tagged(self):
        import public_channel
        pack = types.SimpleNamespace(name="Calm Planner", sample_parent=False, summary="Plan your week.")
        last = public_channel.caption(pack, LINK).splitlines()[-1]
        self.assertEqual(tags(last)["utm_source"], "channel")

    def test_robot_pin_link_is_tagged_once(self):
        import pinterest_api
        source = Path(pinterest_api.__file__).read_text()
        self.assertIn("utm.tag(clean,'pins','selltest')", source)
        self.assertNotIn("utm_source=pinterest", source)

    def test_analytics_reads_the_new_names(self):
        from marketing import analytics
        self.assertEqual(analytics.channel_of(utm.tag(LINK, "pins")), "pinterest")
        self.assertEqual(analytics.channel_of(utm.tag(LINK, "channel")), "telegram")
        self.assertEqual(analytics.channel_of(utm.tag(LINK, "video")), "youtube")
        import sale_sources
        self.assertEqual(sale_sources.source_of({"referrer": utm.tag(LINK, "pins")}), "pins")


if __name__ == "__main__":
    unittest.main()
