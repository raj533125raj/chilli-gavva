"""COA-2: truth check, listing text and niche rotation for the hyperlinked digital planner."""
import json
import shutil
import sqlite3
import tempfile
import unittest
import zipfile
from pathlib import Path

import product_builder
import store_kits
import truth_check

try:
    import PIL  # noqa: F401
    HAS_PILLOW = True
except ImportError:
    HAS_PILLOW = False

LISTING = """# Hyperlinked 2027 Digital Planner

Hyperlinked tablet planner: tap a tab to jump. Works in PDF apps that support links, e.g. GoodNotes.
Clickable side tabs on every page. A year at a glance page, 12 monthly pages and dated daily pages.
"""


@unittest.skipUnless(HAS_PILLOW, "Pillow required")
class PlannerTruth(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import builder_digital_planner
        cls.tmp = Path(tempfile.mkdtemp(prefix="coa2_"))
        cls.linked = cls.tmp / "linked"
        builder_digital_planner.build({"title": "Hyperlinked Digital Planner 2027"}, cls.linked)
        (cls.linked / "listing.md").write_text(LISTING, encoding="utf-8")
        # a plain printable PDF (no links) making the same promises
        import pdf_design
        cls.plain = cls.tmp / "plain"
        cls.plain.mkdir()
        # BIG-23 printables have clickable contents. This negative fixture must
        # really have no navigation, rather than use that now-linked builder.
        plain = pdf_design.Pdf("A4", style="A")
        plain.new_page()
        plain.text(42, 750, "Plain Planner", size=20, bold=True)
        for y in range(80, 700, 22):
            plain.line(42, y, 550, y)
        plain.save(cls.plain / "plain-planner-A4.pdf", title="Plain Planner")
        (cls.plain / "listing.md").write_text(LISTING, encoding="utf-8")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_link_facts_read_from_pdf(self):
        f = truth_check.facts(str(self.linked))
        self.assertEqual(f["links"]["pages"], f["pages"])
        self.assertGreaterEqual(f["links"]["min_links"], truth_check.LINK_TABS_MIN)
        self.assertEqual((f["links"]["bad"], f["links"]["external"]), (0, 0))
        self.assertTrue(f["links"]["landscape"])
        plain = truth_check.facts(str(self.plain))
        self.assertEqual(plain["links"]["links"], 0)

    def test_linked_planner_promises_are_proven(self):
        result = truth_check.check(str(self.linked), with_images=False)
        self.assertIn("hyperlinks", result["proven"])
        self.assertIn("digital tablet version", result["proven"])
        self.assertIn("dated daily pages", result["proven"])
        self.assertEqual(result["verdict"], "ready", result["problems"])

    def test_plain_pdf_cannot_claim_links_or_goodnotes(self):
        result = truth_check.check(str(self.plain), with_images=False)
        joined = " ".join(result["problems"])
        self.assertIn("'hyperlinks'", joined)
        self.assertIn("'digital tablet version'", joined)
        self.assertEqual(result["verdict"], "needs fix")

    def test_external_or_broken_links_do_not_count(self):
        data = (self.linked / "digital_planner.pdf").read_bytes()
        bad = data.replace(b"/Subtype /Link /Rect", b"/Subtype /Link /A << /S /URI >> /Rect", 1)
        self.assertEqual(truth_check.pdf_link_facts(bad)["external"], 1)
        self.assertEqual(truth_check.pdf_link_facts(b"%PDF-1.4\n")["pages"], 0)

    def test_stickers_and_fillable_still_never_proven(self):
        f = truth_check.facts(str(self.linked))
        self.assertFalse(truth_check._proven("stickers", f)[0])
        self.assertFalse(truth_check._proven("fillable / editable PDF", f)[0])

    def test_sanitize_keeps_true_words_and_drops_false_ones(self):
        text = "Hyperlinked planner: tap a tab to jump, works in GoodNotes. A digital planner."
        linked = product_builder._sanitize_text(text, {"kind": "digital_planner"},
                                                facts=truth_check.facts(str(self.linked)))
        self.assertIn("Hyperlinked", linked)
        self.assertIn("GoodNotes", linked)
        self.assertIn("digital planner", linked)
        plain = product_builder._sanitize_text(text, {"kind": "planner"}, facts=truth_check.facts(str(self.plain)))
        self.assertNotIn("Hyperlinked", plain)
        self.assertNotIn("GoodNotes", plain)
        before_build = product_builder._sanitize_text(text, {"kind": "digital_planner"})
        self.assertIn("Hyperlinked", before_build)
        self.assertNotIn("Hyperlinked", product_builder._sanitize_text(text, {"kind": "dated_planner"}))

    def test_gumroad_copy_says_exactly_what_works(self):
        pack = self.tmp / "pack"
        pack.mkdir(exist_ok=True)
        with zipfile.ZipFile(pack / "product.zip", "w") as z:
            for n in ("digital_planner.pdf", "digital_planner_undated.pdf", "README.txt", "LICENSE.txt"):
                z.write(self.linked / n, n)
        self.assertEqual(store_kits.linked_pdf_names(pack), ["digital_planner.pdf", "digital_planner_undated.pdf"])
        copy = store_kits.gumroad_copy(pack, {"title": "Hyperlinked Digital Planner", "description": "A planner."})
        self.assertEqual(copy["product_type"], "digital_planner")
        self.assertIn(store_kits.LINKED_PDF_LINE, copy["whats_inside"])
        self.assertIn(store_kits.LINKED_APPS_LINE, copy["whats_inside"])
        self.assertTrue(any("tap a tab to jump" in s for s in copy["how_to_use"]))
        import listing_description
        text = listing_description.make(pack, {"who_for": ["People planning on a tablet"]},
                                        "A tablet planner with links between pages.")
        self.assertIn("tap a tab to jump", text)
        self.assertIn("e.g. GoodNotes", text)

    def test_plain_pack_gets_no_link_words(self):
        pack = self.tmp / "plainpack"
        pack.mkdir(exist_ok=True)
        with zipfile.ZipFile(pack / "product.zip", "w") as z:
            for p in self.plain.glob("*.pdf"):
                z.write(p, p.name)
            z.writestr("LICENSE.txt", "Personal use only")
        self.assertEqual(store_kits.linked_pdf_names(pack), [])
        copy = store_kits.gumroad_copy(pack, {"title": "Plain Planner", "description": "A planner."})
        self.assertNotIn(store_kits.LINKED_PDF_LINE, copy["whats_inside"])
        self.assertFalse(any("tap a tab" in s for s in copy["how_to_use"]))


class NicheRotationGetsPlanner(unittest.TestCase):
    def test_planner_draft_upgrades_to_linked_builder(self):
        title = "Draft: [2027 Planners Agent] hyperlinked 2027 digital planner for GoodNotes with month tabs"
        self.assertEqual(product_builder.draft_format(title, ""), "digital_planner")
        plain = "Draft: [2027 Planners Agent] printable 2027 monthly planner for classroom teachers"
        self.assertEqual(product_builder.draft_format(plain, ""), "dated_planner")

    def test_priority_seed_is_picked_first_on_planner_night(self):
        import niche_topics
        import recipe_runner
        recipe = recipe_runner._load_yaml(str(Path(__file__).resolve().parent.parent / "recipes" /
                                              "niche_planners_2027.yaml"))
        with tempfile.TemporaryDirectory() as d:
            db = str(Path(d) / "t.db")
            import datetime
            # X26-N adds March wedding preparation; use an actually quiet date between old windows.
            quiet = datetime.datetime(2027, 8, 18, tzinfo=datetime.timezone.utc)
            import season
            self.assertEqual(season.ideas_for('niche_planners_2027', quiet), [])
            tasks = niche_topics.fresh_tasks(recipe, db_path=db, llm=None, now=quiet)
            topics = [t["payload"]["topic"] for t in tasks]
            self.assertEqual(len(topics), 3)
            self.assertIn("hyperlinked 2028 digital planner", topics[0])     # Y4: from August on the next year
            self.assertTrue(topics[0].startswith("[2027 Planners Agent]"))
            self.assertIn("sold on Gumroad", topics[0])
            self.assertEqual(product_builder.draft_format("Draft: " + topics[0][:120], ""), "digital_planner")
            again = niche_topics.fresh_tasks(recipe, db_path=db, llm=None, now=quiet)
            self.assertFalse(any("hyperlinked 2027 digital" in t["payload"]["topic"] for t in again))


if __name__ == "__main__":
    unittest.main()


class ClaimCleanerKeepsAppExample(unittest.TestCase):
    def test_eg_goodnotes_kept_only_in_the_support_links_line(self):
        import title_safety
        out = title_safety.sanitize_claim_text(store_kits.LINKED_APPS_LINE + ". The GoodNotes planner.")
        self.assertIn("support links, e.g. GoodNotes", out)
        self.assertNotIn("The GoodNotes planner", out)
