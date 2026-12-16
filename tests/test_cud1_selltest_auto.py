"""CUD-1: day-7 / day-14 sell-test decisions act by themselves (fake Gumroad client, no network)."""
from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import gumroad_autolist as auto
import guardrails
import selltest_auto
import tg_listed

LISTED = dt.datetime(2026, 12, 1, 6, 0, tzinfo=dt.timezone.utc)        # day 1 = 1 Dec (IST)
DAY7 = dt.datetime(2026, 12, 7, 12, 0, tzinfo=dt.timezone.utc)
DAY14 = dt.datetime(2026, 12, 14, 12, 0, tzinfo=dt.timezone.utc)


class FakeClient:
    def __init__(self):
        self.products = {}
        self.calls = []

    def add(self, pid, name):
        self.products[pid] = {"id": pid, "name": name, "description": "<p>x</p>", "published": True,
                              "short_url": f"https://example.gumroad.com/l/{pid}", "covers": []}

    def list_products(self):
        return [dict(p) for p in self.products.values()]

    def get_product(self, pid):
        return dict(self.products[pid])

    def update_product(self, pid, *, name, description):
        self.calls.append(("update", pid, name))
        self.products[pid].update(name=name, description=description)

    def upload_image(self, pid, path, thumbnail=False):
        self.calls.append(("image", pid, Path(path).name))
        self.products[pid]["covers"] = self.products[pid]["covers"] + [
            {"type": "image", "url": f"https://public-files.example.com/{pid}/{len(self.products[pid]['covers'])}.png"}]

    def disable(self, pid):
        self.calls.append(("disable", pid))
        self.products[pid]["published"] = False
        return {"success": True}

    def delete(self, pid):                     # must never be called
        raise AssertionError("delete called")


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="cud1_"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.db = str(self.tmp / "robot.db")
        self.products = self.tmp / "products"
        (self.products / "upload").mkdir(parents=True)
        auto.put("enabled", True, self.db)
        auto.put("probe", {"ok": True}, self.db)
        self.client = FakeClient()
        env = mock.patch.dict(os.environ, {"GUMROAD_ACCESS_TOKEN": "", "CHILLI_PRODUCTS_DIR": str(self.products)})
        env.start()
        self.addCleanup(env.stop)

    def listed(self, aid, views=None, sales=0, day="2026-12-06"):
        with guardrails.connect(self.db) as conn:
            conn.execute("INSERT INTO approvals (id, kind, title, payload, status, ts) VALUES "
                         "(?, 'public_draft', ?, '{}', 'approved', '2026-11-30T00:00:00Z')", (aid, f"Pack {aid}"))
        self.assertTrue(tg_listed.set_listed(aid, f"https://example.gumroad.com/l/p{aid}", self.db, now=LISTED)["ok"])
        pid = f"p{aid}"
        self.client.add(pid, f"Old Title {aid} Planner")
        with auto.connect(self.db) as conn:
            conn.execute("INSERT INTO gumroad_attempts (aid,tries,day,state,product_id,url,kind,title) VALUES "
                         "(?,1,'2026-12-01','listed',?,?,'planner',?)", (aid, pid, f"https://example.gumroad.com/l/{pid}",
                                                                          f"Old Title {aid} Planner"))
            from marketing import pack_numbers
            pack_numbers.schema(conn)
            conn.execute("INSERT INTO pack_numbers VALUES(?,?,?,?)", (aid, day, views, sales))
        folder = self.products / "upload" / f"{aid}-planner"
        folder.mkdir()
        (folder / "listing.txt").write_text("Title: Planner", encoding="utf-8")
        return pid

    def fakes(self):
        """The heavy builders are replaced by small honest fakes: a real tournament result shape, real PNG covers."""
        def build(folder, db_path, products):
            return types.SimpleNamespace(pack=Path(folder), kind="planner", name="Planner",
                                         description="<p>Real planner pages.</p>")

        def tournament(pack, kind, aid, base, db_path, now=None, excluded_titles=()):
            return {"A": f"Weekly Focus Planner {aid}", "B": f"Daily Focus Planner Pages {aid}", "scores": []}

        def covers(pack_dir, marketing_base):
            out = Path(marketing_base) / Path(pack_dir).name / "covers"
            out.mkdir(parents=True)
            for name in ("cover_a.png", "cover_b.png", "cover_c.png"):
                (out / name).write_bytes(b"\x89PNG\r\n\x1a\n" + name.encode())
            return {"variants": 3}

        def queue(aid, product_id, url, folder, db_path=None, now=None):
            # B12-A: a Change asks the owner's /pics review; the real drawing is tested in test_b12_selltest_change
            import design_review
            with design_review.connect(db_path) as conn:
                conn.execute("INSERT OR IGNORE INTO design_reviews (aid, product_id, url, digest, folder, state, created) "
                             "VALUES (?,?,?,?,?,'pending','2026-12-07T12:00:00')", (aid, product_id, url, "d", str(folder)))
            return True

        return [mock.patch.object(auto.listing_builder, "build", side_effect=build),
                mock.patch("design_review.queue", side_effect=queue),
                mock.patch("title_truth.truth_reasons", return_value=[]),
                mock.patch("title_tournament.run", side_effect=tournament),
                mock.patch("cover_variants.make_pack_covers", side_effect=covers),
                mock.patch("price_advice.save", side_effect=lambda aid, db, prod=None, now=None:
                           self._advice(aid))]

    def _advice(self, aid):
        import price_advice
        with price_advice._connect(self.db) as conn:
            conn.execute("INSERT OR REPLACE INTO price_advice VALUES(?,?,?,?,?,?)", (aid, 4, 9, 6, "band", "now"))
        return {"approval_id": aid}

    def run_at(self, now):
        patches = self.fakes()
        for p in patches:
            p.start()
        try:
            return selltest_auto.run(self.db, str(self.products), now, client=self.client)
        finally:
            for p in patches:
                p.stop()


