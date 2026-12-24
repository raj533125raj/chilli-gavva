"""U1-I: six shop packs from the book ideas walk the normal path: rules draft -> pre-check -> council -> owner -> build -> truth -> kit."""
import datetime as dt
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import doc_depth
import draft_writer
import guardrails
import kdp_packs
import product_council
import product_pipeline
import sell_ready
import live_doc_packs

JOBS = dict(zip(kdp_packs.TOPICS, (s["job"] for s in kdp_packs.specs(draft_writer._planner))))
NOW = dt.datetime(2027, 1, 5, 9, 0, tzinfo=dt.timezone.utc)


class PackWalk(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db, self.out = os.path.join(temp.name, "robot.db"), os.path.join(temp.name, "products")
        os.makedirs(self.out)
        for patch in (mock.patch.dict(os.environ, {"DB_KEY": "fixture-key"}), mock.patch("guardrails.is_killed", return_value=False),
                      mock.patch("rest_window.in_rest_window", return_value=False), mock.patch("guardrails.can_call_llm", return_value=False)):
            patch.start()
            self.addCleanup(patch.stop)
        kdp_packs.uninstall(draft_writer)                         # the same start before and after the handoff patch
        self.assertEqual(kdp_packs.install(draft_writer), 6)
        self.assertEqual(kdp_packs.install(draft_writer), 0)
        self.addCleanup(kdp_packs.uninstall, draft_writer)

    def draft(self, key):
        agent, topic = kdp_packs.TOPICS[key]
        topic = f"[{agent}] {topic}"
        text, why = draft_writer.write_rules_draft(topic, self.db, self.out, NOW)
        self.assertTrue(text, why)
        self.assertIn(JOBS[key], why)
        self.assertEqual(product_council.precheck(text, topic, None, self.db), [])
        with mock.patch("guardrails.can_call_llm", return_value=True), mock.patch("product_council._budget_mode", return_value="normal"):
            council = product_council.run_council(None, text, topic, ctx={"llm": lambda *a, **k: None}, db_path=self.db)
        self.assertEqual(council["verdict"], "PASS", council)
        aid = guardrails.request_approval("public_draft", f"Draft: [{agent}] {key} (v1, rules)", council.get("draft_text") or text, db_path=self.db)
        self.assertEqual(guardrails.get_approval(aid, self.db)["status"], "pending")          # waits for the owner
        return aid

    def walk(self, key, pages):
        aid = self.draft(key)
        self.assertTrue(guardrails.decide(aid, True, self.db, reason="owner"))
        results = product_pipeline.run_pending(self.db, self.out, llm=lambda *a, **k: None, notify_fn=lambda _t: True, day="2027-01-05")
        self.assertEqual([r["status"] for r in results if r["id"] == aid], ["prepared"], results)
        pack = Path(next(path for pid, _t, path in sell_ready.find_all_ready_packs(self.out) if pid == aid))
        report = sell_ready.evaluate_pack(str(pack))
        self.assertEqual(report["status"], sell_ready.STATUS_SELLABLE, report["hard_fails"])
        self.assertEqual(report["checks"]["truth_check"]["verdict"], "ready")
        self.assertGreaterEqual(doc_depth.measure(pack / "product.zip")["different_pages"], pages)
        listing = (pack / "listing.txt").read_text(encoding="utf-8")
        live = {live_doc_packs.spec(n)["listing"]["title"] for n in live_doc_packs.NUMBERS}
        self.assertFalse(any(title in listing for title in live))


class PacksA(PackWalk):
    def test_market_days(self):
        self.walk("market_days", 24)

    def test_order_book(self):
        self.walk("order_book", 24)


class PacksB(PackWalk):
    def test_home_care(self):
        self.walk("home_care", 24)

    def test_car_log(self):
        self.walk("car_log", 24)


class PacksC(PackWalk):
    def test_garden_log(self):
        self.walk("garden_log", 24)

    def test_kids_reading(self):
        self.walk("kids_reading", 24)


class OtherPages(PackWalk):
    def test_texts_differ_and_pages_are_not_the_books_pages(self):
        ids = [self.draft(key) for key in kdp_packs.TOPICS]
        self.assertEqual(len({guardrails.get_approval(aid, self.db)["payload"].splitlines()[0] for aid in ids}), 6)
        import kdp_books
        for make, spec in zip(kdp_packs.TOPICS, kdp_packs.specs(draft_writer._planner)):
            book = next(b for b in kdp_books.SHELF if b["make"] == make)
            printed = {p["title"].lower() for p in kdp_books.pages_of(book)}
            shop = {line.split(" ", 2)[2].split(" (")[0].lower() for line in spec["inside"]}
            self.assertEqual(len(shop), 5)
            self.assertFalse(shop & printed, make)


if __name__ == "__main__":
    unittest.main()
