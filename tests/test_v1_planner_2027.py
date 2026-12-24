"""V1-B, C, D: the year planner. Real dates, every link followed, four papers, three looks, eight different editions."""
import calendar
from datetime import date, timedelta
import os
from pathlib import Path
import re
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import pdf_design
import planner_2027 as p
from planner_2027_editions import EDITIONS, ORDER
import product_builder
import truth_check


def read(path):
    """[(texts of the page, [(rect, target page index)])] of a finished file."""
    data = Path(path).read_bytes().decode("latin-1")
    objs = {int(n): body for n, body in re.findall(r"(?m)^(\d+) 0 obj\n(.*?)\nendobj", data, re.S)}
    order = [int(n) for n in re.findall(r"(\d+) 0 R", re.search(r"/Kids \[([^\]]*)\]", objs[2])[1])]
    place = {n: i for i, n in enumerate(order)}
    texts = truth_check._parse_pdf_pages(data)
    out = []
    for i, n in enumerate(order):
        refs = re.search(r"/Annots \[([^\]]*)\]", objs[n])
        links = []
        for ref in re.findall(r"(\d+) 0 R", refs[1] if refs else ""):
            body = objs[int(ref)]
            rect = [float(v) for v in re.search(r"/Rect \[([^\]]*)\]", body)[1].split()]
            links.append((rect, place[int(re.search(r"/Dest \[(\d+) 0 R", body)[1])]))
        out.append((texts[i], links))
    return out


class Dates(unittest.TestCase):
    def test_weeks_and_numbers(self):
        first, last = p.span(2027)
        self.assertEqual((len(p.weeks(first, last, 0)), len(p.weeks(first, last, 6))), (53, 53))
        self.assertEqual(p.week_number(date(2026, 12, 28), 0, first), 53)
        self.assertEqual(p.week_number(date(2027, 1, 4), 0, first), 1)
        self.assertEqual(p.week_number(date(2026, 12, 27), 6, first), 1)
        self.assertEqual(p.month_list(2027, 8)[-1], (2028, 7))

    def test_every_day_once_and_in_order(self):
        for first_weekday in (0, 6):
            year = p.Year("everyday", "A4", first_weekday)
            days = [i.key[1:] for i in year.items if i.key.startswith("d")]
            self.assertEqual(days, [(date(2027, 1, 1) + timedelta(n)).isoformat() for n in range(365)])
            for item in year.items:
                if item.key.startswith("w"):              # a week stands before its first day of the year
                    start = date.fromisoformat(item.key[1:])
                    self.assertEqual(start.weekday(), first_weekday)
                    self.assertEqual(year.at[f"d{max(start, date(2027, 1, 1))}"], year.at[item.key] + 1)
            self.assertEqual(len(year.keys), len(set(year.keys)))


