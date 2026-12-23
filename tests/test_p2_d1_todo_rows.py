"""P2-D-1: /todo has ONE row per product (reasons merged), same-name products stay apart by pack number,
an old public store check is dropped, and /todo shows at most 5."""
import datetime as dt
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "tests"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))
os.environ.setdefault("CHILLI_TEST", "1")

import guardrails  # noqa: E402
import gumroad_autolist as auto  # noqa: E402
import listing_repairs  # noqa: E402
import owner_todo  # noqa: E402
import public_store  # noqa: E402

NOW = dt.datetime(2026, 12, 16, 9, 0, tzinfo=dt.timezone.utc)
UNPUB = "unpublished (API lo published kaadu)"


class OneRowPerProduct(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = str(Path(tmp.name) / "robot.db")
        guardrails.connect(self.db).close()
        patch = mock.patch("tg_listed.listed_ids", return_value=[57, 89, 31, 12, 13, 16, 17])
        patch.start()
        self.addCleanup(patch.stop)

    def hidden(self, day="2026-12-16"):
        auto.put(public_store.STATE_KEY, {"api": 25, "public": 23, "day": day, "hidden": [
            {"id": "p57", "aid": 57, "name": "Applicants Resume Bundle Pack", "reason": UNPUB},
            {"id": "p89", "aid": 89, "name": "Applicants Resume Bundle Pack", "reason": UNPUB}]}, self.db)

    def store(self, aid, what):
        items = auto.get(listing_repairs.STORE_TODO_KEY, [], self.db) or []
        items.append({"aid": aid, "product_id": f"p{aid}", "what": what, "name": "x", "click": f"{what} click",
                      "day": "2026-12-15"})
        auto.put(listing_repairs.STORE_TODO_KEY, items, self.db)

    def test_live_duplicate_names_are_two_products_labelled(self):
        self.hidden()
        rows = owner_todo.items(self.db, NOW)
        whats = [r["what"] for r in rows]
        self.assertEqual(len(whats), len(set(whats)))   # no two identical lines
        self.assertTrue(any("(#57)" in w for w in whats) and any("(#89)" in w for w in whats))

    def test_one_row_per_pack_reasons_merged(self):
        self.hidden()
        self.store(57, "summary")
        self.store(57, "title")
        rows = [r for r in owner_todo.items(self.db, NOW) if "57" in r["what"]]
        self.assertEqual(len(rows), 1)
        self.assertIn("Store page lo kanipinchatledu", rows[0]["what"])          # most valuable reason first
        self.assertIn("summary, title meeru pettali", rows[0]["what"])          # the rest merged in
        all_text = owner_todo.reply_all(self.db, NOW)["text"]
        self.assertEqual(all_text.count("#57"), 1)

    def test_store_parts_of_one_pack_are_one_row(self):
        self.store(31, "summary")
        self.store(31, "title")
        self.store(31, "title")     # repeated item never doubles
        rows = owner_todo.items(self.db, NOW)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["what"], "Pack #31 Gumroad page: summary, title meeru pettali")

    def test_old_store_check_is_stale(self):
        self.hidden(day="2026-12-10")
        self.assertEqual([r for r in owner_todo.items(self.db, NOW) if r["kind"] == "hidden"], [])
        self.assertEqual(owner_todo.counts(self.db, NOW)["stale"]["hidden"], 2)

    def test_max_five_shown(self):
        for aid in (12, 13, 16, 17, 31, 57, 89):
            self.store(aid, "summary")
        self.hidden()
        shown, rest = owner_todo.shown_and_rest(self.db, NOW)
        self.assertLessEqual(len(shown), owner_todo.MAX_SHOWN)
        self.assertLessEqual(len(owner_todo.reply(self.db, NOW)["text"].splitlines()), owner_todo.MAX_SHOWN + 1)
        self.assertEqual(len(owner_todo.items(self.db, NOW)), 7)   # 7 packs -> 7 rows (57 and 89 merged with their store parts)
        self.assertEqual((len(shown), rest), (2, 0))               # S1-I-1: one line per kind, each with "+N inka"


if __name__ == "__main__":
    unittest.main()
