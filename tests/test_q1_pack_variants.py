"""Q1-D-1: one variant of each of the top 3 packs (real views first, else niche score) as a NEW Draft that waits
for the owner, then is built for real: India edition sheets (DD/MM/YYYY, no dollar sign), dark/light planners
(another theme). Faked clock; temporary folders; nothing is listed or posted."""
import test_cache  # a pack another test already built is only copied
import datetime as dt
import os
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

import draft_writer
import guardrails
import mockups
import pack_variants
import product_builder
import product_pipeline
import proven_specs_p1
import sell_ready

NOW = dt.datetime(2027, 1, 6, 9, 0, tzinfo=dt.timezone.utc)
PARENTS = (("Budget Sheets Agent", "Debt Payoff Tracker"), ("Budget Sheets Agent", "Wedding Budget Planner"),
           ("2027 Planners Agent", "2027 Self-Care Habit Tracker"))


def styles_of(pack):
    zpath = Path(pack) / "product.zip"
    with zipfile.ZipFile(zpath) as archive:
        xlsx = next(n for n in archive.namelist() if n.endswith(".xlsx"))
        import io
        with zipfile.ZipFile(io.BytesIO(archive.read(xlsx))) as book:
            return book.read("xl/styles.xml").decode()


class Units(unittest.TestCase):
    def test_edition_choice_and_text(self):
        sheet = "PRODUCT NAME: X Tracker\nLISTING TITLE: X Tracker - Spreadsheet\nLISTING DESCRIPTION: Hi.\nFORMAT: debt_payoff\n"
        self.assertEqual(pack_variants.edition_for(sheet), "india")
        self.assertEqual(pack_variants.edition_for("FORMAT: dated_planner\n"), "dark")
        self.assertEqual(pack_variants.edition_for("FORMAT: dated_planner\nDesign theme: Midnight Focus\n"), "light")
        self.assertIsNone(pack_variants.edition_for("FORMAT: notion\n"))
        text = pack_variants.variant_text(sheet, "india")
        self.assertIn("PRODUCT NAME: X Tracker - India Edition", text)
        self.assertIn("LISTING TITLE: X Tracker - Spreadsheet - India Edition", text)
        self.assertTrue(text.endswith("EDITION: india\n"))
        self.assertFalse(sell_ready.check_money_text(text))

    def test_builder_reads_edition(self):
        spec = {}
        self.assertEqual(product_builder.apply_edition(spec, "x\nEDITION: dark\n"), "dark")
        self.assertEqual(spec["theme"], "Midnight Focus")
        self.assertIsNone(product_builder.apply_edition({}, "no edition here"))

    def test_india_styles(self):
        xml = product_builder._xlsx_styles("in")
        self.assertIn("dd/mm/yyyy", xml)
        self.assertNotIn("$", xml)
        self.assertIn("$", product_builder._xlsx_styles())

    def test_card_text_short(self):
        rows = [{"approval_id": 9, "parent": 2, "edition": "india", "basis": "niche score"}]
        self.assertLessEqual(len(pack_variants.card_text(rows).splitlines()), 5)
        self.assertIn("Variants", pack_variants.card_text([]))


