"""B12-A: a sell-test "Change (title, cover)" is carried out through the existing guarded paths (fake Gumroad API)."""
import datetime as dt
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "tests"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import design_review  # noqa: E402
import gumroad_autolist as auto  # noqa: E402
import selltest_auto  # noqa: E402
from test_cud1_selltest_auto import DAY7, Base  # noqa: E402


def _fake_draw(folder, tmp):
    """Real files where design_review expects the drawn candidates (the drawing itself is tested elsewhere)."""
    import premium_covers
    import sell_previews
    out = Path(folder) / "premium"
    (out / "previews").mkdir(parents=True, exist_ok=True)
    for name in (premium_covers.FILES["cover"], premium_covers.FILES["thumb"]):
        (out / name).write_bytes(b"\x89PNG\r\n\x1a\n" + name.encode())
    for name in sell_previews.NAMES:
        (out / "previews" / name).write_bytes(b"\x89PNG\r\n\x1a\n" + name.encode())
    return out


class SellTestChange(Base):
    def fakes(self):
        # Real title_truth gate and real design_review queue; only the heavy drawing / builders are faked.
        patches = [p for p in super().fakes()
                   if getattr(p, "attribute", "") not in ("make_pack_covers", "queue", "truth_reasons")]
        return patches + [mock.patch("design_review._draw", side_effect=_fake_draw),
                          mock.patch("mockups.available", return_value=True)]

    def listed(self, aid, **kw):
        pid = super().listed(aid, **kw)
        (self.products / "upload" / f"{aid}-planner" / "README.md").write_text(f"# Daily Focus Planner\n")
        return pid

    def test_change_retitles_truthfully_and_cover_waits_for_pics(self):
        pid = self.listed(12, views=80)
        self.assertEqual(self.run_at(DAY7), [(12, 7, "Change")])
        self.assertEqual(self.client.products[pid]["name"], "Daily Focus Planner Pages 12")
        self.assertNotIn("image", [c[0] for c in self.client.calls])      # nothing uploaded before Approve
        self.assertEqual([p["aid"] for p in design_review.pending(self.db)], [12])
        line = selltest_auto.evening_line(self.db, DAY7)
        self.assertIn("#12 day 7 review — kotha title pettanu; cover /pics 12 lo", line)
        # Owner approves in /pics -> the existing apply path uploads the images to the SAME product.
        self.assertEqual(design_review.decide(12, True, self.db, DAY7), "approved")
        self.assertEqual(design_review.apply_approved(self.db, self.client, DAY7), [12])
        self.assertIn("image", [c[0] for c in self.client.calls])
        self.assertEqual(self.client.products[pid]["short_url"], "https://example.gumroad.com/l/p12")

    def test_untruthful_title_b_is_skipped_for_a_truthful_one(self):
        def tournament(pack, kind, aid, base, db_path, now=None, excluded_titles=()):
            return {"A": f"Weekly Focus Planner {aid}", "B": f"Budget Tracker Spreadsheet {aid}", "scores": []}
        pid = self.listed(12, views=80)
        with mock.patch("title_tournament.run", side_effect=tournament):
            patches = [p for p in self.fakes() if getattr(p, "attribute", "") != "run"]
            for p in patches:
                p.start()
            try:
                selltest_auto.run(self.db, str(self.products), DAY7, client=self.client)
            finally:
                for p in patches:
                    p.stop()
        self.assertEqual(self.client.products[pid]["name"], "Weekly Focus Planner 12")

    def test_no_truthful_title_means_no_title_change(self):
        def tournament(pack, kind, aid, base, db_path, now=None, excluded_titles=()):
            return {"A": f"Budget Sheet {aid}", "B": f"Budget Tracker Spreadsheet {aid}", "scores": []}
        pid = self.listed(12, views=80)
        with mock.patch("title_tournament.run", side_effect=tournament):
            patches = [p for p in self.fakes() if getattr(p, "attribute", "") != "run"]
            for p in patches:
                p.start()
            try:
                selltest_auto.run(self.db, str(self.products), DAY7, client=self.client)
            finally:
                for p in patches:
                    p.stop()
        self.assertEqual(self.client.products[pid]["name"], "Old Title 12 Planner")
        self.assertNotIn("update", [c[0] for c in self.client.calls])
        self.assertNotIn("kotha title", selltest_auto.evening_line(self.db, DAY7))
        self.assertIn("cover /pics 12 lo", selltest_auto.evening_line(self.db, DAY7))

    def test_pics_uploads_share_the_three_a_day_ledger(self):
        patches = [mock.patch("design_review._draw", side_effect=_fake_draw),
                   mock.patch("mockups.available", return_value=True)]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        import gumroad_retitle
        day = auto.local_day(DAY7)
        for aid in (1, 2, 3):
            self.listed(aid, views=80)
            with gumroad_retitle.connect(self.db) as conn:   # three store changes today = the shared 3
                conn.execute("INSERT INTO listing_retitles(product_id,aid,day,old_title,new_title,description,url,"
                             "state,reported) VALUES(?,?,?,'a','b','c','u','done',0)", (f"p{aid}", aid, day))
            design_review.queue(aid, f"p{aid}", "", self.products / "upload" / f"{aid}-planner", self.db, DAY7)
            design_review.decide(aid, True, self.db, DAY7)
        # The same three products may still get their approved images; a fourth product may not.
        self.listed(4, views=0)
        with design_review.connect(self.db) as conn:
            conn.execute("INSERT INTO design_reviews (aid, product_id, url, digest, folder, state, created) "
                         "VALUES (4, 'p4', '', 'x', '/nonexistent', 'approved', '2026-12-07T00:00:00')")
        applied = design_review.apply_approved(self.db, self.client, DAY7)
        self.assertEqual(sorted(applied), [1, 2, 3])
        self.assertEqual(design_review.review(4, self.db)["state"], "approved")
        with design_review.connect(self.db) as conn:
            import listing_repairs
            self.assertEqual(len(listing_repairs.used_products(conn, auto.local_day(DAY7))), 3)

    def test_switch_off_nothing_changes(self):
        pid = self.listed(12, views=80)
        auto.put("owner_off", True, self.db)
        self.assertEqual(self.run_at(DAY7), [])
        self.assertEqual(self.client.products[pid]["name"], "Old Title 12 Planner")
        self.assertEqual(design_review.pending(self.db), [])


if __name__ == "__main__":
    unittest.main()
