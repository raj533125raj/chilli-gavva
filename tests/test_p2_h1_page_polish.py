"""P2-H-1: tags / category / summary / thumbnail missing on live products -> guarded fix from the real files
(3 products a day, read-back), also when the full listing build is not possible. Text is already true here."""
import datetime as dt
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("CHILLI_TEST", "1")

try:
    from PIL import Image
except ImportError:
    Image = None

import listing_audit as audit  # noqa: E402
import listing_repairs as repairs  # noqa: E402
import test_p2_a2_truth_25 as p2_a2_truth_25_tests  # noqa: E402

CATEGORIES = [{"id": 1, "path": "Productivity > Planners templates"},
              {"id": 2, "path": "Personal finance > Spreadsheets"},
              {"id": 3, "path": "Career > Resume templates"}]


@unittest.skipUnless(Image, "Pillow required")
class PagePolish(unittest.TestCase):
    day = p2_a2_truth_25_tests.TwentyFiveTrue.day
    gate = p2_a2_truth_25_tests.TwentyFiveTrue.gate

    def setUp(self):
        p2_a2_truth_25_tests.TwentyFiveTrue.setUp(self)   # the shared 25-listing fixture (its own tests are not repeated here)
        for n in range(12):   # the truth fixes first (text is not under test here)
            repairs.run(self.db, self.root, self.day(n), self.client)
        for folder in self.packs.values():
            Image.new("RGB", (1280, 720), (90, 120, 110)).save(folder / "cover.png")
        for p in self.remote.values():
            p.update(tags=[], custom_summary="", thumbnail_url="", taxonomy_id="", category="")
        self.client.list_categories.side_effect = lambda: list(CATEGORIES)

        def upload(pid, path, thumbnail=False):
            if thumbnail:
                self.remote[pid]["thumbnail_url"] = f"https://example.com/{pid}-thumb.jpg"
        self.client.upload_image.side_effect = upload

        def update(pid, **fields):
            self.remote[pid].update(fields)
            if "taxonomy_id" in fields:
                self.remote[pid]["category"] = next(c["path"] for c in CATEGORIES if c["id"] == fields["taxonomy_id"])
        self.client.update_listing.side_effect = update
        self.client.update_listing.reset_mock()

    def test_all_25_polished_3_a_day(self):
        before = {pid: repairs.invariant(p) for pid, p in self.remote.items()}
        for n in range(12, 24):
            fixed = repairs.run(self.db, self.root, self.day(n), self.client)
            self.assertLessEqual(len(fixed), 3)
        for pid, p in self.remote.items():
            checks = audit.audit_product(p, self.packs[int(pid[1:])])["checks"]
            self.assertTrue(checks["tags"], (pid, p["tags"]))
            self.assertTrue(checks["thumbnail"], pid)
            self.assertTrue(p["custom_summary"], pid)
            self.assertEqual(repairs.invariant(p), before[pid], pid)     # price, files, URL never change
            self.assertLessEqual(len(p["custom_summary"]), 200)
        import gumroad_autolist as auto
        todo = {i["aid"] for i in auto.get(repairs.STORE_TODO_KEY, [], self.db) if i["what"] == "category"}
        for pid, p in self.remote.items():   # an official category, or ONE owner /todo item when none fits
            self.assertTrue(bool(p["taxonomy_id"]) != (int(pid[1:]) in todo), pid)
        self.assertIn(110, todo)
        for call in self.client.update_listing.call_args_list:
            self.assertLessEqual(set(call.kwargs), {"name", "description", "tags", "custom_summary", "taxonomy_id"})

    def test_switch_off_nothing_written(self):
        import gumroad_autolist as auto
        auto.put("owner_off", True, self.db)
        self.assertEqual(repairs.run(self.db, self.root, self.day(12), self.client), [])
        self.client.update_listing.assert_not_called()
        self.client.upload_image.assert_not_called()

    def test_no_real_cover_no_thumbnail(self):
        (self.packs[31] / "cover.png").write_bytes(b"not an image")
        fields, images, thumb = repairs.files_polish(self.remote["p31"], self.packs[31], self.db, None)
        self.assertIsNone(thumb)
        self.assertEqual(images, [])                                    # never made-up previews
        self.assertIn("tags", fields)


if __name__ == "__main__":
    unittest.main()