class Flow(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db = os.path.join(temp.name, "robot.db")
        self.out = os.path.join(temp.name, "products")
        os.makedirs(self.out)
        for patch in (mock.patch.dict(os.environ, {"DB_KEY": "fixture-key"}),
                      mock.patch("guardrails.is_killed", return_value=False),
                      mock.patch("rest_window.in_rest_window", return_value=False),
                      mock.patch("guardrails.can_call_llm", return_value=False)):
            patch.start()
            self.addCleanup(patch.stop)
        proven_specs_p1.install(draft_writer)
        self.addCleanup(proven_specs_p1.uninstall, draft_writer)

    def run_day(self):
        with test_cache.through():
            return product_pipeline.run_pending(self.db, self.out, llm=lambda *a, **k: None,
                                                notify_fn=lambda _t: True, day=NOW.date().isoformat())

    def parents(self, which):
        ids = []
        for agent, job in which:
            spec = next(s for s in draft_writer.PROVEN if s["job"] == job)
            text = draft_writer.with_format_line(job, draft_writer.compose(spec, spec["angles"][0])) \
                if hasattr(draft_writer, "with_format_line") else draft_writer.compose(spec, spec["angles"][0])
            aid = guardrails.request_approval("public_draft", f"Draft: [{agent}] {job} (v1, rules)", text,
                                              db_path=self.db)
            guardrails.decide(aid, True, self.db, reason="owner")
            ids.append(aid)
        results = self.run_day()
        for aid in ids:
            self.assertEqual([r["status"] for r in results if r["id"] == aid], ["prepared"], results)
        return ids

    def test_sheet_variants_built_after_owner_approval(self):
        parents = self.parents(PARENTS[:2])
        rows = pack_variants.propose(self.db, self.out, n=3)
        self.assertEqual({r["parent"] for r in rows}, set(parents))
        self.assertTrue(all(r["basis"] == "niche score" for r in rows))          # no real views here
        for r in rows:
            self.assertEqual(guardrails.get_approval(r["approval_id"], self.db)["status"], "pending")
        self.assertEqual(pack_variants.propose(self.db, self.out, n=3), [])        # asked once per parent
        for r in rows:
            guardrails.decide(r["approval_id"], True, self.db, reason="owner")
        results = self.run_day()
        for r in rows:
            self.assertEqual([x["status"] for x in results if x["id"] == r["approval_id"]], ["prepared"], results)
            pack = next(p for pid, _t, p in sell_ready.find_all_ready_packs(self.out) if pid == r["approval_id"])
            self.assertEqual(sell_ready.evaluate_pack(pack)["status"], sell_ready.STATUS_SELLABLE)
            xml = styles_of(pack)
            self.assertIn("dd/mm/yyyy", xml)
            self.assertNotIn("&quot;$&quot;", xml)
            self.assertIn("India Edition", (Path(pack) / "listing.txt").read_text(encoding="utf-8"))

    def test_never_more_than_three_and_scout_sunday_asks(self):
        import message_diet
        import niche_scout
        parents = self.parents(PARENTS[:2])
        sunday = dt.datetime(2027, 1, 10, 6, 0, tzinfo=dt.timezone.utc)
        with mock.patch.object(message_diet, "enqueue") as card:
            niche_scout.run(self.db, self.out, sunday, brainstorm=lambda _p: "[]")
        made = pack_variants.propose(self.db, self.out)          # already asked by the scout run
        self.assertEqual(made, [])
        self.assertTrue(any("Variants: 2" in c.args[0] for c in card.call_args_list), card.call_args_list)
        with mock.patch("pack_variants.ranked", return_value=[{"aid": a, "title": "t", "path": "p", "basis": "x",
                                                               "value": 1} for a in parents]):
            self.assertEqual(pack_variants.propose(self.db, self.out), [])
        with mock.patch.object(pack_variants, "MAX_TOTAL", 2):
            self.assertEqual(pack_variants.propose(self.db, self.out), [])

    def test_views_win_over_niche_score(self):
        parents = self.parents(PARENTS[:2])
        with mock.patch("pack_variants._views", return_value={parents[1]: 40, parents[0]: 3}):
            rows = pack_variants.ranked(self.db, self.out)
        self.assertEqual([r["aid"] for r in rows], [parents[1], parents[0]])
        self.assertEqual(rows[0]["basis"], "views")

    @unittest.skipUnless(mockups.available(),
                         "needs poppler pdftoppm: a PDF pack's listing pictures are real pages (see docs/Q1-CLOUD-TESTS.md)")
    def test_planner_dark_edition_built(self):
        parent = self.parents(PARENTS[2:])[0]
        rows = pack_variants.propose(self.db, self.out, n=1)
        self.assertEqual([(r["parent"], r["edition"]) for r in rows], [(parent, "dark")])
        guardrails.decide(rows[0]["approval_id"], True, self.db, reason="owner")
        results = self.run_day()
        self.assertEqual([x["status"] for x in results if x["id"] == rows[0]["approval_id"]], ["prepared"], results)
        pack = next(p for pid, _t, p in sell_ready.find_all_ready_packs(self.out) if pid == rows[0]["approval_id"])
        import io
        import pdf_design
        with zipfile.ZipFile(Path(pack) / "product.zip") as archive:
            pdfs = [n for n in archive.namelist() if n.endswith(".pdf")]
            self.assertTrue(pdfs)
            with tempfile.TemporaryDirectory() as tmp:
                for name in pdfs:
                    target = Path(tmp) / Path(name).name
                    target.write_bytes(archive.read(name))
                    self.assertEqual(pdf_design.pdf_style(str(target)), "midnight_focus", name)


if __name__ == "__main__":
    unittest.main()
