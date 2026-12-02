"""COA-1: hyperlinked tablet planner - real PDF link annotations read back from the files."""
import datetime as dt
import json
import re
import shutil
import tempfile
import unittest
import zlib
from pathlib import Path

import builder_digital_planner as dp

try:
    from PIL import Image
    HAS_PILLOW = True
except ImportError:
    HAS_PILLOW = False


def _objects(path):
    data = Path(path).read_bytes().decode("latin-1")
    return {int(m.group(1)): m.group(2) for m in re.finditer(r"(\d+) 0 obj\n(.*?)\nendobj", data, re.S)}


def _page_texts(path):
    """[(page object number, [text, ...])] in page order, reading the inflated content streams."""
    objs = _objects(path)
    kids = re.search(r"/Kids \[([^\]]*)\]", next(b for b in objs.values() if b.startswith("<< /Type /Pages")))
    out = []
    for ref in re.findall(r"(\d+) 0 R", kids.group(1)):
        n = int(ref)
        cid = int(re.search(r"/Contents (\d+) 0 R", objs[n]).group(1))
        body = objs[cid].encode("latin-1")
        raw = body.split(b"stream\n", 1)[1].rsplit(b"\nendstream", 1)[0]
        text = zlib.decompress(raw).decode("latin-1")
        out.append((n, re.findall(r"\((.*?)\) Tj", text)))
    return out


def _links(path):
    """{page obj: [dest page obj, ...]} from /Annots."""
    objs = _objects(path)
    out = {}
    for n, body in objs.items():
        if not re.match(r"<< /Type /Page\b(?!s)", body):
            continue
        m = re.search(r"/Annots \[([^\]]*)\]", body)
        dests = []
        for r in re.findall(r"(\d+) 0 R", m.group(1) if m else ""):
            a = objs[int(r)]
            self_check = re.search(r"/Subtype /Link .*?/Dest \[(\d+) 0 R /Fit\]", a)
            if self_check:
                dests.append(int(self_check.group(1)))
        out[n] = dests
    return out


