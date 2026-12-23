"""CNA-1: the factory never stalls (live 1-2 Dec: 29 approved Drafts, 0 built, #8 failed 7 times, AI down).

Causes found by tools/factory_rehearsal.py:
1. the approved-draft council needs an AI answer; with Groq + Gemini down every Draft became "waiting_ai"
   before a spec was even asked, so nothing was built (0/2 every day);
2. the spec step also only waited for the AI (the KMC fallback ran only after a bad JSON reply);
3. the fallback spec for resumes had the wrong shape (never parsed), Notion pages were too short for the
   truth check, sheets ignored the Draft's own tabs, and a text-only sheet got a "TOTAL" with no sum;
4. a failing Draft kept its place at the front of the queue.
"""
import os
import sqlite3
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import factory_rehearsal  # noqa: E402
import guardrails  # noqa: E402
import product_builder as pb  # noqa: E402
import product_council  # noqa: E402
import product_pipeline  # noqa: E402

os.environ.setdefault("CHILLI_TEST", "1")


def _draft(index):
    agent, name, buyer, kind, inside, tags = factory_rehearsal.NEW_DRAFTS[index]
    return f"Draft: [{agent}] {name}", factory_rehearsal._payload(name, buyer, kind, inside, tags)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = os.path.join(self.tmp.name, "agent_data.db")
        guardrails.connect(self.db).close()


class RulesCouncil(Base):
    def test_clean_approved_draft_passes_without_ai(self):
        title, payload = _draft(0)
        with mock.patch.object(product_council, "_ask_stage", side_effect=AssertionError("no AI")):
            result = product_council.rules_council(5, payload, title, db_path=self.db)
        self.assertEqual(result["verdict"], "PASS")
        self.assertTrue(result["rules_only"])
        self.assertEqual(product_council.get_council_summary(5, self.db)["verdict"], "PASS")

    def test_risky_or_thin_draft_does_not_pass(self):
        result = product_council.rules_council(8, factory_rehearsal.STUCK_DRAFT, "x", db_path=self.db)
        self.assertEqual(result["verdict"], "NEEDS YOU")
        self.assertNotEqual(product_council.get_council_summary(8, self.db)["verdict"], "PASS")


class FallbackSpecs(unittest.TestCase):
    def spec(self, index):
        title, payload = _draft(index)
        niche = pb.niche_for_draft(title, payload)
        spec, why = pb.fallback_spec(niche, payload)
        self.assertIsNone(why)
        return spec

    def test_sheets_use_the_drafts_own_tabs(self):
        spec = self.spec(0)
        self.assertEqual([s["name"] for s in spec["sheets"]], ["Monthly Budget", "Bills"])
        bills = spec["sheets"][1]
        self.assertEqual(bills["overdue"]["due"], "Due Date")     # real OVERDUE formula column
        budget = spec["sheets"][0]
        self.assertEqual({c["name"]: c["type"] for c in budget["columns"]}["Planned"], "money")

    def test_resume_fallback_parses(self):
        spec = self.spec(4)
        self.assertTrue(spec["resume"])            # normalized: the list of resume sections
        self.assertTrue(spec["cover_letter"])
        self.assertTrue(spec["_fallback"])

    def test_notion_pages_are_long_enough_and_honest(self):
        payload = factory_rehearsal.DRAFT.format(
            name="Client Workspace Template", buyer="freelancers", file_format="Markdown/CSV", count=4,
            units="pages", kind="template", inside="Start Here page, Clients database, Weekly Review page",
            tags="client tracker, workspace, freelancer, template, planner")
        spec, why = pb.fallback_spec("Notion Templates Agent", payload)
        self.assertIsNone(why)
        self.assertEqual([p["title"] for p in spec["pages"]], ["Start Here", "Weekly Review"])
        self.assertEqual(spec["databases"][0]["name"], "Clients")
        self.assertGreater(len(spec["databases"][0]["rows"]), 3)
        for page in spec["pages"]:
            self.assertGreaterEqual(len(page["markdown"]), 700)
            self.assertNotIn("uplicate", page["markdown"])

    def test_risky_ai_spec_is_not_replaced_by_the_fallback(self):
        import json
        title, payload = _draft(0)
        niche = pb.niche_for_draft(title, payload)
        risky = {"name": "X", "short_name": "x", "sheets": [{"name": "A", "columns": [{"name": "B", "type": "text"}],
                                                              "rows": [["c"]]}],
                 "listing": {"title": "Get rich budget", "description": "Guaranteed passive income for you.",
                             "tags": ["a", "b", "c"]}, "instructions": ["Open it."]}
        spec, why = pb.request_spec(lambda prompt: json.dumps(risky), niche, payload)
        self.assertIsNone(spec)
        self.assertIn("risky", why)

    def test_text_only_sheet_has_no_empty_total(self):
        spec = self.spec(1)     # Clients tab: Name, Email, Notes
        with tempfile.TemporaryDirectory() as out:
            pb.build_product(spec, 3, out_dir=out, folder_name="3-x")
            folder = os.path.join(out, "3-x")
            book = next(os.path.join(base, n) for base, _, names in os.walk(folder) for n in names
                        if n.endswith(".xlsx"))
            with zipfile.ZipFile(book) as z:
                texts = {n: z.read(n).decode("utf-8", "ignore") for n in z.namelist() if n.startswith("xl/worksheets/")}
        clients = [t for t in texts.values() if ">Email<" in t]
        self.assertTrue(clients)
        self.assertNotIn(">TOTAL<", clients[0])
        # T1-B: no TOTAL row in the way of new rows any more; the Dashboard adds the money table up.
        dashboard = [t for t in texts.values() if ">Dashboard<" in t and "SUMIFS(" in t]
        self.assertTrue(any("'Invoices'!" in t for t in dashboard), "money tables keep their real sums")


