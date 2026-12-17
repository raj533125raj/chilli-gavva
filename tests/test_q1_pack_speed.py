"""Q1-F-1: the speed fix (truth_check cache ignores the robot's own report files) keeps the same output.
Builds one real proven pack in a temporary folder; nothing is written into the repo."""
import importlib.util
import os
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

import mockups
import pack_timing

ROOT = Path(__file__).resolve().parents[1]
PATCH = ROOT / "docs" / "Q1-HANDOFF-truth-image-cache.patch"


def patched_truth_check(tmp):
    """truth_check with the handoff applied (in a temp module), or the real one once the lead applied it."""
    import truth_check
    if hasattr(truth_check, "_NOT_DRAWN"):
        return truth_check
    source = (ROOT / "truth_check.py").read_text(encoding="utf-8")
    for hunk in re.split(r"(?m)^@@.*\n", PATCH.read_text(encoding="utf-8"))[1:]:
        old = "".join(l[1:] + "\n" for l in hunk.splitlines() if l[:1] in (" ", "-"))
        new = "".join(l[1:] + "\n" for l in hunk.splitlines() if l[:1] in (" ", "+"))
        assert source.count(old) == 1, "handoff patch no longer applies"
        source = source.replace(old, new)
    path = Path(tmp) / "truth_check_q1f.py"
    path.write_text(source, encoding="utf-8")
    spec = importlib.util.spec_from_file_location("truth_check_q1f", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def without_files(result):
    files = [n for n in result.get("files", []) if n not in pack_timing.REPORT_FILES]
    return {**result, "files": files}


@unittest.skipUnless(mockups.available(), "needs Pillow + poppler (installed in CI)")
class SameOutput(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import draft_writer
        import proven_specs_p1
        proven_specs_p1.install(draft_writer)
        cls.addClassCleanup(proven_specs_p1.uninstall, draft_writer)
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        spec = next(s for s in draft_writer.PROVEN if s["job"] == "Wedding Budget Planner")
        out = os.path.join(cls.temp.name, "builds")
        cls.timing = pack_timing.measure_pack(71, "Budget Sheets Agent", draft_writer.compose(spec, spec["angles"][0]),
                                              os.path.join(cls.temp.name, "f.db"), out)
        cls.folder = Path(out) / cls.timing["folder"]

    def test_pack_still_passes_every_check(self):
        self.assertEqual(self.timing["status"], "ready")
        for name in pack_timing.REPORT_FILES:
            self.assertTrue((self.folder / name).is_file(), name)

    def test_report_files_change_no_picture_word(self):
        bare = Path(self.temp.name) / "bare" / self.folder.name
        shutil.copytree(self.folder, bare, ignore=shutil.ignore_patterns(*pack_timing.REPORT_FILES))
        self.assertEqual(pack_timing.drawn_words(self.folder), pack_timing.drawn_words(bare))
        self.assertNotEqual(pack_timing.files_digest(self.folder), pack_timing.files_digest(bare))
        self.assertEqual(pack_timing.files_digest(self.folder, pack_timing.REPORT_FILES),
                         pack_timing.files_digest(bare, pack_timing.REPORT_FILES))

    def test_fix_draws_once_for_two_checks_same_verdict(self):
        import truth_check
        with tempfile.TemporaryDirectory() as tmp:
            fixed = patched_truth_check(tmp)
            work = Path(tmp) / self.folder.name
            shutil.copytree(self.folder, work)
            report = work / "TRUTH_CHECK.md"
            report.unlink()
            fixed._TEXTS_CACHE.clear()
            with pack_timing.DrawCounter() as draws:
                first = fixed.check(str(work))
                report.write_text("# Truth check\nREADY\n", encoding="utf-8")   # the robot writes its report
                second = fixed.check(str(work))
            self.assertEqual(draws.calls, 1)
            self.assertEqual(without_files(first), without_files(second))   # only the file list names the report
            truth_check._TEXTS_CACHE.clear()
            self.assertEqual(truth_check.check(str(work)), second)   # same verdict as the current checker
            (work / "listing.md").write_text((work / "listing.md").read_text() + "\nchanged\n")
            with pack_timing.DrawCounter() as draws:
                fixed.check(str(work))
            self.assertEqual(draws.calls, 1)     # a real file change still draws again

    def test_timing_line(self):
        text = pack_timing.line("Wedding Budget Planner", self.timing)
        self.assertRegex(text, r"build [\d.]+s, kit [\d.]+s, sell check [\d.]+s, pictures drawn \dx")


if __name__ == "__main__":
    unittest.main()
