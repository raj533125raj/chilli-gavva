"""V1-E: the year editions in the shop: draft -> build -> truth check -> upload pack; true words; one Draft a day; the free sample."""
import datetime as dt
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import app_desk
import draft_quality
import draft_titles
import draft_writer
import guardrails
import gumroad_autolist as auto
import listing_lint
import planner_2027
import planner_2027_shop as shop
import product_builder as pb
import product_pipeline as pipeline
import sell_ready
import truth_check
from planner_2027_editions import EDITIONS


class Words(unittest.TestCase):
    def test_every_draft_is_complete_and_finds_its_edition(self):
        for name in shop.ORDER:
            text = shop.draft(name)
            topic = f"[2027 Planners Agent] {shop.title(name).lower()} for {EDITIONS[name]['who']}"
            with self.subTest(name):
                self.assertEqual(draft_writer.completeness_reasons(text, topic, set()) + draft_quality.validate(text) + draft_titles.validate(text), [])
                self.assertEqual(draft_writer.candidates(topic, "dated_planner")[0]["job"], f"{shop.short(name)} {shop.WORD}")
                self.assertEqual(shop.edition_for(shop.title(name)), name)
                self.assertTrue(all(len(tag) <= 19 or tag == "small shop planner" for tag in shop.TAGS[name]), shop.TAGS[name])
                spec, why = pb.fallback_spec("2027 Planners Agent", text)
                self.assertIsNone(why)
                self.assertEqual(spec["year_edition"], name)
                self.assertEqual(spec["listing"]["description"], shop.description(name))     # no cleaner changed a word
                self.assertEqual(listing_lint.garble_issues(shop.description(name)), [])

    def test_school_year_and_undated_editions(self):
        for name in shop.SCHOOL + shop.UNDATED:
            text = shop.draft(name)
            with self.subTest(name):
                self.assertEqual(draft_quality.validate(text) + draft_titles.validate(text), [])
                spec, why = pb.fallback_spec("2027 Planners Agent", text)
                self.assertIsNone(why)
                self.assertEqual(spec["year_edition"], name)
                self.assertEqual(spec["listing"]["description"], shop.description(name))
                self.assertEqual(listing_lint.garble_issues(shop.description(name)), [])
                self.assertLessEqual(max(map(len, shop.tags(name))), 19)
                if name in shop.UNDATED:
                    self.assertNotIn("2027", text)

    def test_only_what_fits_the_season_is_offered(self):
        self.assertIn("everyday", shop.in_season("2027-03-31"))
        self.assertNotIn("everyday", shop.in_season("2027-04-01"))
        self.assertNotIn("teacher+school", shop.in_season("2027-03-31"))
        self.assertIn("teacher+school", shop.in_season("2027-04-01"))
        self.assertEqual(shop.in_season("2028-01-01"), shop.UNDATED)

    def test_other_dated_planners_stay_as_they_are(self):
        for text in ("2027 Teacher Planner for Classroom Teachers", "2027 New Year Planner for Busy Adults", "Daily And Weekly Planner"):
            self.assertIsNone(shop.edition_for(text))

    def test_the_named_pages_exist(self):
        words = {"everyday": ["Repairs", "Seasonal jobs", "Lent and borrowed", "Gift list for the year", "Sizes and measures", "Parcels and returns", "Day trips", "Empty your head"],
                 "student": ["All hand-in dates", "Reading list", "Mistakes worth keeping"], "teacher": ["Timetable", "Seating plan 1", "Test plan", "Lesson for a stand-in", "Who was absent"],
                 "freelancer": ["Client list", "Follow-ups", "Hours by month"], "family": ["Important numbers", "For the babysitter", "Pets", "Pocket money"],
                 "wedding": ["Addresses for the invitations", "Payments", "Plan of the day", "Music"], "shop": ["Custom order", "Returns and problems", "Count day", "Christmas plan"],
                 "job": ["What I am good at", "Offers side by side", "After the talk"]}
        for name, titles in words.items():
            self.assertLessEqual(set(titles), {title for _group, title in shop.own_pages(name)}, name)


class Pack(unittest.TestCase):
    def test_draft_becomes_a_pack_that_passes_every_check(self):
        with tempfile.TemporaryDirectory() as temp:
            spec, _why = pb.fallback_spec("2027 Planners Agent", shop.draft("job"))
            folder = Path(temp) / pb.build_product(spec, 7, temp)
            self.assertEqual(len(list(folder.glob("*.pdf"))), 6)
            result = truth_check.check(str(folder))
            self.assertEqual((result["verdict"], result["problems"]), ("ready", []))
            self.assertIn("hyperlinks", result["proven"])
            listing = (folder / "listing.md").read_text()
            self.assertIn("26 extra pages are made only for", listing)
            self.assertIn("are hyperlinks", listing)
            self.assertIn("page count: 512, Half Letter", listing)
            report = sell_ready.evaluate_pack(pipeline.prepare_upload(folder.name, temp))
            self.assertEqual(report["status"], sell_ready.STATUS_SELLABLE, report)

    def test_free_sample_is_one_month_and_never_points_outside(self):
        with tempfile.TemporaryDirectory() as temp:
            for name in shop.ORDER:
                facts = shop.sample(os.path.join(temp, f"{name}-A4.pdf"), name)
                self.assertEqual(facts["pages"], 14, name)
            links = truth_check.pdf_link_facts(Path(temp, "family-A4.pdf").read_bytes())
            self.assertEqual((links["pages"], links["bad"], links["external"]), (14, 0, 0))
            texts = truth_check._pdf_pages(os.path.join(temp, "family-A4.pdf"))[2]["items"]
            self.assertTrue(any("ONLY IN THE FULL PLANNER" in item[-1] for item in texts))


class OneADay(unittest.TestCase):
    def test_off_by_default_then_one_new_edition_a_day(self):
        with tempfile.TemporaryDirectory() as temp, mock.patch.object(pipeline, "_allowed", return_value=True), \
                mock.patch("supply.room_today", return_value=3), mock.patch.object(pb, "PRODUCTS_DIR", temp):
            db = os.path.join(temp, "robot.db")
            start = dt.datetime(2026, 12, 26, 6, tzinfo=dt.timezone.utc)
            self.assertIsNone(app_desk.run(db, start))
            self.assertEqual(app_desk.evening_line(db, start), "")
            auto.put(shop.SWITCH, True, db)
            self.assertIn("free app pages", app_desk.evening_line(db, start))      # told once
            app_desk.mark_reported(db)
            self.assertEqual(app_desk.evening_line(db, start), "")
            ids = []
            for n in range(len(shop.ORDER + shop.UNDATED) + 1):
                day = start + dt.timedelta(days=n)
                ids.append(app_desk.run(db, day))
                self.assertIsNone(app_desk.run(db, day))
                if n == 0:
                    self.assertIn(shop.title("everyday"), app_desk.evening_line(db, day))
            self.assertIsNone(ids.pop())
            saved = [guardrails.get_approval(i, db) for i in ids]
            self.assertEqual({row["status"] for row in saved}, {"pending"})
            self.assertEqual([shop.edition_for(row["title"]) for row in saved], shop.ORDER + shop.UNDATED)


if __name__ == "__main__":
    unittest.main()
