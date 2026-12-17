"""Q2-F-1: /todo over 7 faked days of real-like events (17 Dec store: 16 products off the store page, 3 of them
unpublished, store-health problems, Gumroad page parts the API cannot set, new Drafts, a free-sample follower
draft). The owner taps the buttons through call_plugins. Every day: /todo shows at most 5 rows (and 5 button
pairs), no row twice, no product twice, and a row marked done never comes back; /todo all has no duplicates."""
import datetime as dt
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import gumroad_autolist as auto
import gumroad_samples
import guardrails
import listing_repairs
import owner_todo
import public_store
import store_health
import telegram_inbox
import tg_todo

NOW = dt.datetime(2026, 12, 17, 9, 0, tzinfo=dt.timezone.utc)
CHAT = int("1234" "5678")
UNPUB = "unpublished (API lo published kaadu)"
LAYOUT = "profile section lo ledu (section hidden / not added)"
HIDDEN_17_DEC = [12, 13, 15, 16, 17, 22, 30, 32, 56, 57, 58, 89]
LISTED = HIDDEN_17_DEC + [31, 35, 36, 37, 39, 90, 110, 165, 167]


class SevenDays(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = str(Path(tmp.name) / "robot.db")
        guardrails.connect(self.db).close()
        patch = mock.patch("tg_listed.listed_ids", return_value=list(LISTED))
        patch.start()
        self.addCleanup(patch.stop)
        self.done = set()
        self.done_parts = set()

    def day(self, n):
        return NOW + dt.timedelta(days=n, hours=n % 3)

    # ---- real-like events -------------------------------------------------------------------------------
    def public_check(self, n, unpublished=(57, 89, 30)):
        hidden = [{"id": f"p{a}", "aid": a, "name": f"Pack {a} name", "reason": UNPUB if a in unpublished else LAYOUT}
                  for a in HIDDEN_17_DEC]
        auto.put(public_store.STATE_KEY, {"api": 21, "public": 9, "day": auto.local_day(self.day(n)),
                                          "hidden": hidden}, self.db)

    def health(self, n, cover=(32, 35, 57, 89, 90, 165, 167), title=(16, 17, 30, 56, 58, 57, 89, 90)):
        products = {}
        for aid in set(cover) | set(title):
            products[aid] = {"id": f"p{aid}", "aid": aid, "name": f"Pack {aid}",
                             "problems": [c for c, s in (("cover", cover), ("title", title)) if aid in s]}
        auto.put(store_health.STATE_KEY, {"day": auto.local_day(self.day(n)), "listed": 21, "checked": 21,
                                          "visible": 9, "products": list(products.values())}, self.db)

    def store_item(self, n, aid, what):
        listing_repairs.owner_store_item({"id": f"p{aid}", "name": f"Pack {aid}"}, f"{aid}-pack", what,
                                         f"Gumroad → Products → Pack {aid} → Edit → {what} → Save", self.db, self.day(n))

    def draft(self, n, title):
        return guardrails.request_approval("public_draft", f"Draft: {title} (v1, rules)", "PRODUCT: x\n",
                                           db_path=self.db)

    def tap(self, text, n):
        handled, reply = telegram_inbox.call_plugins(text, "t", CHAT, db_path=self.db, now=self.day(n), plugins=[tg_todo])
        self.assertTrue(handled, text)
        return reply

    def mark(self, kind_word, key, n, done_key=None):
        if kind_word == "store":   # the parts shown now are what the owner did
            self.done_parts |= {(i["aid"], i["what"]) for i in auto.get(listing_repairs.STORE_TODO_KEY, [], self.db)
                                if i["aid"] == int(key) and not i.get("done")}
        self.tap(f"Todo done {kind_word} {key}".strip(), n)
        if kind_word != "store":
            self.done.add(done_key or (kind_word, str(key)))

    # ---- invariants ---------------------------------------------------------------------------------------
    def check_day(self, n):
        now = self.day(n)
        reply = owner_todo.reply(self.db, now)
        rows = [line for line in reply["text"].splitlines() if line[:2].rstrip(".").isdigit()]
        self.assertLessEqual(len(rows), owner_todo.MAX_SHOWN, (n, reply["text"]))
        self.assertLessEqual(len(reply.get("keyboard", [])), owner_todo.MAX_SHOWN)
        self.assertEqual(len(rows), len({r.split(". ", 1)[1] for r in rows}), n)            # no row twice
        items = owner_todo.items(self.db, now)
        keys = [(i["kind"], i["key"]) for i in items]
        self.assertEqual(len(keys), len(set(keys)), n)
        products = [owner_todo._product(i) for i in items if owner_todo._product(i) is not None]
        self.assertEqual(len(products), len(set(products)), (n, products))                  # one row per product
        come_back = {(k, key) for k, key in keys} & self.done
        self.assertEqual(come_back, set(), n)                                                # done never returns
        for item in items:
            if item["kind"] == "store":
                parts = {(int(item["key"]), w.strip()) for w in item["what"].split(":", 1)[1].replace(
                    "meeru pettali", "").split(" (+")[0].split(",")}
                self.assertFalse(parts & self.done_parts, (n, item["what"]))                 # done parts never return
        lines = owner_todo.reply_all(self.db, now)["text"].splitlines()
        body = [line.split(". ", 1)[1] for line in lines if line[:2].rstrip(".").isdigit()]
        self.assertEqual(len(body), len(set(body)), n)
        return items

    def test_seven_days(self):
        seen_rows = []
        # day 0: the 17 Dec store as found
        self.public_check(0)
        self.health(0)
        for aid in (36, 37, 39, 110, 165, 167):
            self.store_item(0, aid, "summary")
        self.store_item(0, 110, "title")
        drafts = [self.draft(0, f"Planner idea {i}") for i in range(4)]
        gumroad_samples.save_follower_draft(31, "Owners Expense Tracker Spreadsheet",
                                            "https://example.gumroad.com/l/pack-31-sample",
                                            "https://example.gumroad.com/l/pack-31", self.db, self.day(0))
        seen_rows.append(self.check_day(0))
        self.assertGreater(len(seen_rows[0]), owner_todo.MAX_SHOWN)        # more waits than /todo shows: cap matters
        # day 1: owner fixes covers + pack 36's summary; robot adds a category item for 36 (same pack, same key)
        self.mark("health", "cover", 1, ("health", store_health.current_key("cover", self.db)))
        self.mark("store", 36, 1)
        self.store_item(1, 36, "category")
        self.public_check(1)
        self.health(1)
        seen_rows.append(self.check_day(1))
        row36 = next(i for i in seen_rows[-1] if i["kind"] == "store" and i["key"] == "36")   # the NEW part shows
        self.assertIn("category", row36["what"])
        self.assertNotIn("summary", row36["what"])
        # day 2: owner approves 2 drafts, rejects 1; the same health set comes again from the daily check
        guardrails.decide(drafts[0], True, self.db, reason="owner")
        guardrails.decide(drafts[1], True, self.db, reason="owner")
        guardrails.decide(drafts[2], False, self.db, reason="owner")
        drafts.append(self.draft(2, "Budget idea"))
        self.public_check(2)
        self.health(2)
        self.mark("follower", 31, 2)
        seen_rows.append(self.check_day(2))
        # day 3: profile sections done; pack 57 got published (no longer unpublished); duplicate store item ignored
        self.mark("profile sections", "", 3, ("profile", "sections"))
        self.public_check(3, unpublished=(89, 30))
        self.health(3)
        self.store_item(3, 37, "summary")                                                    # same (pack, part)
        seen_rows.append(self.check_day(3))
        # day 4: a NEW product loses its cover -> a NEW cover row (new set), the old done row stays done
        self.public_check(4, unpublished=(89, 30))
        self.health(4, cover=(32, 35, 57, 89, 90, 165, 167, 31))
        for aid in (37, 39, 110):
            self.mark("store", aid, 4)
        seen_rows.append(self.check_day(4))
        self.assertIn("cover", {i["key"].split(":")[0] for i in seen_rows[-1] if i["kind"] == "health"})
        # day 5: title problems fixed by the robot (health no longer lists them); new drafts arrive
        self.public_check(5, unpublished=(89, 30))
        self.health(5, cover=(32, 35, 57, 89, 90, 165, 167, 31), title=())
        for i in range(3):
            drafts.append(self.draft(5, f"Tracker idea {i}"))
        seen_rows.append(self.check_day(5))
        self.assertNotIn("title", {i["key"].split(":")[0] for i in seen_rows[-1] if i["kind"] == "health"})
        # day 6: owner marks everything visible done; the next check repeats the same problems
        for item in owner_todo.items(self.db, self.day(6)):
            if item["kind"] == "health":
                self.mark("health", item["key"].split(":")[0], 6, ("health", item["key"]))
            elif item["kind"] == "store":
                self.mark("store", item["key"], 6)
        self.public_check(6, unpublished=(89, 30))
        self.health(6, cover=(32, 35, 57, 89, 90, 165, 167, 31), title=())
        last = self.check_day(6)
        self.assertFalse([i for i in last if i["kind"] in ("health", "store")])
        self.assertEqual(listing_repairs.close_store_items(36, self.db, self.day(6)), 0)   # nothing open left
        self.assertEqual(len(seen_rows), 6)


if __name__ == "__main__":
    unittest.main()