class DecideTests(unittest.TestCase):
    def test_rules(self):
        d = selltest_auto.decide
        self.assertEqual(d(7, None, 1)[0], "Keep")
        self.assertEqual(d(7, None, 0)[0], "Keep")            # unknown views never mean 0 at day 7
        self.assertEqual(d(14, None, 0)[0], "Change")         # ...nor at day 14 (no Drop on unknown)
        self.assertEqual(d(7, 10, 0)[0], "Keep")
        self.assertEqual(d(7, 40, 0)[0], "Change")
        self.assertEqual(d(14, 500, 0, changed_before=False)[0], "Change")
        self.assertEqual(d(14, 500, 0, changed_before=True)[0], "Drop")
        self.assertEqual(d(14, 500, 2, changed_before=True)[0], "Keep")


class RunTests(Base):
    def test_before_day7_nothing(self):
        self.listed(1, views=100)
        self.assertEqual(self.run_at(dt.datetime(2026, 12, 5, 12, 0, tzinfo=dt.timezone.utc)), [])
        self.assertEqual(self.client.calls, [])

    def test_day7_change_retitles_new_cover_and_price_advice(self):
        pid = self.listed(1, views=80)
        self.assertEqual(self.run_at(DAY7), [(1, 7, "Change")])
        self.assertEqual(self.client.products[pid]["name"], "Daily Focus Planner Pages 1")     # Title B
        self.assertEqual(self.client.products[pid]["short_url"], "https://example.gumroad.com/l/p1")  # same link
        self.assertNotIn("image", [c[0] for c in self.client.calls])        # B12-A: covers wait for /pics Approve
        import design_review
        self.assertEqual([p["aid"] for p in design_review.pending(self.db)], [1])
        import gumroad_retitle
        with gumroad_retitle.connect(self.db) as conn:
            self.assertEqual(conn.execute("SELECT state, new_title FROM listing_retitles").fetchall(),
                             [("done", "Daily Focus Planner Pages 1")])
        import price_advice
        self.assertEqual(price_advice.get(1, self.db)["suggested_usd"], 4)                    # band low end
        line = selltest_auto.evening_line(self.db, DAY7)
        self.assertEqual(line, "Sell test: #1 day 7 review — kotha title pettanu; cover /pics 1 lo; "
                               "price advice /price 1 lo")
        self.assertNotRegex(line, r"\$|\d+\s*(usd|dollars)")
        # decided once: the next run does nothing more
        self.assertEqual(self.run_at(DAY7 + dt.timedelta(hours=3)), [])

    def test_keep_with_sales_and_unknown_views(self):
        self.listed(1, views=None, sales=1)
        self.listed(2, views=None, sales=0)
        self.assertEqual(sorted(self.run_at(DAY7)), [(1, 7, "Keep"), (2, 7, "Keep")])
        self.assertEqual(self.client.calls, [])

    def test_day14_drop_after_day7_change_unlists_never_deletes(self):
        pid = self.listed(1, views=300)
        self.run_at(DAY7)
        self.assertEqual(self.run_at(DAY14), [(1, 14, "Drop")])
        self.assertIn(("disable", pid), self.client.calls)
        self.assertFalse(tg_listed.is_listed(1, self.db))
        self.assertIn("#1 day 14 result — Drop (/relist 1)", selltest_auto.evening_line(self.db, DAY14))

    def test_max_three_changes_a_day_rest_waits(self):
        for aid in range(1, 6):
            self.listed(aid, views=90)
        first = self.run_at(DAY7)
        self.assertEqual(len(first), 3)
        self.assertEqual(selltest_auto.changes_today(self.db, DAY7), 3)
        self.assertEqual(self.run_at(DAY7 + dt.timedelta(hours=2)), [])
        nxt = self.run_at(DAY7 + dt.timedelta(days=1))
        self.assertEqual(sorted(a for a, _, _ in nxt), [4, 5])

    def test_switches_stop_it(self):
        self.listed(1, views=90)
        selltest_auto.set_on(False, self.db)
        self.assertEqual(self.run_at(DAY7), [])
        selltest_auto.set_on(True, self.db)
        auto.put("owner_off", True, self.db)                # /autolist off
        self.assertEqual(self.run_at(DAY7), [])
        auto.put("owner_off", False, self.db)
        with mock.patch.object(guardrails, "is_killed", return_value=True):
            self.assertEqual(self.run_at(DAY7), [])
        self.assertEqual(self.client.calls, [])

    def test_evening_card_shows_once_after_delivery(self):
        import message_diet
        self.listed(1, views=90)
        self.run_at(DAY7)
        evening = dt.datetime(2026, 12, 7, 14, 0, tzinfo=dt.timezone.utc)      # 19:30 IST
        sent = []
        with mock.patch("gumroad_sales.counts", return_value=[]):
            message_diet.scheduled(lambda text: sent.append(text) or True, self.db, evening)
            self.assertIn("Sell test: #1 day 7 review — kotha title pettanu", sent[-1])
            self.assertLessEqual(len(sent[-1].splitlines()), 5)
            self.assertEqual(selltest_auto.evening_line(self.db, evening), "")

    def test_selltest_auto_off_through_call_plugins(self):
        import telegram_inbox
        chat = int("1234" "5678")
        with mock.patch.dict(os.environ, {"TELEGRAM_CHAT_ID": str(chat)}), \
                mock.patch.object(telegram_inbox, "send_text", return_value=True):
            reply = telegram_inbox.call_plugins("/selltest auto off", "t", chat, db_path=self.db)[1]
        self.assertIn("Sell test auto: OFF", reply["text"])
        self.assertFalse(selltest_auto.is_on(self.db))


if __name__ == "__main__":
    unittest.main()