class Files(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.made = {}
        for name, args in {"a4": ("everyday", "A4", 0), "a5": ("teacher", "A5", 6), "light": ("student", "Letter", 6, None, False)}.items():
            path = os.path.join(cls.temp.name, f"{name}.pdf")
            year = p.Year(*args)
            cls.made[name] = (year, year.build(path), path, read(path))

    def test_every_link_goes_where_it_says(self):
        for name, (year, facts, _path, pages) in self.made.items():
            with self.subTest(name):
                self.assertEqual(len(pages), len(year.items))
                self.assertEqual(sum(len(links) for _t, links in pages), facts["links"])
                titles = [" ".join(t for f, s, _x, _y, t in page["items"] if f == "F2" and s >= 13)[:60] for page, _l in pages]
                for number, (page, links) in enumerate(pages):
                    if number:
                        self.assertGreaterEqual(len(links), 14, year.keys[number])
                    for (x0, y0, x1, y1), target in links:
                        inside = [t for _f, _s, x, y, t in page["items"] if x0 - 1 <= x <= x1 and y0 - 1 <= y <= y1]
                        words = " ".join(inside)
                        goal = year.items[target]
                        if x0 > year.book.w - p.HOLE - p.TAB_W - 3:       # a tab
                            wanted = {"All": "index", "2027": "year"}.get(words) or next(f"m{y}-{m}" for y, m in year.months if p.SHORT[m - 1] == words)
                            self.assertEqual(goal.key, wanted)
                        elif goal.key.startswith("d") and year.items[number].key.startswith("m"):
                            self.assertEqual(words, str(date.fromisoformat(goal.key[1:]).day))
                        elif year.items[number].key == "index" and words:
                            self.assertIn(str(target + 1), words)
                            self.assertIn(goal.title[:12], titles[target])

    def test_one_tap_down_and_back(self):
        year, _facts, _path, pages = self.made["a4"]
        reach = lambda key: {year.keys[t] for _r, t in pages[year.at[key] - 1][1]}
        self.assertLessEqual({f"d{date(2027, 1, 1) + timedelta(n)}" for n in range(365)}, reach("year"))
        for day in (date(2027, 1, 1), date(2027, 2, 28), date(2027, 7, 4), date(2027, 12, 31)):
            self.assertLessEqual({"year", f"m2027-{day.month}", f"w{year.week_of(day)}"}, reach(f"d{day}"))
            self.assertIn(f"d{day}", reach(f"m2027-{day.month}"))
            self.assertIn(f"d{day}", reach(f"w{year.week_of(day)}"))

    def test_the_calendar_is_right(self):
        for name, (year, _facts, _path, pages) in self.made.items():
            for item, (page, _links) in zip(year.items, pages):
                if item.key.startswith("m2027"):
                    y, m = 2027, int(item.key.split("-")[1])
                    cells = [(x, yy, int(t)) for f, s, x, yy, t in page["items"] if f == "F2" and s == 9 and t.isdigit()]
                    self.assertEqual([n for _x, _y, n in cells], list(range(1, calendar.monthrange(y, m)[1] + 1)), (name, item.key))
                    heads = {t: x for _f, _s, x, _y, t in page["items"] if t in calendar.day_abbr}
                    order = sorted(heads, key=heads.get)
                    self.assertEqual(order[0], "Mon" if year.fw == 0 else "Sun")
                    columns = sorted({round(x) for x, _y, _n in cells})
                    for x, _yy, n in cells:
                        self.assertEqual(order[columns.index(round(x))], calendar.day_abbr[date(y, m, n).weekday()])
                if item.key.startswith("d"):
                    self.assertIn(p.DAY_NAMES[date.fromisoformat(item.key[1:]).weekday()], " ".join(t for *_r, t in page["items"]))

    def test_no_page_is_empty_and_no_text_is_cut(self):
        for name, (year, facts, path, pages) in self.made.items():
            self.assertLess(facts["bytes"], p.MAX_BYTES)
            width, height = pdf_design.PAGE_SIZES[year.size]
            for item, (page, _links) in zip(year.items, pages):
                self.assertGreater(page["drawn"], 8, (name, item.key))
                self.assertLess(page["low"], height / 2, (name, item.key))
                for font, size, x, y, text in page["items"]:
                    if "Pocket week" not in item.title:                         # its text is turned, x is not the paper's x
                        self.assertGreaterEqual(x, 35.5, (name, item.key, text))
                    self.assertLessEqual(x + pdf_design.text_width(text, size, font == "F2"), width - 35.5, (name, item.key, text))
                    self.assertGreaterEqual(size, 7, text)
                    self.assertTrue(36 <= y <= height - 36, (name, item.key, text))
        self.assertEqual(sum(i.key.startswith("d") for i in self.made["light"][0].items), 0)

    def test_dates_are_proof_for_the_shop_check(self):
        folder = Path(self.temp.name) / "pack"
        folder.mkdir()
        (folder / "x-A4.pdf").write_bytes(Path(self.made["a4"][2]).read_bytes())
        daily, weekly = truth_check._dated_evidence(truth_check.facts(str(folder)))
        self.assertEqual((len(daily), len(weekly)), (365, 53))
        self.assertTrue(truth_check._proven("hyperlinks", truth_check.facts(str(folder)))[0])


class Editions(unittest.TestCase):
    def test_every_page_fits_every_paper_and_look(self):
        for name in EDITIONS:
            for size in p.SIZES:
                for look in p.LOOKS if name == "everyday" else ("calm",):
                    year = p.Year(name, size, 0, look, False)
                    book = year.book = p.YearBook(size, year.name, year.ed["theme"], look, year.tab_list())
                    for item in year.items:
                        with self.subTest(name=name, size=size, title=item.title):
                            item.draw[0](*item.draw[1])
                    book.pdf.pages.clear()

    def test_editions_are_really_different(self):
        own = {}
        for name in EDITIONS:
            year = p.Year(name)
            pages = {(i.title, str(i.draw[1][1])) for i in year.items if not i.calendar and i.key not in ("cover", "start", "index")}
            own[name] = pages
            self.assertGreaterEqual(sum(i.key.startswith("own") for i in year.items), 25, name)
            titles = [i.title for i in year.items]
            self.assertEqual(len(titles), len(set(titles)), name)
        for a in own:
            for b in own:
                if a < b:
                    self.assertLessEqual(len(own[a] & own[b]) / min(len(own[a]), len(own[b])), .5, (a, b))

    def test_no_line_looks_cut_to_the_shop_check(self):
        """ "the 5th" at some lengths reads as a broken word there and stops the whole pack (seen in two planners)."""
        import truth_check

        def walk(x):
            if isinstance(x, str):
                yield x
            elif isinstance(x, (dict, list, tuple)):
                for y in (x.values() if isinstance(x, dict) else x):
                    yield from walk(y)
        bad = [(k, w) for k in EDITIONS for w in walk(EDITIONS[k]) if len(w) in truth_check.CUT_LIMITS and truth_check.looks_cut(w)]
        self.assertEqual(bad, [])

    def test_every_edition_has_its_own_drawings(self):
        import planner_drawn
        self.assertEqual(set(planner_drawn.EXTRA), set(EDITIONS))
        for name, extra in planner_drawn.EXTRA.items():
            pages = EDITIONS[name]["pages"]
            with self.subTest(name):
                self.assertGreaterEqual(len(extra), 2)
                self.assertEqual(pages[1], extra[0])                                    # the shop picture shows own page 2
                self.assertEqual(len({title for _g, title, *_ in pages}), len(pages))
                groups = [group for group, *_ in pages]
                self.assertEqual(groups, sorted(groups, key=list(dict.fromkeys(groups)).index))        # a group stays together

    def test_words(self):
        self.assertEqual(ORDER, [n for n in ORDER if n in EDITIONS])
        for name, ed in EDITIONS.items():
            text = str({k: v for k, v in ed.items() if k != "day"}) + str(ed["day"](date(2027, 3, 1)))
            self.assertIsNone(product_builder._risky_text(text), name)
            self.assertIsNone(re.search(r"(?i)\b(?:adhd|therap\w*|cure|diagnos\w*|guarantee\w*|get hired|goodnotes|notability)\b", text), name)
            self.assertIn("EXAMPLE", ed["example"]["who"])
            self.assertIsNone(re.search(r"[$\u20ac\u00a3\u20b9]\s*\d", text), name)


class NextCalendars(unittest.TestCase):
    def test_school_year_has_its_own_dates(self):
        year = p.Year("teacher", start_month=8)
        self.assertEqual((year.first.isoformat(), year.last.isoformat()), ("2027-08-01", "2028-07-31"))
        self.assertIn("d2028-02-29", year.at)
        self.assertNotIn("d2027-07-31", year.at)
        self.assertEqual(year.name, "2027-28 Teacher Planner")

    def test_undated_planner_has_every_date_and_no_year(self):
        import planner_2027_undated
        with tempfile.TemporaryDirectory() as temp:
            for size in ("A4", "HalfLetter"):
                path = os.path.join(temp, f"{size}.pdf")
                year = planner_2027_undated.Undated("student", size)
                year.build(path)
                self.assertEqual(sum(1 for key in year.keys if key[0] == "d"), 366)
                self.assertEqual(sum(1 for key in year.keys if key[0] == "w"), 53)
                links = truth_check.pdf_link_facts(Path(path).read_bytes())
                self.assertEqual((links["pages"], links["bad"], links["external"]), (len(year.items), 0, 0))
                self.assertGreaterEqual(links["min_links"], 13)
                words = " ".join(str(item[-1]) for page in truth_check._pdf_pages(path) for item in page["items"])
                self.assertNotRegex(words, r"202[78]")


if __name__ == "__main__":
    unittest.main()
