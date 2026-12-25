"""T2-J: four January packs walk the normal path: rules draft -> pre-check -> council -> owner -> build -> truth -> kit."""
import datetime as dt
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import doc_depth
import draft_writer
import guardrails
import product_council
import product_pipeline
import proven_specs_t2
import sell_ready
import live_doc_packs

NOW = dt.datetime(2027, 1, 5, 9, 0, tzinfo=dt.timezone.utc)


class January(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db, self.out = os.path.join(temp.name, "robot.db"), os.path.join(temp.name, "products")
        os.makedirs(self.out)
        for patch in (mock.patch.dict(os.environ, {"DB_KEY": "fixture-key"}), mock.patch("guardrails.is_killed", return_value=False),
                      mock.patch("rest_window.in_rest_window", return_value=False), mock.patch("guardrails.can_call_llm", return_value=False)):
            patch.start()
            self.addCleanup(patch.stop)
        # Since the merge draft_writer brings the four itself: the test starts without them and gives them back.
        before = list(draft_writer.PROVEN)
        self.addCleanup(lambda: draft_writer.PROVEN.__setitem__(slice(None), before))
        proven_specs_t2.uninstall(draft_writer)
        self.assertEqual(proven_specs_t2.install(draft_writer), 4)
        self.assertEqual(proven_specs_t2.install(draft_writer), 0)

    def draft(self, key):
        agent, topic = proven_specs_t2.TOPICS[key]
        topic = f"[{agent}] {topic}"
        text, why = draft_writer.write_rules_draft(topic, self.db, self.out, NOW)
        self.assertTrue(text, why)
        self.assertIn(next(s["job"] for s in proven_specs_t2.specs(draft_writer._planner) if {"goals_2027": "goals"}.get(key, key) in s["job"].lower()), why)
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

    def test_goals_2027(self):
        self.walk("goals_2027", 24)

    def test_semester(self):
        self.walk("semester", 24)

    def test_home(self):
        self.walk("home", 24)

    def test_meeting(self):
        self.walk("meeting", 24)

    def test_the_four_texts_differ_from_each_other(self):
        ids = [self.draft(key) for key in proven_specs_t2.TOPICS]
        texts = [guardrails.get_approval(aid, self.db)["payload"].splitlines()[0] for aid in ids]
        self.assertEqual(len(set(texts)), 4)


if __name__ == "__main__":
    unittest.main()
