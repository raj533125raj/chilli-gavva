"""Q1-E-1: one buyer-ready score per pack (files open, pages count, how-to page, year fresh, size cap, visual QA),
one line for the lead, and a pack under the bar never reaches the guarded autolist. Temporary folders only."""
import datetime as dt
import importlib.util
import os
import re
import shutil
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

import buyer_ready
import draft_writer
import guardrails
import gumroad_autolist
import product_pipeline
import proven_specs_p1
import sell_ready

NOW = dt.datetime(2027, 1, 6, 9, 0, tzinfo=dt.timezone.utc)
README = "# P\n\n## How to use\n\n1. a\n2. b\n3. c\n\n## Start here\n\nx\n"


def pdf_bytes(pages=3):
    body = b"".join(b"%d 0 obj << /Type /Page >> endobj\n" % i for i in range(pages))
    return b"%PDF-1.4\n" + body + b"%%EOF\n"


class Parts(unittest.TestCase):
    def pack(self, members, readme=README):
        temp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, temp)
        with zipfile.ZipFile(Path(temp) / "product.zip", "w") as archive:
            for name, data in members.items():
                archive.writestr(name, data)
        (Path(temp) / "README.md").write_text(readme, encoding="utf-8")
        return Path(temp)

    def score(self, folder):
        with mock.patch("buyer_ready._visual", return_value=True):
            return buyer_ready.score(folder, now=NOW)

    def test_good_pack_six_of_six(self):
        result = self.score(self.pack({"p-A4.pdf": pdf_bytes(), "p-Letter.pdf": pdf_bytes(), "README.md": README}))
        self.assertEqual(result["score"], 6, result)
        self.assertTrue(result["passed"])
        self.assertEqual(buyer_ready.line(result, 4), "#4 buyer-ready 6/6")

    def test_broken_pdf_fails_files_open(self):
        result = self.score(self.pack({"p-A4.pdf": b"not a pdf", "README.md": README}))
        self.assertFalse(result["parts"]["files_open"])
        self.assertFalse(result["passed"])
        self.assertIn("files open", buyer_ready.line(result))

    def test_too_few_pages(self):
        result = self.score(self.pack({"p-A4.pdf": pdf_bytes(1)}))
        self.assertFalse(result["parts"]["pages"])

    def test_no_how_to(self):
        result = self.score(self.pack({"p-A4.pdf": pdf_bytes()}, readme="# P\n"))
        self.assertFalse(result["parts"]["how_to"])
        self.assertIn("README lo 'How to use'", " ".join(result["fixes"]))

    def test_old_year_fails(self):
        folder = self.pack({"p-A4.pdf": pdf_bytes()}, README + "\n2026 calendar planner\n")
        (folder / "listing.txt").write_text("Title: 2026 Planner\n", encoding="utf-8")
        self.assertFalse(self.score(folder)["parts"]["year_fresh"])

    def test_size_cap(self):
        folder = self.pack({"p-A4.pdf": pdf_bytes()})
        with mock.patch.object(buyer_ready, "SIZE_CAP_MB", 0):
            self.assertFalse(self.score(folder)["parts"]["size_cap"])

    def test_visual_flags_from_saved_report_or_deep_qa(self):
        folder = self.pack({"p-A4.pdf": pdf_bytes()})
        (folder / "visual_qa.json").write_text('{"flags": ["clipped text"]}', encoding="utf-8")
        self.assertFalse(buyer_ready._visual(folder))
        (folder / "visual_qa.json").unlink()
        report = {"checks": {"deep_qa": {"hard_fail": False,
                                          "issues": ["Deep QA: Text 'x' at x=1 is outside 5mm safe margin"]}}}
        self.assertFalse(buyer_ready._visual(folder, report))
        self.assertTrue(buyer_ready._visual(folder, {"checks": {"deep_qa": {"hard_fail": False, "issues": []}}}))

    def test_xlsx_counts_tabs(self):
        import io
        book = io.BytesIO()
        with zipfile.ZipFile(book, "w") as x:
            x.writestr("xl/workbook.xml", "<w/>")
            for i in (1, 2, 3):
                x.writestr(f"xl/worksheets/sheet{i}.xml", "<s/>")
        result = self.score(self.pack({"t.xlsx": book.getvalue()}))
        self.assertTrue(result["parts"]["files_open"] and result["parts"]["pages"], result)


