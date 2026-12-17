"""P2-C-1: 25 live products, the store page shows 9 (16 Dec). Every live product is either visible on the
public page or inside ONE /todo row with the exact Gumroad clicks; nothing is lost between the two."""
import datetime as dt
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "tests"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))
os.environ.setdefault("CHILLI_TEST", "1")

import guardrails  # noqa: E402
import gumroad_autolist as auto  # noqa: E402
import owner_todo  # noqa: E402
import p2_live25  # noqa: E402
import public_store  # noqa: E402

NOW = dt.datetime(2026, 12, 16, 9, 0, tzinfo=dt.timezone.utc)
SHOWN = [167, 165, 110, 36, 39, 37, 31, 90, 35]   # the 9 cards of 16 Dec, in page order


def page(rows, shown, pagination=True):
    cards = "".join(f'<article><a href="https://example.gumroad.com/l/pack-{a}?layout=profile">x</a></article>'
                    for a in shown)
    data = ",".join(f'{{"permalink":"{r["custom_permalink"]}"}}' for r in rows)
    flag = '"pagination":"button",' if pagination else ""
    return (f"<html><body><section data-section='products'>{cards}</section>"
            f'<script type="application/json">{{{flag}"products":[{data}]}}</script></body></html>')


class StorePage25(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = str(Path(tmp.name) / "robot.db")
        guardrails.connect(self.db).close()
        self.rows = p2_live25.live_products()

    def check(self, html, details=None):
        result = dict(public_store.compare(self.rows, html, details), day=auto.local_day(NOW))
        auto.put(public_store.STATE_KEY, result, self.db)
        return result

    def test_page_data_with_25_but_9_cards_counts_9(self):
        result = self.check(page(self.rows, SHOWN))
        self.assertEqual((result["public"], result["api"]), (9, 25))
        self.assertEqual({h["reason"] for h in result["hidden"]}, {public_store.LOAD_MORE})
        self.assertEqual(public_store.evening_line(self.db, NOW), "Public lo 9/25 kanipistunnayi — /hidden")

    def test_every_live_product_visible_or_in_one_todo_row_with_clicks(self):
        details = {"p57": dict(self.rows[0], id="p57", published=False)}   # one unpublished: its own API row
        result = self.check(page(self.rows, SHOWN), details)
        rows = [i for i in owner_todo._all(self.db, NOW) if i["kind"] in ("profile", "hidden")]
        kinds = sorted(i["kind"] for i in rows)
        self.assertEqual(kinds, ["hidden", "profile"])
        self.assertEqual(public_store.coverage(result, kinds), [])
        profile = next(i for i in rows if i["kind"] == "profile")
        # Q2-H-1 (old test changed): these 15 ARE in the products section, after 'Load more' -> say so, with the
        # clicks from Gumroad's help (section editor in profile settings), not 'add to Sections'
        self.assertIn("15 products 'Load more' button venaka", profile["what"])
        clicks = public_store.profile_clicks(result)
        self.assertIn("Settings → Profile → section editor → Products section", clicks)
        self.assertIn("paina pettandi", clicks)
        names = {h["name"][:40] for h in result["hidden"] if not h["reason"].startswith("unpublished")}
        for name in names:
            self.assertIn(name, profile["why"])   # every product name inside the ONE row
        self.assertEqual(public_store.coverage(result, ["profile"]), ["p57"])   # a missing row is detected

    def test_all_visible_no_row(self):
        result = self.check(page(self.rows, [int(r["id"][1:]) for r in self.rows]))
        self.assertEqual(result["hidden"], [])
        self.assertEqual(public_store.profile_clicks(result), "")
        self.assertEqual([i for i in owner_todo._all(self.db, NOW) if i["kind"] == "profile"], [])

    def test_no_pagination_keeps_old_reading(self):
        # without a 'load more' button the page data counts as visible (old CTG behaviour unchanged)
        result = self.check(page(self.rows, SHOWN, pagination=False))
        self.assertEqual(result["public"], 25)


if __name__ == "__main__":
    unittest.main()
