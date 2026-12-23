"""B12-I: Gumroad page polish through the official API (guarded path, 3 a day); what the API cannot set or confirm
becomes ONE /todo item with the exact clicks, once. Fake Gumroad API (no network)."""
import datetime as dt
import os
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("CHILLI_TEST", "1")

import gumroad_api  # noqa: E402
import gumroad_autolist as auto  # noqa: E402
import listing_repairs as repairs  # noqa: E402
import owner_todo  # noqa: E402
import test_cte_live_repair as cte  # noqa: E402

NOW = cte.NOW


class Polish(unittest.TestCase):
    setUp = cte.LiveTruthRepair.setUp          # the same 12 live-like packs + fake API (their own tests stay there)
    run_day = cte.LiveTruthRepair.run_day

    def built(self, folder, db_path=None, products_dir=None):
        aid = int(Path(folder).name.split("-", 1)[0])
        self.built_from[aid] = Path(folder)
        return types.SimpleNamespace(aid=aid, pack=Path(folder), name=f"Pack {aid}", description="<p>Real files.</p>",
                                     tags=["tracker"], summary=f"A real tracker for pack {aid}.")

    def use_builder(self):
        self.built_from = {}
        patcher = mock.patch("listing_builder.build", side_effect=self.built)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_summary_through_the_api_three_a_day_and_read_back(self):
        self.use_builder()
        for p in self.remote.values():
            p["custom_summary"] = ""                      # the API shows the field: the robot can confirm it
        written = set()
        for day in range(6):
            before = {pid for pid, p in self.remote.items() if p["custom_summary"]}
            repairs.run(self.db, self.root, NOW + dt.timedelta(days=day), self.client)
            now_set = {pid for pid, p in self.remote.items() if p["custom_summary"]}
            self.assertLessEqual(len(now_set - before), 3)                  # shared 3 a day
            written |= now_set
        self.assertEqual(written, set(self.remote))
        # S1-D: the line comes from the pack's own files (never one shared sentence)
        for pid, p in self.remote.items():
            self.assertEqual(p["custom_summary"], repairs.true_summary(self.built_from[int(pid[1:])]))
        self.assertGreater(len({p["custom_summary"] for p in self.remote.values()}), 9)
        for call in self.client.update_listing.call_args_list:
            self.assertLessEqual(set(call.kwargs), {"name", "description", "tags", "custom_summary"})
        self.assertEqual(auto.get(repairs.STORE_TODO_KEY, [], self.db), [])     # nothing left for the owner
        self.client.delete.assert_not_called()

    def test_api_without_the_field_gives_one_todo_item_with_clicks_once(self):
        self.run_day(0)
        self.run_day(1)
        items = auto.get(repairs.STORE_TODO_KEY, [], self.db)
        self.assertEqual(len(items), len(self.remote))                    # one per product, never twice
        self.assertEqual(len({(i["aid"], i["what"]) for i in items}), len(items))
        with mock.patch("tg_listed.listed_ids", return_value=[i["aid"] for i in items]):
            rows = [r for r in owner_todo._all(self.db, NOW) if r["kind"] == "store"]
            self.assertTrue(rows and all(r["bucket"] == "owner" for r in rows))
            self.assertIn("Gumroad → Products →", rows[0]["why"])
            text = owner_todo.reply_all(self.db, NOW)["text"]
            self.assertIn("Gumroad page: summary meeru pettali", text)
            aid = rows[0]["key"]
            import tg_todo
            tg_todo.handle(f"Todo done store {aid}", {"db_path": self.db, "now": NOW, "chat_id": None})
            self.assertNotIn(aid, [r["key"] for r in owner_todo._all(self.db, NOW)
                                   if r["kind"] == "store" and r["bucket"] == "owner"])

    def test_api_allows_summary_update_only_as_a_known_field(self):
        client = gumroad_api.Client.__new__(gumroad_api.Client)
        with mock.patch.object(gumroad_api.Client, "_request", return_value={"product": {"id": "p1"}}) as request:
            client.update_listing("p1", custom_summary="One line.")
        self.assertEqual(request.call_args.args[2], {"custom_summary": "One line."})
        with self.assertRaises(gumroad_api.APIError):
            client.update_listing("p1", price=1)


if __name__ == "__main__":
    unittest.main()
