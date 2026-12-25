"""V1-J: the offline apps: sums and dates (with Node when it is there), closed files, true words, draft -> build -> upload pack."""
import datetime as dt
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import app_desk
import app_kit
import app_shop as shop
import builder_offline_app as builder
import draft_quality
import draft_titles
import draft_writer
import guardrails
import gumroad_autolist as auto
import pdf_print_check
import product_builder as pb
import product_pipeline as pipeline
import sell_ready
import tg_apps
import tg_planners
import truth_check

ROOT = Path(__file__).resolve().parent.parent
NODE = shutil.which("node") or shutil.which("node", path="/usr/local/bin:/opt/homebrew/bin")

LOGIC = r"""
const L = require(process.argv[1]), a = require("assert");
a.equal(L.cents("1.234,56"), 123456); a.equal(L.cents("-1,234.56"), -123456); a.equal(L.cents("12"), 1200);
a.equal(L.add("2027-12-31", 1), "2028-01-01"); a.equal(L.add("2028-02-28", 1), "2028-02-29"); a.equal(L.gap("2027-03-27", "2027-03-29"), 2);
let i = L.invoice({ lines: [{ qty: 2, price: 18000 }, { qty: 2, price: 4500 }], off: 5, tax: 20 });
a.equal(i.total, 51300);
a.equal(L.invoice({ lines: [{ qty: 3, price: 333 }], off: "", tax: "" }).total, 999);
a.equal(L.nextNumber(["2026-001", "2026-009"], "2026-001"), "2026-010");
a.deepEqual(L.csv('a;b\n"x;y";2\n')[1], ["x;y", "2"]);
a.ok(!/^[=+@]/.test(L.csvCell("=1+1").replace(/^"/, "")));
let p = L.study([{ id: "t", exam: "x", minutes: 60, hard: 1 }], [{ id: "x", date: "2027-01-04" }], [0, 45, 45, 45, 45, 45, 60], "2027-01-01");
a.equal(p.plan.reduce((n, r) => n + r.minutes, 0), 60); a.ok(p.plan.every(r => r.day < "2027-01-04")); a.equal(p.left.length, 0);
p = L.study([{ id: "t", exam: "x", minutes: 600 }], [{ id: "x", date: "2027-01-02" }], [0, 45, 45, 45, 45, 45, 60], "2027-01-01");
a.equal(p.left[0].minutes, 555);
a.ok(L.backup("no json", "k").error); a.ok(L.backup('{"kit":1,"app":"other","lists":{}}', "k").error);
a.ok(L.backup('{"kit":1,"app":"k","lists":{"a":[{"name":"no id"}]}}', "k").error);
a.ok(L.backup('{"kit":1,"app":"k","lists":{"a":[{"id":"1"}]}}', "k").data);
a.equal(L.worked("08:30", "12:00", 15), 195); a.equal(L.worked("22:00", "01:30", ""), 210); a.equal(L.worked("08:00", "", 5), ""); a.equal(L.hours(195), "3:15");
a.equal(L.perYear(1299, "Every month"), 15588); a.equal(L.perYear(690, "Every week"), 35880); a.equal(L.perYear(9000, "Every 2 years"), 4500);
let d = "2027-01-31", seen = []; for (let n = 0; n < 3; n++) seen.push(d = L.nextDate(d, "Every month", 31));
a.deepEqual(seen, ["2027-02-28", "2027-03-31", "2027-04-30"]); a.equal(L.nextDate("2028-02-29", "Every year"), "2029-02-28"); a.equal(L.nextDate("2026-12-28", "Every week"), "2027-01-04");
console.log("fine");
"""