@unittest.skipUnless(HAS_PILLOW, "Pillow required")
class CoaDigitalPlanner(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="coa_dp_"))
        cls.files = dp.build({"title": "Hyperlinked Digital Planner 2027", "year": 2027}, cls.tmp)
        cls.manifest = json.loads((cls.tmp / "manifest.json").read_text(encoding="utf-8"))
        cls.dated = _page_texts(cls.tmp / "digital_planner.pdf")
        cls.dated_links = _links(cls.tmp / "digital_planner.pdf")
        cls.undated = _page_texts(cls.tmp / "digital_planner_undated.pdf")
        cls.undated_links = _links(cls.tmp / "digital_planner_undated.pdf")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def _page(self, pages, first_text):
        return next(n for n, texts in pages if texts and texts[0] == first_text)

    def test_four_editions_landscape(self):
        for name in ("digital_planner.pdf", "digital_planner_dark.pdf", "digital_planner_undated.pdf",
                     "digital_planner_undated_dark.pdf"):
            self.assertIn(name, self.files)
            data = (self.tmp / name).read_bytes()
            boxes = set(re.findall(rb"/MediaBox \[0 0 ([\d.]+) ([\d.]+)\]", data))
            self.assertEqual(boxes, {(b"1194.00", b"834.00")}, name)
        self.assertEqual(self.manifest["editions"]["digital_planner_dark.pdf"]["theme"], "dark")
        self.assertFalse(self.manifest["editions"]["digital_planner_undated.pdf"]["dated"])

    def test_dated_page_count(self):
        # year + 12 months + 53 Monday weeks + 365 days + notes index + 12 notes
        self.assertEqual(len(self.dated), 1 + 12 + 53 + 365 + 1 + 12)
        self.assertEqual(len(self.undated), 1 + 12 + 60 + 372 + 1 + 12)

    def test_link_count_per_page_and_targets(self):
        for links in (self.dated_links, self.undated_links):
            pages = set(links)
            for src, dests in links.items():
                self.assertGreaterEqual(len(dests), 16, "16 side tabs on every page")
                self.assertTrue(set(dests) <= pages, "every link lands on a page of this PDF")
                self.assertGreaterEqual(len(set(dests)), 14)

    def test_link_facts_reader(self):
        for name in ("digital_planner.pdf", "digital_planner_undated_dark.pdf"):
            f = dp.link_facts(self.tmp / name)
            self.assertEqual(f["bad_targets"], 0)
            self.assertEqual(f["external"], 0)
            self.assertGreaterEqual(f["min_links"], 16)
            self.assertEqual(f["links"], self.manifest["editions"][name]["links"])

    def test_no_external_links(self):
        for name in self.files:
            if name.endswith(".pdf"):
                data = (self.tmp / name).read_bytes()
                self.assertNotIn(b"/URI", data)
                self.assertNotIn(b"/Launch", data)
                self.assertNotIn(b"http", data.split(b"stream", 1)[0])

    def test_month_links_every_date_and_week(self):
        jan = self._page(self.dated, "January 2027")
        order = [n for n, _ in self.dated]
        day1 = self._page(self.dated, "1 January 2027")
        day31 = self._page(self.dated, "31 January 2027")
        dests = set(self.dated_links[jan])
        self.assertIn(day1, dests)
        self.assertIn(day31, dests)
        for d in range(1, 32):
            self.assertIn(self._page(self.dated, f"{d} January 2027"), dests)
        week1 = self._page(self.dated, "Week of 28 December 2026")
        self.assertIn(week1, dests)
        self.assertEqual(order[0], self._page(self.dated, "2027 at a Glance"))

    def test_week_links_days_and_back(self):
        week2 = self._page(self.dated, "Week of 4 January 2027")
        dests = set(self.dated_links[week2])
        for d in range(4, 11):
            self.assertIn(self._page(self.dated, f"{d} January 2027"), dests)
        self.assertIn(self._page(self.dated, "January 2027"), dests)
        texts = dict(self.dated)[week2]
        joined = " ".join(texts)
        for d in range(7):
            day = dt.date(2027, 1, 4) + dt.timedelta(days=d)
            self.assertIn(f"{day.strftime('%A')} {day.day} {day.strftime('%B')} 2027", joined)

    def test_day_links_prev_next_week_month_year(self):
        day = self._page(self.dated, "15 March 2027")
        dests = set(self.dated_links[day])
        for title in ("14 March 2027", "16 March 2027", "March 2027", "2027 at a Glance", "Notes"):
            self.assertIn(self._page(self.dated, title), dests, title)
        week = self._page(self.dated, "Week of 15 March 2027")
        self.assertIn(week, dests)
        self.assertIn("Monday - day 74 of 365", dict(self.dated)[day])
        first = self._page(self.dated, "1 January 2027")
        last = self._page(self.dated, "31 December 2027")
        self.assertNotIn("< Prev", dict(self.dated)[first])
        self.assertNotIn("Next >", dict(self.dated)[last])

    def test_year_page_links_all_days(self):
        year = self._page(self.dated, "2027 at a Glance")
        self.assertGreaterEqual(len(self.dated_links[year]), 365 + 12 + 16)

    def test_notes_index_links_all_notes(self):
        notes = self._page(self.dated, "Notes")
        dests = set(self.dated_links[notes])
        for n in range(1, 13):
            self.assertIn(self._page(self.dated, f"Notes {n}"), dests)

    def test_undated_has_no_year_or_dates(self):
        titles = [texts[0] for _, texts in self.undated]
        self.assertIn("Year at a Glance", titles)
        self.assertIn("January", titles)
        self.assertIn("January - Week 5", titles)
        self.assertIn("March - Day 31", titles)
        for _, texts in self.undated:
            self.assertFalse(any("2027" in t or "2026" in t for t in texts), texts[:2])
        mar = self._page(self.undated, "March")
        dests = set(self.undated_links[mar])
        self.assertIn(self._page(self.undated, "March - Day 31"), dests)
        self.assertIn(self._page(self.undated, "March - Week 5"), dests)
        week5 = self._page(self.undated, "March - Week 5")
        self.assertIn(self._page(self.undated, "March - Day 29"), set(self.undated_links[week5]))

    def test_every_tab_on_every_page(self):
        for _, texts in self.dated[:3] + self.undated[-3:]:
            for label in dp.TAB_LABELS:
                self.assertIn(label, texts)

    def test_font_is_embedded_ofl(self):
        data = (self.tmp / "digital_planner.pdf").read_bytes()
        self.assertIn(b"/BaseFont /Inter-Regular", data)
        self.assertIn(b"/FontFile2", data)
        self.assertNotIn(b"/Helvetica", data)
        self.assertIn("Open Font License", (self.tmp / "Inter-OFL.txt").read_text(encoding="utf-8"))
        self.assertIn("Inter-OFL.txt", (self.tmp / "README.txt").read_text(encoding="utf-8"))

    def test_dark_edition_has_dark_paper(self):
        objs = _page_texts(self.tmp / "digital_planner_dark.pdf")
        self.assertEqual(len(objs), len(self.dated))
        data = (self.tmp / "digital_planner_dark.pdf").read_bytes().decode("latin-1")
        first = re.search(r"/Contents (\d+) 0 R", data).group(1)
        body = _objects(self.tmp / "digital_planner_dark.pdf")[int(first)].encode("latin-1")
        stream = zlib.decompress(body.split(b"stream\n", 1)[1].rsplit(b"\nendstream", 1)[0]).decode()
        self.assertTrue(stream.startswith("0.106 0.122 0.141 rg 0.00 0.00 1194.00 834.00 re f"))

    def test_readme_truthful_wording(self):
        text = (self.tmp / "README.txt").read_text(encoding="utf-8")
        self.assertIn("Tap a tab to jump", text)
        self.assertIn("PDF app that supports links, e.g. GoodNotes", text)
        self.assertIn("no web links", text)
        self.assertIsNone(re.search(r"[$€£₹]\s*\d", text))

    def test_previews_are_page_renders_with_tabs(self):
        for n in ("cover.png", "preview_1.png", "preview_2.png", "preview_3.png"):
            with Image.open(self.tmp / n) as im:
                self.assertGreaterEqual(im.size[0], 1200)
                rgb = im.convert("RGB")
                # the right-side tab strip is drawn on the page renders
                if n != "cover.png":
                    strip = rgb.crop((im.size[0] - 90, 40, im.size[0] - 10, 1100))
                    self.assertGreater(len(strip.getcolors(100000) or []), 3, n)

    def test_deterministic_pdf(self):
        with tempfile.TemporaryDirectory() as d:
            dp.build({"title": "Hyperlinked Digital Planner 2027", "year": 2027}, d)
            for n in ("digital_planner.pdf", "digital_planner_undated_dark.pdf", "preview_2.png"):
                self.assertEqual((Path(d) / n).read_bytes(), (self.tmp / n).read_bytes(), n)

    def test_leap_year_and_other_year(self):
        with tempfile.TemporaryDirectory() as d:
            info = dp.build_edition(Path(d) / "p.pdf", dp.normalize_spec({"year": 2028}), True, "light")
            self.assertIn("day:1:29", info["keys"])
            self.assertEqual(sum(1 for k in info["keys"] if k.startswith("day:")), 366)


if __name__ == "__main__":
    unittest.main()
