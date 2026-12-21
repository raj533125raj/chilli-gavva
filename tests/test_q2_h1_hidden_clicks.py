"""Q2-H-1: products not on the store page's first view get the TRUE reason and help-backed clicks in ONE /todo row.
17 Dec page data: one products section, total 25, 9 on first load, pagination 'button' (Load more). The 16 are on
the store page after 'Load more' (not 'missing from Sections'); an unpublished product keeps its own API row; a
section that holds fewer products than are live still says 'add to the section'."""
import datetime as dt
import html
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import guardrails
import gumroad_autolist as auto
import owner_todo
import public_store
from tests import q2_store_17dec as live

NOW = dt.datetime(2026, 12, 17, 9, 0, tzinfo=dt.timezone.utc)


def profile_page(total, first, pagination="button"):
    """Gumroad's public profile page shape (Inertia data-page) with only the parts we read."""
    products = [{"permalink": f"x{aid}", "name": name, "url": live.url(aid)} for aid, name, *_ in first]
    data = {"component": "Profile/Show", "props": {"sections": [{
        "id": "default-products", "type": "SellerProfileProductsSection", "pagination": pagination,
        "default_product_sort": "page_layout", "search_results": {"total": total, "products": products}}]}}
    return f'<div id="app" data-page="{html.escape(json.dumps(data), quote=True)}"></div>'


class HiddenClicks(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = str(Path(tmp.name) / "robot.db")
        guardrails.connect(self.db).close()
        patch = mock.patch("tg_listed.listed_ids", return_value=[r[0] for r in live.ROWS])
        patch.start()
        self.addCleanup(patch.stop)
        self.rows = live.api_rows()
        self.first = [r for r in live.ROWS if r[2]]                           # the 9 on first load

    def save(self, result):
        auto.put(public_store.STATE_KEY, dict(result, day=auto.local_day(NOW)), self.db)

    def test_section_totals_read_from_page_data(self):
        totals = public_store.section_totals(profile_page(25, self.first))
        self.assertEqual(len(totals), 1)
        self.assertEqual((totals[0][0], totals[0][2]), (25, "button"))
        self.assertIn("pack-31", totals[0][1])
        self.assertEqual(public_store.section_totals("<html></html>"), [])

    def test_load_more_is_the_true_reason_and_one_row_with_help_clicks(self):
        result = public_store.compare(self.rows, profile_page(25, self.first))
        self.assertEqual((result["api"], result["public"]), (21, 9))
        self.assertTrue(all(h["reason"] == public_store.LOAD_MORE for h in result["hidden"]))
        self.save(result)
        rows = [i for i in owner_todo.items(self.db, NOW) if i["kind"] in ("profile", "hidden")]
        self.assertEqual([i["kind"] for i in rows], [])   # lead 21 Dec: X26-A-2 moved the ONE profile row to /setup (step "hidden")
        rows = [i for i in owner_todo._all(self.db, NOW) if i["kind"] == "profile"]   # the row text still exists for /setup
        self.assertIn("12 products 'Load more' button venaka (modata 9 matrame kanipistayi)", rows[0]["what"])
        self.assertIn("Settings → Profile → section editor → Products section", rows[0]["why"])
        for aid, name, shown, _c in live.ROWS:
            if not shown:
                self.assertIn(name[:40], public_store.profile_clicks(result))   # every product named
        self.assertEqual(public_store.coverage(result, ["profile"]), [])

    def test_unpublished_keeps_its_api_row_and_short_section_says_add(self):
        details = {"id57": {"id": "id57", "published": False}}
        result = public_store.compare(self.rows, profile_page(25, self.first), details)
        reasons = {h["id"]: h["reason"] for h in result["hidden"]}
        self.assertTrue(reasons["id57"].startswith("unpublished"))
        self.save(result)
        kinds = sorted(i["kind"] for i in owner_todo.items(self.db, NOW) if i["kind"] in ("profile", "hidden"))
        self.assertEqual(kinds, ["hidden"])   # lead 21 Dec: profile row now lives in /setup (X26-A-2)
        short = public_store.compare(self.rows, profile_page(15, self.first))  # the section holds only 15 of 21
        self.assertFalse(any(h["reason"] == public_store.LOAD_MORE for h in short["hidden"]))
        self.save(short)
        profile = next(i for i in owner_todo._all(self.db, NOW) if i["kind"] == "profile")   # lead 21 Dec: /setup owns it (X26-A-2)
        self.assertIn("Sections lo add", profile["what"])
        self.assertIn("ee products add cheyandi", public_store.profile_clicks(short))


if __name__ == "__main__":
    unittest.main()