class Files(unittest.TestCase):
    @unittest.skipUnless(NODE, "no Node here")
    def test_sums_dates_study_plan_and_backup(self):
        done = subprocess.run([NODE, "-e", LOGIC, str(ROOT / "app_logic.js")], capture_output=True, text=True, timeout=30)
        self.assertEqual(done.stdout.strip(), "fine", done.stderr[-600:])

    def test_every_app_is_one_closed_file(self):
        for key in shop.ORDER:
            for small in (False, True):
                text = app_kit.make(key, small)
                with self.subTest(key, small=small):
                    self.assertIn("default-src 'none'", text)
                    self.assertNotIn("connect-src", text)
                    self.assertIsNone(re.search(r"https?://|\bfetch\(|XMLHttpRequest|sendBeacon|WebSocket|\beval\(", text))
                    self.assertLess(len(text.encode()), 120_000)
                    self.assertIsNone(sell_ready.check_money_text(text))
                    self.assertEqual("noindex" in text, small)
                    spec = json.loads(re.search(r"window\.SPEC=(\{.*\});\n", text).group(1))
                    self.assertEqual("limits" in spec, small)

    def test_the_shop_steps_treat_it_as_an_app(self):
        import format_registry
        import store_kits
        for key in shop.ORDER:
            name = shop.file_name(key) + ".html"
            steps = " ".join(store_kits.gumroad_how_to_use([{"name": name, "ext": ".html", "where": "zip"}]))
            self.assertIn("it is the app", steps)
            self.assertNotIn("email", steps)
            self.assertEqual(format_registry.classify(shop.title(key)), "offline_app")
        self.assertIn("email", " ".join(store_kits.gumroad_how_to_use([{"name": "email-signature.html", "ext": ".html", "where": "zip"}])))

    def test_specs_name_only_fields_and_lists_that_exist(self):
        for key, spec in shop.APPS.items():
            lists = {one["key"]: {f["k"]: f for f in one["fields"]} for one in spec["lists"]}
            with self.subTest(key):
                self.assertTrue(set(spec["limits"]) <= set(lists))
                for page in spec["pages"]:
                    self.assertIn(page.get("list") or next(iter(lists)), lists)
                    for rule in page.get("rules", []):
                        self.assertTrue({rule["date"], *rule["lines"]} <= set(lists[rule["list"]]))
                    for name in ("date", "by", "group", "pick", "cols"):
                        named = page.get(name) or []
                        for one in [named] if isinstance(named, str) else named:
                            self.assertIn(one["sum"] if isinstance(one, dict) else one, {*lists[page["list"]], "count"})
                for fields in lists.values():
                    for field in fields.values():
                        self.assertIn(field.get("list") or next(iter(lists)), lists)
                for name, rows in spec["example"]["lists"].items():
                    for row in rows:
                        self.assertTrue(set(row) - {"id"} <= set(lists[name]), (name, row))
                        for k, value in row.items():
                            options = lists[name].get(k, {}).get("options")
                            self.assertTrue(not options or value in options + [""], (name, k, value))


class Pack(unittest.TestCase):
    def test_every_draft_is_complete_and_keeps_its_true_words(self):
        for key in shop.ORDER:
            text, topic = shop.draft(key), f"[Offline App Agent] {shop.title(key)}"
            with self.subTest(key):
                self.assertEqual(draft_writer.completeness_reasons(text, topic, set()) + draft_quality.validate(text) + draft_titles.validate(text), [])
                self.assertEqual(draft_writer.plan_format(topic, text), shop.FORMAT)
                self.assertEqual(shop.app_for(shop.title(key)), key)
                self.assertLessEqual(max(map(len, shop.PACKS[key]["tags"])), 20)
                spec, why = pb.fallback_spec(pb.niche_for_draft("Draft: " + topic, text), text)
                self.assertIsNone(why)
                self.assertEqual((spec["app"], spec["listing"]["description"]), (key, shop.description(key)))
                for number in (1, 2, 3):
                    self.assertTrue(shop.shot(key, number).is_file())

    def test_buttons_named_in_the_guide_are_in_the_app(self):
        script = (ROOT / "app_kit.js").read_text(encoding="utf-8")
        for name in ("Show me an example", "Take the example away", "Save a backup", "Open a backup file", "Undo", "My details", "Print or save as PDF", "Open a bank file", "Choose groups",
                     "Backup and settings", "No day yet"):
            self.assertIn(f'"{name}"', script)
        for key in shop.ORDER:
            told, names = " ".join(builder.FIRST[key]), {p["title"] for p in shop.APPS[key]["pages"]} | {"Backup and settings"}
            for name in re.findall(r"\bOpen ([A-Z][a-z]+(?: [a-zI][a-z]*)*?)(?= and |,|\.| every)", told):
                self.assertTrue(any(n.startswith(name) or name.startswith(n) for n in names), (key, name))

    def test_one_pack_from_draft_to_upload(self):
        with tempfile.TemporaryDirectory() as out:
            text, topic = shop.draft("week-board"), "[Offline App Agent] " + shop.title("week-board")
            spec, _why = pb.fallback_spec(pb.niche_for_draft("Draft: " + topic, text), text)
            folder = pb.build_product(spec, 901, out)
            report = truth_check.check(os.path.join(out, folder))
            self.assertEqual((report["verdict"], report["problems"]), ("ready", []))
            names = sorted(os.listdir(os.path.join(out, folder)))
            self.assertIn(shop.file_name("week-board") + ".html", names)
            for name in names:
                if name.endswith(".pdf"):
                    self.assertEqual(pdf_print_check.check(os.path.join(out, folder, name)), [], name)
            self.assertIn(shop.description("week-board"), Path(out, folder, "listing.md").read_text(encoding="utf-8"))      # no number was changed on the way
            pack = pipeline.prepare_upload(folder, out)
            self.assertEqual(sell_ready.evaluate_pack(pack)["status"], "SELLABLE")
            import zipfile
            with zipfile.ZipFile(os.path.join(pack, "product.zip")) as archive:
                self.assertIn(shop.file_name("week-board") + ".html", archive.namelist())