def gated_autolist(tmp):
    """gumroad_autolist with docs/Q1-HANDOFF-autolist-buyer-ready.patch applied (temp module), or the real one
    once the lead applied it."""
    if "buyer_ready.allowed" in Path(gumroad_autolist.__file__).read_text(encoding="utf-8"):
        return gumroad_autolist
    root = Path(__file__).resolve().parents[1]
    source = (root / "gumroad_autolist.py").read_text(encoding="utf-8")
    patch = (root / "docs" / "Q1-HANDOFF-autolist-buyer-ready.patch").read_text(encoding="utf-8")
    for hunk in re.split(r"(?m)^@@.*\n", patch)[1:]:
        old = "".join(l[1:] + "\n" for l in hunk.splitlines() if l[:1] in (" ", "-"))
        new = "".join(l[1:] + "\n" for l in hunk.splitlines() if l[:1] in (" ", "+"))
        assert source.count(old) == 1, "handoff patch no longer applies"
        source = source.replace(old, new)
    path = Path(tmp) / "gumroad_autolist_q1e.py"
    path.write_text(source, encoding="utf-8")
    spec = importlib.util.spec_from_file_location("gumroad_autolist_q1e", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Gate(unittest.TestCase):
    """A real built pack scores 6/6 and is picked; the same pack under the bar is NOT YET and never picked."""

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

    def test_real_pack_passes_and_under_bar_is_never_picked(self):
        spec = next(s for s in draft_writer.PROVEN if s["job"] == "Wedding Budget Planner")
        aid = guardrails.request_approval("public_draft", "Draft: [Budget Sheets Agent] Wedding Budget Planner (v1)",
                                          draft_writer.compose(spec, spec["angles"][0]), db_path=self.db)
        guardrails.decide(aid, True, self.db, reason="owner")
        results = product_pipeline.run_pending(self.db, self.out, llm=lambda *a, **k: None,
                                               notify_fn=lambda _t: True, day=NOW.date().isoformat())
        self.assertEqual([r["status"] for r in results if r["id"] == aid], ["prepared"], results)
        pack = next(p for pid, _t, p in sell_ready.find_all_ready_packs(self.out) if pid == aid)
        self.assertEqual(sell_ready.evaluate_pack(pack)["status"], sell_ready.STATUS_SELLABLE)
        self.assertEqual(buyer_ready.score(pack, now=NOW)["score"], 6, buyer_ready.score(pack, now=NOW))
        self.assertTrue(buyer_ready.allowed(pack, now=NOW))
        self.assertEqual(buyer_ready.lines(self.out, NOW), [f"#{aid} buyer-ready 6/6"])
        gumroad_autolist._ensure_profiles(self.out, self.db)
        gumroad_autolist.put('buyer_ready_on', True, self.db)  # X26: gate is now explicitly opt-in
        with tempfile.TemporaryDirectory() as tmp:
            autolist = gated_autolist(tmp)
            self.assertEqual([p.aid for p in autolist.choices(self.db, self.out, NOW, {"include": {aid}})], [aid])
            low = {"parts": dict.fromkeys(buyer_ready.PARTS, True), "score": 5, "bar": 6, "passed": False,
                   "fixes": ["x"]}
            low["parts"]["how_to"] = False
            with mock.patch("buyer_ready.score", return_value=low):
                self.assertFalse(buyer_ready.allowed(pack, now=NOW))
                self.assertEqual(sell_ready.evaluate_pack(pack)["status"], sell_ready.STATUS_SELLABLE)  # sell cards untouched
                self.assertEqual(autolist.choices(self.db, self.out, NOW, {"include": {aid}}), [])
            with mock.patch("buyer_ready.score", side_effect=RuntimeError("broken")):
                self.assertFalse(buyer_ready.allowed(pack, now=NOW))

if __name__ == "__main__":
    unittest.main()