class StuckItemsMoveBack(Base):
    def add(self, title="Draft: [Budget Sheets Agent] X", payload="PRODUCT NAME: X"):
        with guardrails.connect(self.db) as conn:
            return conn.execute("INSERT INTO approvals (ts, kind, title, payload, review, status) VALUES "
                                "('2026-12-01T00:00:00','public_draft',?,?,'','approved')", (title, payload)).lastrowid

    def test_two_failures_move_a_draft_behind_the_others(self):
        first, second, third = self.add(), self.add(), self.add()
        self.assertEqual([i["id"] for i in product_pipeline.pending(self.db)][:1], [first])
        with mock.patch("doctor.collect_facts", return_value={}), mock.patch("doctor.record_case"):
            product_pipeline._stuck(first, "build", "Spec could not be read", self.db)
            self.assertEqual(product_pipeline.fail_count(first, self.db), 1)
            product_pipeline._stuck(first, "build", "Spec could not be read again", self.db)
        self.assertEqual(product_pipeline.fail_count(first, self.db), 2)
        self.assertEqual([i["id"] for i in product_pipeline.pending(self.db)][-1], first)

    def test_old_database_gets_the_fails_column(self):
        conn = sqlite3.connect(self.db)
        conn.execute("CREATE TABLE product_deliveries (approval_id INTEGER PRIMARY KEY, status TEXT, reason TEXT "
                     "DEFAULT '', folder TEXT DEFAULT '', files TEXT DEFAULT '[]', digest TEXT DEFAULT '', "
                     "notified INTEGER DEFAULT 0, lease_until REAL DEFAULT 0)")
        conn.execute("INSERT INTO product_deliveries (approval_id, status) VALUES (4, 'retry')")
        conn.commit()
        conn.close()
        self.assertEqual(product_pipeline.fail_count(4, self.db), 0)


class LiveShapedDay(Base):
    """29 approved, 20 packs, #8 failed 7 times, Groq + Gemini down: the real build step builds >= 4."""

    def test_ai_down_day_builds_at_least_four_and_stuck_item_goes_last(self):
        ids = factory_rehearsal.make_live_db(self.db)
        with guardrails.connect(self.db) as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM approvals WHERE status='approved'").fetchone()[0], 29)
        out = factory_rehearsal.run_build_step(self.db, os.path.join(self.tmp.name, "products"))
        order = [r["id"] for r in out["results"]]
        self.assertGreaterEqual(len(out["built"]), 4, out["results"])
        # CNA-2: #8 (approved 4 days ago, 7 failed builds) is parked: no daily retry, never blocks the queue.
        self.assertNotIn(ids["stuck"], order)
        self.assertEqual(product_pipeline.parked_ids(self.db), [ids["stuck"]])
        self.assertFalse(set(order) & set(ids["ready"]))         # READY packs are never rebuilt
        self.assertLessEqual(out["ai_calls"], 6)                 # dead AI is not asked again for every Draft
        with sqlite3.connect(self.db) as conn:
            prepared = conn.execute("SELECT COUNT(*) FROM product_deliveries WHERE status='prepared'").fetchone()[0]
            summaries = conn.execute("SELECT COUNT(*) FROM council_debates WHERE stage='council_summary' "
                                     "AND top_fix='rules_only' AND verdict='PASS'").fetchone()[0]
        self.assertEqual(prepared, len(out["built"]))
        self.assertGreaterEqual(summaries, len(out["built"]))

    def test_parked_item_gets_its_weekly_try_last_on_sunday(self):
        ids = factory_rehearsal.make_live_db(self.db)
        with mock.patch.object(product_council, "rules_council",
                               side_effect=lambda aid, *a, **k: {"verdict": "NEEDS YOU", "reasons": ["test"]}):
            out = factory_rehearsal.run_build_step(self.db, os.path.join(self.tmp.name, "products"),
                                                   day="2026-12-06")   # a Sunday
        order = [r["id"] for r in out["results"]]
        self.assertEqual(order[-1], ids["stuck"])
        self.assertGreater(product_pipeline.fail_count(ids["stuck"], self.db), 7)

    def test_ai_up_path_still_uses_the_ai_council(self):
        title, payload = _draft(0)
        with guardrails.connect(self.db) as conn:
            aid = conn.execute("INSERT INTO approvals (ts, kind, title, payload, review, status) VALUES "
                               "('2026-12-01T00:00:00','public_draft',?,?,?,'approved')",
                               (title, payload, "Checker: 84/100 | CHECKER: PASS")).lastrowid
        called = []
        with mock.patch.object(product_pipeline, "_allowed", return_value=True), \
                mock.patch.object(product_council, "review_approved",
                                  side_effect=lambda *a, **k: called.append(1) or {"verdict": "NEEDS YOU", "status": "rejected",
                                                                                   "reason": "Quality still low"}), \
                mock.patch.object(product_council, "rules_council", side_effect=AssertionError("AI is up")), \
                mock.patch("notify.send", return_value=True):
            res = product_pipeline.run_pending(db_path=self.db, out_dir=os.path.join(self.tmp.name, "p"),
                                               llm=lambda *a, **k: "", day="2026-12-02", notify_fn=lambda t: None)
        self.assertEqual(called, [1])
        self.assertEqual(res[0]["id"], aid)
        self.assertEqual(res[0]["status"], "council_rejected")


if __name__ == "__main__":
    unittest.main()