class Desk(unittest.TestCase):
    def test_off_by_default_then_one_app_a_day_and_short_owner_text(self):
        with tempfile.TemporaryDirectory() as temp, mock.patch.object(pipeline, "_allowed", return_value=True), \
                mock.patch("supply.room_today", return_value=3), mock.patch.object(pb, "PRODUCTS_DIR", temp):
            db, start = os.path.join(temp, "robot.db"), dt.datetime(2026, 12, 26, 6, tzinfo=dt.timezone.utc)
            self.assertIsNone(app_desk.run(db, start))
            texts = [tg_apps.handle("/apps", {"db_path": db})["text"], tg_apps.handle("/apps on", {"db_path": db})["text"]]
            ids = []
            for n in range(len(shop.ORDER) + 1):
                day = start + dt.timedelta(days=n)
                ids.append(app_desk.run(db, day))
                self.assertIsNone(app_desk.run(db, day))
                if n == 0:
                    self.assertIn(shop.title(shop.ORDER[0]), app_desk.evening_line(db, day))
                    texts.append(tg_apps.handle("/apps", {"db_path": db})["text"])
            self.assertIsNone(ids.pop())
            rows = [guardrails.get_approval(i, db) for i in ids]
            self.assertEqual([(r["status"], shop.app_for(r["title"])) for r in rows], [("pending", k) for k in shop.ORDER])
            app_desk.mark_reported(db)
            self.assertEqual(app_desk.evening_line(db, start + dt.timedelta(days=30)), "")
            texts.append(tg_apps.handle("/apps off", {"db_path": db})["text"])
            self.assertIsNone(app_desk.run(db, start + dt.timedelta(days=40)))
            for text in texts:
                self.assertLessEqual(len(text.splitlines()), 5)
                self.assertEqual([i for i, l in enumerate(text.splitlines()) if l.startswith("Next:")], [len(text.splitlines()) - 1])
            self.assertIsNone(tg_apps.handle("/applause", {"db_path": db}))

    def test_year_planners_can_be_turned_on_and_off_by_the_owner(self):
        import planner_2027_shop as year
        with tempfile.TemporaryDirectory() as temp, mock.patch.object(pipeline, "_allowed", return_value=True), \
                mock.patch("supply.room_today", return_value=3), mock.patch.object(pb, "PRODUCTS_DIR", temp):
            db, start = os.path.join(temp, "robot.db"), dt.datetime(2026, 12, 26, 6, tzinfo=dt.timezone.utc)
            say = lambda text: tg_planners.handle(text, {"db_path": db})["text"]
            texts = [say("/yearplanners")]
            self.assertIn("OFF", texts[0])
            self.assertIsNone(app_desk.run(db, start))
            texts.append(say("/yearplanners on"))
            ids = [app_desk.run(db, start + dt.timedelta(days=n)) for n in range(3)]
            self.assertIsNone(app_desk.run(db, start + dt.timedelta(days=2)))
            rows = [guardrails.get_approval(i, db) for i in ids]
            self.assertEqual([(r["status"], r["title"].split("] ")[1]) for r in rows], [("pending", year.title(k)) for k in year.ORDER[:3]])
            texts += [say("year planners"), say("/yearplanners off")]
            self.assertIn("Drafts: 3", texts[2])
            self.assertIsNone(app_desk.run(db, start + dt.timedelta(days=3)))
            for text in texts:
                self.assertLessEqual(len(text.splitlines()), 5)
                self.assertEqual([i for i, l in enumerate(text.splitlines()) if l.startswith("Next:")], [len(text.splitlines()) - 1])
            self.assertIsNone(tg_planners.handle("/yearplannersx", {"db_path": db}))


if __name__ == "__main__":
    unittest.main()
