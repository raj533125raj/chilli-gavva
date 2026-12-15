"""CVF-1: site home = free samples first, bundles, then Budget / Planners / Freelancer / Job search; the
premium cover only after owner approval; Gumroad profile plan + ONE Sunday line with exact clicks."""
from __future__ import annotations

import datetime as dt
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import shop_front

SUNDAY = dt.datetime(2026, 12, 13, 15, 0, tzinfo=dt.timezone.utc)
MONDAY = dt.datetime(2026, 12, 14, 15, 0, tzinfo=dt.timezone.utc)


def model(aid, title, fmt, sample=False):
    base = "https://example.github.io/shop"
    out = {"pack_id": aid, "title": title, "format": fmt, "url": f"{base}/listed-{aid}/",
           "description": f"{title}: real pages inside.", "link": f"https://example.gumroad.com/l/p{aid}",
           "sample": sample, "launch": ""}
    if sample:
        out["sample_page"] = f"{base}/sample-{aid + 100}/"
    return out


MODELS = [model(1, "Calm Weekly Planner", "adhd_planner", sample=True), model(2, "Debt Payoff Tracker", "debt_payoff"),
          model(3, "Freelance Client Log", "freelance_budget"), model(4, "Resume Kit", "resume"),
          model(5, "Wall Art Set", "wallart")]


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="cvf1_"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.db = str(self.tmp / "robot.db")


class CategoryTests(Base):
    def test_categories_in_shop_order(self):
        names = [name for name, _ in shop_front.groups(MODELS)]
        self.assertEqual(names, ["Budget", "Planners", "Freelancer", "Job search", "More templates"])
        self.assertEqual(shop_front.category(MODELS[0]), "Planners")
        self.assertEqual(shop_front.category(MODELS[3]), "Job search")

    def test_home_body_order_samples_bundles_categories(self):
        cards = lambda items: "<cards>" + ",".join(m["title"] for m in items) + "</cards>"
        with mock.patch.object(shop_front, "bundles", return_value=[("Money Bundle", "https://example.gumroad.com/l/b")]):
            body = shop_front.home_body(MODELS, cards, self.db)
        start = body.index("Start here: free samples")
        bundle = body.index("<h2>Bundles</h2>")
        budget = body.index("<h2>Budget</h2>")
        self.assertLess(start, bundle)
        self.assertLess(bundle, budget)
        self.assertLess(budget, body.index("<h2>Planners</h2>"))
        self.assertIn("Free sample: Calm Weekly Planner", body)
        self.assertIn("<cards>Debt Payoff Tracker</cards>", body)
        self.assertNotIn("$", body)

    def test_site_home_render(self):
        import public_catalog
        site = self.tmp / "site"
        site.mkdir()
        with mock.patch.object(shop_front, "bundles", return_value=[]):
            public_catalog.render(site, [dict(m) for m in MODELS], self.db)
        home = (site / "index.html").read_text(encoding="utf-8")
        self.assertIn("Start here: free samples", home)
        self.assertLess(home.index("<h2>Budget</h2>"), home.index("<h2>Job search</h2>"))
        self.assertIn("By format", home)


class CoverTests(Base):
    def test_premium_cover_only_after_approval(self):
        root = self.tmp / "pack"
        (root / "premium").mkdir(parents=True)
        (root / "cover.png").write_bytes(b"old")
        (root / "premium" / "cover-premium.png").write_bytes(b"new")
        with mock.patch("design_review.review", return_value={"state": "pending"}):
            self.assertEqual(shop_front.cover_source(7, root, self.db).name, "cover.png")
        with mock.patch("design_review.review", return_value={"state": "rejected"}):
            self.assertEqual(shop_front.cover_source(7, root, self.db).name, "cover.png")
        for state in ("approved", "applied"):
            with mock.patch("design_review.review", return_value={"state": state}):
                self.assertEqual(shop_front.cover_source(7, root, self.db).name, "cover-premium.png")
        with mock.patch("design_review.review", return_value=None):
            self.assertEqual(shop_front.cover_source(7, root, self.db).name, "cover.png")


class ProfileTests(Base):
    def test_plan_and_one_sunday_line(self):
        with mock.patch.object(shop_front, "bundles", return_value=[("Money Bundle", "https://example.gumroad.com/l/b")]):
            plan = shop_front.write_plan(MODELS, self.tmp / "shop-front", self.db)
        text = (self.tmp / "shop-front" / "GUMROAD_PROFILE_PLAN.md").read_text(encoding="utf-8")
        self.assertEqual([n for n, _ in plan["sections"]][:3], ["Start here: free samples", "Bundles", "Budget"])
        self.assertIn("Edit profile -> Add section -> Products", text)
        self.assertIn("- Budget: Debt Payoff Tracker", text)
        self.assertEqual(shop_front.sunday_line(self.db, MONDAY), "")
        line = shop_front.sunday_line(self.db, SUNDAY)
        self.assertTrue(line.startswith("Gumroad profile: Edit profile > Add section > Products"), line)
        self.assertIn("Start here: free samples > Bundles > Budget", line)
        shop_front.mark_shown(self.db)
        self.assertEqual(shop_front.sunday_line(self.db, SUNDAY), "")          # once per plan
        with mock.patch.object(shop_front, "bundles", return_value=[]):
            shop_front.write_plan(MODELS[1:], self.tmp / "shop-front", self.db)
        self.assertNotEqual(shop_front.sunday_line(self.db, SUNDAY), "")       # the plan changed

    def test_evening_card_sunday_line(self):
        import message_diet
        with mock.patch.object(shop_front, "bundles", return_value=[]):
            shop_front.write_plan(MODELS, self.tmp / "shop-front", self.db)
        text = message_diet.card("evening", self.db, SUNDAY)
        # B11-E-1: Gumroad profile steps are a Sunday extra (/more sunday), not card text
        self.assertIn("Gumroad profile: Edit profile > Add section > Products", message_diet.sunday_details(self.db, SUNDAY))
        self.assertIn("/more sunday", text)
        self.assertLessEqual(len(text.splitlines()), 5)


if __name__ == "__main__":
    unittest.main()
