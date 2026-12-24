"""V3-B: a pack becomes an upload folder for another shop, and the checker reads the finished folder again."""
import io
import json
import re
import shutil
import tempfile
import unittest
import zipfile
from pathlib import Path

import kdp_pdf
import shelf_export as se
import shelf_export_words as words


def small_pack(root, licence=True, nested=True):
    """A planner pack with 26 real pages: Brain Dump, One Task Focus, Session Log, a filled example, then plain pages."""
    pages = []
    for title in ["Focus Sheets Planner", "Contents", "Brain Dump", "One Task Focus", "Session Log", "Day plan: filled example"] + [f"Week plan: page {n}" for n in range(1, 21)]:
        c = kdp_pdf.Canvas(612, 792)
        c.text(60, 700, title, 24, True)
        for n in range(20):
            c.line(60, 640 - n * 28, 550, 640 - n * 28)
        pages.append(c)
    pack = Path(root) / "3-adults-focus-sheets-planner"
    pack.mkdir()
    kdp_pdf.write(pack / "x.pdf", pages)
    with zipfile.ZipFile(pack / "product.zip", "w") as z:
        z.write(pack / "x.pdf", "adults-focus-sheets-planner-Letter.pdf")
        z.writestr("START-HERE.txt", "Open the PDF.")
        z.writestr("README.md", "# Adults Focus Sheets Planner\n")
        if licence:
            z.writestr("LICENSE.txt", "Personal use only.")
        if nested:
            inner = io.BytesIO()
            with zipfile.ZipFile(inner, "w") as y:
                y.writestr("more/notes.txt", "notes")
            z.writestr("extra.zip", inner.getvalue())
    (pack / "x.pdf").unlink()
    (pack / "listing.txt").write_text("Title: Adults Focus Sheets Planner - PDF\n\nDescription:\nFocus sheets for adults.\n", encoding="utf-8")
    return pack


class Shelf(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.pack = small_pack(cls.temp.name)
        cls.made = {place: se.make(cls.pack, place, Path(cls.temp.name) / place) for place in ("itch", "creative_fabrica")}

    def copy(self, place="itch"):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        return Path(shutil.copytree(self.made[place], Path(temp.name) / "f"))

    def test_folder_is_complete(self):
        for place, folder in self.made.items():
            self.assertEqual(se.check_folder(folder), [], place)
            data = json.loads((folder / "fields.json").read_text(encoding="utf-8"))
            self.assertGreaterEqual(len(data["pictures"]), 4)
            page = (folder / "UPLOAD.html").read_text(encoding="utf-8")
            places = [page.index(f"</span>{r[0].replace('&', '&amp;')}</h2>") for r in data["rows"]]
            self.assertEqual(places, sorted(places))              # the order of the form

    def test_shop_rules_change_the_download(self):
        with zipfile.ZipFile(next((self.made["itch"] / "files").iterdir())) as z:
            self.assertIn("LICENSE.txt", z.namelist())
            self.assertIn("extra.zip", z.namelist())
        with zipfile.ZipFile(next((self.made["creative_fabrica"] / "files").iterdir())) as z:
            self.assertNotIn("LICENSE.txt", z.namelist())
            self.assertIn("extra/more/notes.txt", z.namelist())
            self.assertFalse([n for n in z.namelist() if n.endswith(".zip")])

    def test_checker_sees_faults(self):
        from PIL import Image
        cases = {"price": ("text", lambda t: t + " Only $5."), "our shop": ("text", lambda t: t + " See gumroad."), "says 99 pages": ("text", lambda t: t.replace("26 pages", "99 pages")),
                 "no page or tab": ("text", lambda t: t + " Use the Moon Phase page."), "AI is missing": ("text", lambda t: t.replace(se.AI_LINE, "")), "doubles": ("tags", lambda t: [t[0], t[0], t[1]])}
        for expected, (field, change) in cases.items():
            folder = self.copy()
            data = json.loads((folder / "fields.json").read_text(encoding="utf-8"))
            data[field] = change(data[field])
            (folder / "fields.json").write_text(json.dumps(data), encoding="utf-8")
            self.assertIn(expected, " ".join(se.check_folder(folder)))
        folder = self.copy()
        Image.new("RGB", (600, 500)).save(folder / "pictures" / "01-cover.png")
        self.assertIn("01-cover.png is (600, 500)", se.check_folder(folder))
        next((folder / "files").iterdir()).unlink()
        self.assertIn("the download is missing", se.check_folder(folder))

    def test_every_written_page_keeps_the_rules(self):
        self.assertGreaterEqual(len(words.PACKS), 36)
        for part in (0, 1, 2):
            self.assertEqual(len({r[part] for r in words.PACKS}), len(words.PACKS))
        for key, title, line, text, tags, colour in words.PACKS:
            for pattern, label in se.FORBIDDEN:
                self.assertIsNone(re.search(pattern, " ".join((title, line, text) + tags), re.I), (key, label))
            self.assertLessEqual(len(title), 60)
            self.assertLessEqual(len(line), 110)
            self.assertTrue(3 <= len(tags) <= 6 and all(len(t) <= 19 for t in tags), key)
            r, g, b = se._rgb(colour)
            self.assertLess(0.299 * r + 0.587 * g + 0.114 * b, 125, f"{key}: white words need a dark ground")

    def test_money_topics_stay_away_from_payhip(self):
        self.assertIn("debt", se.PLACES["payhip"]["not"])
        for place in se.PLACES.values():
            self.assertTrue(place["rules"].startswith("https://"))
            self.assertFalse(set(place["first"]) - {r[0] for r in words.PACKS})


if __name__ == "__main__":
    unittest.main()
