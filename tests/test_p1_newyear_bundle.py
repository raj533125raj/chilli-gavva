"""P1-D-1: the BUILD side of themed 'New Year reset' bundles (zip, one folder per pack, cover, facts).
Listing text and listing belong to gumroad_bundles (P2). Temporary folders only."""
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

import bundle_builder

try:
    from PIL import Image
except ImportError:      # CI installs Pillow; the cover needs it
    Image = None


def make_pack(root, name, title, tags, files):
    folder = Path(root) / name
    folder.mkdir(parents=True)
    with zipfile.ZipFile(folder / "product.zip", "w") as archive:
        for fname, body in files.items():
            archive.writestr(fname, body)
    (folder / "listing.txt").write_text(f"Title: {title}\n\nDescription:\nA pack.\n\nTags: {', '.join(tags)}\n",
                                        encoding="utf-8")
    (folder / "LICENSE.txt").write_text("Personal use only.\n", encoding="utf-8")
    if Image is not None:
        Image.new("RGB", (1280, 720), (200, 220, 240)).save(folder / "cover.png")
    return folder


@unittest.skipUnless(Image is not None, "needs Pillow")
class NewYearBundle(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.packs = [
            make_pack(self.root / "p", "1-family-budget", "Families 2027 Family Monthly Budget Spreadsheet",
                      ["2027 budget", "family budget"], {"budget.xlsx": b"x" * 50, "README.md": b"# Budget"}),
            make_pack(self.root / "p", "2-debt", "Families Debt Payoff Tracker Spreadsheet",
                      ["debt payoff tracker"], {"debt.xlsx": b"y" * 40}),
            make_pack(self.root / "p", "3-budget-two", "Adults Monthly Budget And Bills Spreadsheet",
                      ["monthly budget"], {"bills.xlsx": b"z"}),                      # same job as #1
            make_pack(self.root / "p", "4-old-planner", "Adults 2026 Goals Planner", ["2026 planner"],
                      {"planner-2026.pdf": b"%PDF"}),                                  # names a past year
            make_pack(self.root / "p", "5-jobs", "Job Seekers Job Application Tracker Spreadsheet",
                      ["job application tracker"], {"jobs.xlsx": b"j"}),
            make_pack(self.root / "p", "6-pet", "Pet Care Log", ["pet care"], {"pet.xlsx": b"p"}),  # not the theme
        ]

    def test_members_one_per_job_no_past_year_no_off_theme(self):
        members = bundle_builder.theme_members(self.packs, year=2027)
        self.assertEqual([m["pack_id"] for m in members], ["1-family-budget", "2-debt", "5-jobs"])

    def test_zip_has_one_folder_per_pack_and_facts_match(self):
        folder = bundle_builder.build_theme_bundle(self.packs, self.root / "bundles", year=2027)
        with zipfile.ZipFile(folder / "product.zip") as archive:
            names = archive.namelist()
            self.assertIsNone(archive.testzip())
        self.assertEqual(names[:3], ["CONTENTS.txt", "README.txt", "LICENSE.txt"])
        facts = json.loads((folder / "FACTS.json").read_text())
        subs = [m["folder"] for m in facts["members"]]
        member_files = [n for n in names if "/" in n]
        self.assertTrue(all(n.split("/", 1)[0] in subs for n in member_files))
        self.assertEqual(facts["total_files"], len(member_files))
        self.assertEqual(sorted(f"{m['folder']}/{f}" for m in facts["members"] for f in m["files"]),
                         sorted(member_files))
        self.assertEqual(facts["years_named"], ["2027"])
        self.assertNotIn("2026", (folder / "product.zip").read_bytes().decode("latin-1"))
        with Image.open(folder / "cover.png") as cover:
            self.assertEqual(cover.size, (1280, 720))
        self.assertFalse(any(p.name == "listing.txt" for p in folder.iterdir()))      # listing text is P2's

    def test_rebuild_is_atomic_and_same_id(self):
        first = bundle_builder.build_theme_bundle(self.packs, self.root / "bundles", year=2027)
        second = bundle_builder.build_theme_bundle(self.packs, self.root / "bundles", year=2027)
        self.assertEqual(first, second)
        self.assertEqual([p.name for p in (self.root / "bundles").iterdir()], [first.name])

    def test_too_few_packs_refused(self):
        with self.assertRaises(ValueError):
            bundle_builder.build_theme_bundle(self.packs[3:4] + self.packs[5:], self.root / "b", year=2027)

    def test_unsafe_member_path_refused(self):
        bad = make_pack(self.root / "p", "7-bad", "Families Sinking Funds Savings Tracker", ["savings"],
                        {"../escape.txt": b"no"})
        with self.assertRaises(ValueError):
            bundle_builder.build_theme_bundle([bad, self.packs[0]], self.root / "b", year=2027)


if __name__ == "__main__":
    unittest.main()
