"""T3: the shop pictures of one product — square, cover, five previews and pin art, from its REAL files.

  square  1200x1200  at most 5 words of the real name, a type badge, one real page big, one true fact
  cover   1280x720   the whole product name + a layout by type: a workbook on a plain screen, a fan of pages, two
                     documents, a tablet page, or the members of a bundle
  previews 1280x720  1 best page with 3 call-outs - 2 every tab / page - 3 a filled example (marked EXAMPLE)
                     4 how it works - 5 what you get and what opens it (every text at least 28 px)
One look per shelf: Money, Job search, Small business, Students, Planners, Bundles, Free samples each have their own
colour and shape. A bundle shows its members, a sample has a FREE ribbon.

True only: pages come from the files (cover_sheet, poppler, the .docx text), facts are counted from the files, filled
pages say EXAMPLE. No brand, no money sign, no review, no promise. The same files give the same bytes.
STYLE is the version the owner says yes to (design_review.style_state): change it only when the LOOK changes.
"""
from __future__ import annotations

import csv
import io
import json
import os
import re
import tempfile
import zipfile
from pathlib import Path

import mockups

STYLE = "shelf-1"
COVER, SQUARE, PIN = (1280, 720), (1200, 1200), (1000, 1500)
FILES = {"cover": "cover-premium.png", "thumb": "thumb-premium.png", "pin": "pin-premium.png"}
NAMES = ["1-best.png", "2-inside.png", "3-example.png", "4-how.png", "5-files.png"]
PINS = "pin-layouts.json"
ART = "art-page.png"                 # the best page alone: the pins use it
MAX_BYTES = 500 * 1024
SAFE = 0.06                          # nothing important inside the outer 6 %
WHITE, DARK = (255, 255, 255), (28, 32, 40)

SHELVES = {   # name: (colour, lighter tone for the shape, paper tone for the previews, shape)
    "Money": ((18, 92, 70), (32, 122, 94), (229, 242, 236), "coins"),
    "Job search": ((28, 58, 138), (50, 86, 176), (230, 236, 250), "steps"),
    "Small business": ((150, 62, 16), (184, 90, 36), (252, 238, 226), "awning"),
    "Students": ((88, 48, 158), (118, 78, 190), (240, 233, 251), "dots"),
    "Planners": ((160, 36, 84), (192, 68, 114), (252, 232, 240), "calendar"),
    "Bundles": ((36, 42, 54), (62, 70, 86), (234, 236, 241), "layers"),
    "Free samples": ((255, 206, 64), (255, 224, 128), (255, 246, 218), "rays"),
}
_SHELF_WORDS = [
    ("Job search", r"resume|\bcv\b|cover letter|\bjob\b|interview|career|application tracker"),
    ("Students", r"stud(y|ent)|exam|teacher|lesson|classroom|homework|flashcard|alphabet|school|college|thesis|reading log"),
    ("Small business", r"small business|freelanc|client|invoice|inventory|order|\bcrm\b|email signature|shop owner|etsy|seller|"
                       r"social media|content calendar|business|profit"),
    ("Money", r"budget|debt|saving|sinking|expense|money|financ|bill|subscription|spending|payoff|income"),
]
_TYPE_WORDS = {"printable", "template", "templates", "spreadsheet", "spreadsheets", "pdf", "xlsx", "workbook", "digital",
               "download", "editable", "docx", "pack", "file", "files", "sheet"}
_SPARE = {"the", "a", "an", "your", "my", "our", "simple", "easy", "complete", "ultimate", "online", "everyday", "irregular",
          "undated", "shared", "small", "quick", "personal"}
_LOOSE = {"for", "and", "with", "to", "of", "in", "on", "&", "-", "+", "or", "by", "from"} | {"the", "a", "an", "your"}
_ACRONYMS = {"adhd", "ats", "crm", "pdf", "cv", "diy", "ai", "seo", "hr", "url", "faq", "ged", "toefl", "ielts"}


# ------------------------------------------------------------------ words

def capitals(text):
    """Right capitals: 'spreadsheet Musician gear' -> 'Spreadsheet Musician Gear'; McCoy / ADHD stay as they are."""
    words = str(text).split()
    out = []
    for i, w in enumerate(words):
        low = w.lower()
        if re.sub(r"\W", "", low) in _ACRONYMS:
            out.append(w.upper())
        elif i and low in _LOOSE:
            out.append(low)
        elif w.islower() or (w.isupper() and len(w) > 4):
            out.append("-".join(p[:1].upper() + p[1:].lower() for p in w.split("-")))
        else:
            out.append(w)
    return " ".join(out)


def real_name(name):
    """The whole main name with right capitals (the cover's headline)."""
    import shop_pictures
    text = mockups.no_brands(shop_pictures.main_name(name)) or "Digital Template"
    words = text.split()
    if len(words) > 2 and words[0].islower() and words[0] in _TYPE_WORDS:
        words = words[1:]                                 # "spreadsheet Musician Gear Budget Planner"
    return capitals(" ".join(words))


def short_name(name, limit=5):
    """At most five words of the real name. Words the badge already says (Printable, Spreadsheet ...) and spare words
    leave first; only then the end is shortened. Never ends on 'for' / 'and'."""
    words = real_name(name).replace(" and ", " & ").split()
    count = lambda: sum(w != "&" for w in words)  # noqa: E731
    for spare in (_TYPE_WORDS, _SPARE):
        for i in range(len(words) - 1, -1, -1):
            useful = [w for w in words if w.lower() not in _TYPE_WORDS and w != "&"]
            if words[i].lower() in spare and len(useful) >= 2 and (spare is _TYPE_WORDS or count() > limit):
                words.pop(i)
    while count() > limit:
        words.pop()
    while len(words) > 1 and words[-1].lower() in _LOOSE:
        words.pop()
    while len(words) > 1 and words[0] == "&":
        words.pop(0)
    return " ".join(words)


def shelf(name, bundle=False, sample=False):
    if sample:
        return "Free samples"
    if bundle:
        return "Bundles"
    low = str(name or "").lower()
    return next((s for s, rx in _SHELF_WORDS if re.search(rx, low)), "Planners")


# ------------------------------------------------------------------ the product's real pages

class Shot:
    """One real page / tab. draw(w, h, filled) gives a picture of exactly that size (the top part of a tall page);
    whole(h) gives the complete page."""
    def __init__(self, title, kind, draw, whole=None, wide=False, marks=None, points=0):
        self.title, self.kind, self.draw, self.wide, self.points = title, kind, draw, wide, points
        self.whole = whole or (lambda h: draw(int(h * 1.6), h))
        self.marks = marks or (lambda w, h: [])


def _crop_top(im, w, h, seek=False):
    """The top part of the page. seek: a page with no headings at the top (a wall print, flashcards) starts at its
    content; the page gets a little smaller until no line is cut at the top or at the bottom."""
    from PIL import Image
    page = im
    paper = page.getpixel((3, min(3, page.height - 1)))
    im = page.resize((w, max(1, round(page.height * w / page.width))), Image.LANCZOS)
    x = 0
    if seek and im.height > h * 1.3:
        for scale in (1, 0.88, 0.76, 0.64, 0.52, 0.42):
            pw = round(w * scale)
            small = page.resize((pw, round(page.height * pw / page.width)), Image.LANCZOS)
            ink = small.convert("L").resize((60, max(2, small.height // 10)), Image.BOX).point(lambda v: 1 if v < 225 else 0)
            rows = [sum(ink.crop((0, i, 60, i + 1)).getdata()) for i in range(ink.height)]
            n, low = h // 10, min(rows) + 1
            spots = {i * 10: sum(rows[i:i + n]) for i in range(0, max(1, len(rows) - n))
                     if rows[i] <= low and max(rows[i + n - 2:i + n + 1]) <= low}
            spots = {k: v for k, v in spots.items() if v > sum(rows) * 0.3}
            if spots:
                best = min(k for k in spots if spots[k] >= 0.5 * max(spots.values()))
                im, x = small.crop((0, best, pw, min(small.height, best + h))), (w - pw) // 2
                break
    out = Image.new("RGB", (w, h), paper)
    out.paste(im, (x, 0))
    return out


_FIRST = re.compile(r"(?i)how to|start here|instruction|read ?me|licen[cs]e|full version|thank you|welcome|contents|review notes|"
                    r"set ?up in|about this")
_GOOD = [(r"dashboard", 30), (r"weekly|week 1\b", 14), (r"daily|day 1\b", 14), (r"month|january", 16), (r"tracker|chart|grid|map", 12),
         (r"timetable|schedule|calendar|overview|glance", 14), (r"log|list|plan|cards?", 8), (r"gallery", 10)]


def _pdf_shots(pdf, limit=60):
    """Every page of our PDF with its printed title; the How-to / licence pages get minus points."""
    import truth_check
    from PIL import ImageStat
    pages = truth_check._pdf_pages(pdf)
    shots, seen = [], {}
    for n, page in enumerate(pages[:limit], 1):
        items = [(f, s, x, y, t) for f, s, x, y, t in page["items"] if t.strip()]
        top = max([s for _, s, _, _, _ in items] + [0])
        title = _tidy(" ".join(t for _, s, _, _, t in items if s >= top - 0.5 and top >= 13)[:70])
        heads = [(_tidy(t), x, y) for f, s, x, y, t in items if f == "F2" and 7 <= s < top and 3 <= len(t.strip()) <= 30]
        key = re.sub(r"\W*\d+\W*", " ", title.lower()).strip()
        points = 0
        if n == 1 and len(pages) > 3:
            points -= 25
        if _FIRST.search(title):
            points -= 60
        points += sum(p for rx, p in _GOOD if re.search(rx, title.lower()))
        points -= 9 * seen.get(key, 0)
        seen[key] = seen.get(key, 0) + 1
        shots.append(_pdf_shot(pdf, n, title or f"Page {n}", heads, points, top >= 40))
    for s in sorted(shots, key=lambda s: -s.points)[:8]:       # an almost empty page is never the best one
        small = s.whole(260).convert("L")
        s.points += min(24, ImageStat.Stat(small.point(lambda v: 255 if v < 215 else 0)).mean[0] * 0.9)
    return shots


def _tidy(text):
    return re.sub(r"\s+", " ", mockups.no_brands(mockups.plain(text))).strip()


def _pdf_shot(pdf, n, title, heads, points, big=False):
    """big: a page of very large letters (a wall print, flashcards), shown from where its letters are."""
    def size():
        im = mockups.render_pdf_page(pdf, n, 400)
        return im.width / im.height

    def draw(w, h, filled=False):
        ratio = size()
        return _crop_top(mockups.render_pdf_page(pdf, n, max(h, int(w / ratio))), w, h,
                         big)

    def marks(w, h):
        with open(pdf, "rb") as fh:
            box = re.search(rb"/MediaBox\s*\[\s*0\s+0\s+([\d.]+)\s+([\d.]+)\s*\]", fh.read())
        if not box:
            return []
        scale, page_h = w / float(box.group(1)), float(box.group(2))
        return [(t, x * scale, (page_h - y) * scale) for t, x, y in heads]
    shot = Shot(title, "page", draw, lambda h: mockups.render_pdf_page(pdf, n, h), points=points, marks=marks)
    shot.number, shot.pdf = n, pdf
    return shot


def _sheet_shots(path):
    import cover_sheet
    book = cover_sheet.Workbook(path)
    order = cover_sheet.ranked(book)
    out = []
    for i, tab in enumerate(order):
        keep = {}

        def draw(w, h, filled=True, tab=tab, keep=keep):
            im, keep[w, h] = book.picture(tab, (w, h), filled=filled)
            return im

        def marks(w, h, draw=draw, keep=keep):
            draw(w, h)
            return keep[w, h]
        guide = bool(cover_sheet.GUIDE.match(tab.strip()))
        shot = Shot(_tidy(tab), "tab", draw, wide=True, points=(-60 if guide else 50 - i), marks=marks)
        shot.position = book.tabs.index(tab)
        out.append(shot)
    return book, out


def _doc_shot(title, paragraphs, accent):
    """The document's own words on white paper, as large as the page allows (nothing is cut inside a line)."""
    from PIL import Image, ImageDraw

    def page(h, w=0):
        w, tall = w or int(h / 1.3), h
        for scale in (1.9, 1.7, 1.5, 1.35, 1.2, 1.05, 0.95) if tall >= w else (1.35,):
            im = Image.new("RGB", (w, tall), WHITE)
            d = ImageDraw.Draw(im)
            y, fits, unit = int(w * 0.07), True, w / 770 * scale
            for style, text in paragraphs:
                weight, size, ink, dot = "regular", 17, (52, 58, 66), style == "Bullet"
                if style == "Title":
                    weight, size, ink = "bold", 32, DARK
                elif style.startswith("Heading"):
                    weight, size, ink = "semibold", 21, accent
                    y += int(10 * unit)
                font = mockups.font(weight, max(8, int(size * unit)))
                left = int(w * 0.09) + (int(18 * unit) if dot else 0)
                lines = mockups.wrap(_tidy(text), font, w - left - int(w * 0.09))
                if y + len(lines) * font.size * 1.3 > tall * 0.96:
                    fits = False
                    if scale > 1.35 or tall >= w and scale > 0.95:
                        break
                    lines = lines[:max(0, int((tall * 0.96 - y) / (font.size * 1.3)))]      # whole lines only
                if dot:
                    d.ellipse([left - 14 * unit, y + 8 * unit, left - 8 * unit, y + 14 * unit], fill=accent)
                for line in lines:
                    d.text((left, y), line, font=font, fill=ink)
                    y += int(font.size * 1.3)
                if not fits:
                    break
                if style.startswith("Heading"):
                    d.line([left, y + 2 * unit, w - w * 0.09, y + 2 * unit], fill=accent, width=max(1, int(2 * unit)))
                y += int(9 * unit)
            if fits:
                break
        return im
    return Shot(title, "doc", lambda w, h, filled=False: page(h, w), page, points=20)


def _table_shot(title, rows, accent):
    """A .csv table the buyer imports: its own rows in a plain grid."""
    from PIL import Image, ImageDraw
    cols = max([len(r) for r in rows] + [1])

    def draw(w, h, filled=False):
        im = Image.new("RGB", (w, h), WHITE)
        d = ImageDraw.Draw(im)
        head, font = mockups.font("bold", max(10, w // 34)), mockups.font("regular", max(10, w // 36))
        d.text((w * 0.03, h * 0.04), title, font=mockups.font("bold", max(12, w // 22)), fill=DARK)
        y, rh, cw = h * 0.04 + w / 13, w / 17, (w * 0.94) / cols
        for r, row in enumerate(rows):
            if y + rh > h:
                break
            if r == 0:
                d.rectangle([w * 0.03, y, w * 0.97, y + rh], fill=accent)
            for c, cell in enumerate(row[:cols]):
                words, f = _tidy(cell).split(), head if r == 0 else font
                while words and f.getlength(" ".join(words)) > cw - 14:
                    words.pop()
                d.text((w * 0.03 + c * cw + 8, y + (rh - f.size * 1.2) / 2), " ".join(words), font=f, fill=WHITE if r == 0 else DARK)
            d.line([w * 0.03, y + rh, w * 0.97, y + rh], fill=(220, 224, 229))
            y += rh
        return im
    return Shot(title, "table", draw, wide=True, points=40)


def _md_paragraphs(body):
    return [("Heading1" if l.startswith("#") else "Bullet" if l.lstrip().startswith("- ") else "Normal", l.lstrip("#-* ").strip())
            for l in body.splitlines() if l.strip()]


def read(folder, name="", members=(), sample=False, tmp=None):
    """Everything the pictures need, from the product's own files."""
    import shop_pictures
    folder = Path(folder)
    keep = None
    if tmp is None:
        keep = tempfile.TemporaryDirectory(prefix="chilli-shop-art-")
        tmp = keep.name
    source = shop_pictures.unpacked(folder, Path(tmp) / folder.name)
    if not name:
        name = _own_name(folder, source)
    names = sorted(p.name for p in source.iterdir() if p.is_file())
    inner = [p for p in sorted(source.iterdir()) if p.is_dir() and any(q.is_file() for q in p.iterdir())]
    group = [Path(m) for m in members] or (inner if not any(n.endswith((".pdf", ".xlsx", ".docx")) for n in names) else [])
    product = {"name": name, "title": real_name(name), "short": short_name(name), "keep": keep, "sample": bool(sample),
               "folder": source, "members": [], "facts": {}, "book": None}
    product["shelf"] = shelf(name, bool(group), sample)
    accent = SHELVES[product["shelf"]][0] if not sample else (120, 84, 0)
    if group:
        product["members"] = [read(m, "", (), False, tmp) for m in group]
        product.update(type="bundle", badge="Bundle", shots=[m["shots"][0] for m in product["members"] if m["shots"]],
                       fact=f"{len(group)} products in one download")
        if not product["shots"]:
            raise ValueError("no real pages to show")
        return product
    pick = lambda ext: [n for n in names if n.lower().endswith(ext)]  # noqa: E731
    books = [n for n in pick(".xlsx") if not n.endswith("-letter.xlsx")] or pick(".xlsx")
    pdfs = sorted(pick(".pdf"), key=lambda n: (not n.endswith("-A4.pdf"), "cover" in n, n))
    docs, pages, zips = pick(".docx"), pick(".html"), [n for n in pick(".zip") if "csv-tabs" not in n]
    sizes = [s for s in ("A4", "Letter") if any(n.endswith(f"-{s}.pdf") for n in pdfs)]
    facts = {"files": names, "sizes": sizes, "books": books, "pdfs": pdfs, "docs": docs, "html": pages, "zips": zips}
    shots, kind, badge, fact = [], "", "", ""
    if docs:
        for n in docs:
            what = "Cover letter" if "cover" in n else "Resume" if "resume" in n else _tidy(Path(n).stem.replace("-", " ").title())
            shots.append(_doc_shot(what, mockups._docx_paragraphs(source / n), accent))
        shots.sort(key=lambda s: s.title == "Cover letter")
        for n in books:
            product["book"], tabs = _sheet_shots(source / n)
            shots += [t for t in tabs if t.points > 0]
        kind, badge = "docs", "Word files"
        fact = f"{len(docs)} Word file{'s' * (len(docs) > 1)}" + (" + tracker sheet" if books else "")
    elif books and not sample:
        product["book"], shots = _sheet_shots(source / books[0])
        kind, badge, tabs = "sheet", "Spreadsheet", product["book"].tabs
        extra = "dashboard" if any("dashboard" in t.lower() for t in tabs) else "formulas built in" if product["book"].formulas else ""
        fact = f"{len(tabs)} tabs" + (f" · {extra}" if extra else "")
        facts["formulas"], facts["tabs"] = product["book"].formulas, tabs
    elif pdfs and not zips:
        import truth_check
        import premium_covers
        pdf = str(source / pdfs[0])
        shots = _pdf_shots(pdf)
        with open(pdf, "rb") as fh:
            count = len(truth_check._pdf_pages(pdf)) or len(re.findall(rb"/Type\s*/Page\b", fh.read()))
        facts["pages"] = count
        digital = premium_covers.is_digital(source, {"pdf_path": pdf})
        kind, badge = ("tablet", "Tablet PDF") if digital else ("pages", "Printable PDF")
        paper = " + ".join("US Letter" if s == "Letter" else s for s in sizes)
        fact = f"{count} pages" + (" · linked tabs" if digital else f" · {paper}" if paper else "")
        if pages:
            kind, badge, fact = "pages", "HTML files", f"{len(pages)} HTML files + guide"
        if sample:
            badge, fact = "Free sample", f"{count} pages to try"
    elif zips:
        with zipfile.ZipFile(source / zips[0]) as z:
            inside = sorted(z.namelist())
            for n in inside:
                body = z.read(n).decode("utf-8", "ignore")
                title = Path(n).stem.replace("-", " ").title()
                if n.endswith(".csv"):
                    shots.append(_table_shot(title, list(csv.reader(io.StringIO(body))), accent))
                elif n.endswith(".md"):
                    shots.append(_doc_shot(title, _md_paragraphs(body), accent))
                    shots[-1].points = -20 if _FIRST.search(title) else 20
        tables = sum(n.endswith(".csv") for n in inside)
        kind, badge, fact = "import", "Import files", f"{tables} tables + {len(inside) - tables} pages"
    if not shots:
        raise ValueError("no real pages to show")
    product.update(type=kind, badge=badge, fact=fact, facts=facts, all=list(shots),
                   shots=sorted(shots, key=lambda s: (kind == "docs" and s.kind != "doc", -s.points)))
    return product


def _own_name(folder, source):
    import product_builder
    for place in (folder, source):
        text = Path(place) / "listing.txt"
        if text.is_file():
            m = re.search(r"(?im)^title:\s*(.+)$", text.read_text(encoding="utf-8", errors="replace"))
            if m:
                return m.group(1).strip()
    try:
        return product_builder.spec_from_folder(str(source))["name"]
    except Exception:
        return re.sub(r"^\d+-", "", Path(folder).name).replace("-", " ").title()


# ------------------------------------------------------------------ drawing board

def luminance(color):
    part = [(c / 255 / 12.92) if c / 255 <= 0.03928 else ((c / 255 + 0.055) / 1.055) ** 2.4 for c in color[:3]]
    return 0.2126 * part[0] + 0.7152 * part[1] + 0.0722 * part[2]


def contrast(a, b):
    x, y = sorted((luminance(a), luminance(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


class Board:
    """A canvas that remembers every text: (kind, words, font size, box, contrast) — the tests measure those."""
    def __init__(self, size, color):
        from PIL import Image
        self.im = Image.new("RGBA", size, tuple(color) + (255,))
        self.color, self.texts, self.layout = color, [], []      # layout: the same lines as pin_ready re-measures them

    @property
    def d(self):
        from PIL import ImageDraw
        return ImageDraw.Draw(self.im)

    def text(self, x, y, words, weight, size, ink, bg, kind="text"):
        font = mockups.font(weight, size)
        mockups.draw_text(self.d, (x, y), words, font, ink)
        x0, y0, x1, y1 = font.getbbox(words)
        self.texts.append((kind, words, size, (x + x0, y + y0, x + x1, y + y1), contrast(ink, bg)))
        self.layout.append({"role": {"name": "title", "head": "title"}.get(kind, "note"), "text": words, "lines": [words], "weight": weight,
                            "size": int(size), "x": int(x), "y": int(y), "w": int(x1 - x0) + 2, "align": "left", "line_h": int(size * 1.2),
                            "fill": "#%02x%02x%02x" % tuple(ink[:3]), "bg": "#%02x%02x%02x" % tuple(bg[:3])})
        return font.getlength(words)

    def block(self, x, y, w, words, weight, sizes, lines, ink, bg, kind="text", lead=1.12):
        """Words in at most `lines` lines at the largest size that fits; ValueError instead of a cut word."""
        for size in sizes:
            font = mockups.font(weight, size)
            rows = _balanced(words, font, w, lines)
            if rows and weight == "regular":
                rows = mockups.wrap(words, font, w)
            if rows:
                for row in rows:
                    self.text(x, y, row, weight, size, ink, bg, kind)
                    y += int(size * lead)
                return y
        raise ValueError(f"text does not fit: {words}")

    def pill(self, x, y, words, size, fill, ink, kind="badge", pad=0.55):
        font = mockups.font("bold", size)
        w, h = font.getlength(words) + 2 * pad * size, int(size * 1.55)
        self.d.rounded_rectangle([x, y, x + w, y + h], radius=h // 2, fill=fill)
        self.text(x + pad * size, y + (h - size * 1.21) / 2, words, "bold", size, ink, fill, kind)
        return w, h

    def paste(self, pic, x, y, radius=18, shadow=26, angle=0, edge=(208, 213, 220)):
        import premium_covers as pc
        from PIL import Image, ImageDraw
        pic = pic.convert("RGBA")
        mask = Image.new("L", (pic.width * 2, pic.height * 2), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, mask.width - 1, mask.height - 1], radius=radius * 2, fill=255)
        pic.putalpha(mask.resize(pic.size))
        if edge:
            ImageDraw.Draw(pic).rounded_rectangle([0, 0, pic.width - 1, pic.height - 1], radius=radius, outline=edge + (255,), width=2)
        pc._shadowed(self.im, pic, (x, y), angle, blur=shadow, alpha=0.34, offset=(0, shadow // 2))

    def done(self):
        return self.im.convert("RGB")


def _rows(words, font, w):
    """Lines of whole words; a small word ('for', '&', 'and') always stays with the word after it."""
    parts, glue = [], ""
    for word in str(words).split():
        if word.lower() in _LOOSE and parts is not None:
            glue += word + " "
            continue
        parts.append(glue + word)
        glue = ""
    if glue:
        parts.append(glue.strip())
    rows, cur = [], ""
    for part in parts:
        trial = f"{cur} {part}".strip()
        if cur and font.getlength(trial) > w:
            rows.append(cur)
            cur = part
        else:
            cur = trial
    return rows + [cur], max(font.getlength(p) for p in parts)


def _balanced(words, font, w, lines):
    """The words in the fewest lines that fit, about equally long; None when they do not fit."""
    rows, longest = _rows(words, font, w)
    if len(rows) > lines or longest > w:
        return None
    low, high = longest, w
    while len(rows) > 1 and high - low > 8:
        mid = (low + high) / 2
        if len(_rows(words, font, mid)[0]) <= len(rows):
            high = mid
        else:
            low = mid
    return _rows(words, font, high)[0]


def shape(board, kind, tone, cx, cy, r):
    """The shelf's own large shape behind the page."""
    import math
    from PIL import Image, ImageDraw
    big = Image.new("RGBA", board.im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    fill = tuple(tone) + (255,)
    if kind == "coins":
        for i, k in enumerate((1.0, 0.72, 0.44)):
            d.ellipse([cx - r * k, cy - r * k, cx + r * k, cy + r * k], outline=fill, width=max(6, int(r * 0.09)))
    elif kind == "steps":
        w = r * 2 / 4
        for i in range(4):
            d.rectangle([cx - r + i * w, cy + r - (i + 1) * r * 0.5, cx - r + (i + 1) * w - r * 0.05, cy + r], fill=fill)
    elif kind == "awning":
        w = r * 2 / 5
        for i in range(5):
            if i % 2 == 0:
                d.rectangle([cx - r + i * w, cy - r, cx - r + (i + 1) * w, cy + r * 0.5], fill=fill)
                d.ellipse([cx - r + i * w, cy + r * 0.5 - w / 2, cx - r + (i + 1) * w, cy + r * 0.5 + w / 2], fill=fill)
    elif kind == "dots":
        for i in range(7):
            for j in range(7):
                x, y, q = cx - r + i * r / 3, cy - r + j * r / 3, r * 0.065
                d.ellipse([x - q, y - q, x + q, y + q], fill=fill)
    elif kind == "calendar":
        w = r * 2 / 4
        for i in range(4):
            for j in range(4):
                d.rounded_rectangle([cx - r + i * w, cy - r + j * w, cx - r + (i + 1) * w - r * 0.09, cy - r + (j + 1) * w - r * 0.09],
                                    radius=r * 0.07, fill=fill)
    elif kind == "layers":
        for i in range(4):
            d.rounded_rectangle([cx - r + i * r * 0.16, cy - r + i * r * 0.42, cx + r - i * r * 0.16, cy - r + i * r * 0.42 + r * 0.24],
                                radius=r * 0.08, fill=fill)
    else:                                                    # rays
        for i in range(16):
            a = math.pi * 2 * i / 16
            b = a + math.pi / 16
            d.polygon([(cx, cy), (cx + math.cos(a) * r * 1.5, cy + math.sin(a) * r * 1.5),
                       (cx + math.cos(b) * r * 1.5, cy + math.sin(b) * r * 1.5)], fill=fill)
    board.im.alpha_composite(big)


def _look(product):
    color, tone, paper, form = SHELVES[product["shelf"]]
    ink = DARK if luminance(color) > 0.4 else WHITE
    return color, tone, paper, form, ink


def _label(text, font, w, lines=2):
    """A name in at most two lines of whole words (the end leaves first when it is too long)."""
    words = text.split()
    while len(words) > 1:
        rows = _balanced(" ".join(words), font, w, lines)
        if rows and words[-1].lower() not in _LOOSE:
            return rows
        words.pop()
    return [" ".join(words)]


def _ribbon(board, right, y, size):
    """The FREE ribbon with a notched tail."""
    font = mockups.font("bold", size)
    w, h = font.getlength("FREE") + size * 1.5, int(size * 1.5)
    x = right - w
    board.d.polygon([(x, y), (right, y), (right, y + h), (x, y + h), (x + h * 0.32, y + h / 2)], fill=(196, 30, 58))
    board.text(x + size * 0.95, y + (h - size * 1.21) / 2, "FREE", "bold", size, WHITE, (196, 30, 58), "ribbon")


def _screen(pic, bar=34, note=""):
    """A plain screen frame drawn by code (no brand): thin dark edge, a stand comes from the caller."""
    from PIL import Image, ImageDraw
    edge = max(12, pic.width // 60)
    out = Image.new("RGBA", (pic.width + 2 * edge, pic.height + 2 * edge), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    d.rounded_rectangle([0, 0, out.width - 1, out.height - 1], radius=edge * 1.6, fill=(30, 34, 42, 255))
    out.paste(pic.convert("RGBA"), (edge, edge))
    return out


# ------------------------------------------------------------------ the square

def square(product):
    color, tone, _, form, ink = _look(product)
    W, H = SQUARE
    m = int(W * SAFE) + 4
    b = Board(SQUARE, color)
    shape(b, form, tone, W * 0.74, H * 0.42, W * 0.42)
    badge_fill, badge_ink = (WHITE, color) if ink == WHITE else (DARK, WHITE)
    _, bh = b.pill(m, m, product["badge"], 64, badge_fill, badge_ink)
    if product["sample"]:
        _ribbon(b, W - m, m - 4, 72)
    y = m + bh + 26
    top = y
    words = product["short"].split()
    while True:                                            # letters stay large: rather one word fewer than small letters
        try:
            text, sizes = " ".join(words), (168, 160, 152, 144, 136, 132)
            two = any(_balanced(text, mockups.font("bold", z), W - 2 * m, 2) for z in sizes)      # two lines leave more page
            y = b.block(m, top, W - 2 * m, text, "bold", sizes, 2 if two else 3, ink, color, "name", 1.06)
            break
        except ValueError:
            if len(words) < 2:
                y = b.block(m, top, W - 2 * m, " ".join(words), "bold", range(130, 60, -4), 3, ink, color, "name", 1.06)
                break
            words.pop()
            while len(words) > 1 and words[-1].lower() in _LOOSE:
                words.pop()
    y += 34
    size = 60 if mockups.font("bold", 60).getlength(product["fact"]) <= W - 2 * m else 50
    w, h = W - 2 * m, H - m - size - 42 - y
    shots = product["shots"]
    if product["type"] == "bundle" and len(shots) > 1:
        n = min(3, len(shots))
        cw = int((w - (n - 1) * 24) / n)
        names = [_label(p["short"], mockups.font("semibold", 42), cw) for p in product["members"][:n]]
        low = 48 * max(len(x) for x in names) + 14
        for i, s in enumerate(shots[:n]):
            x = m + i * (cw + 24)
            b.paste(s.draw(cw, int(h - low)), x, y, 18)
            for k, line in enumerate(names[i]):
                b.text(x + 4, y + h - low + 12 + k * 48, line, "semibold", 42, ink, color, "member")
    elif product["type"] in ("sheet", "docs") and w / h > 1.75 and len(shots) > 1 and shots[1].points > 0:
        cw = int(w * (0.55 if product["type"] == "sheet" else 0.49))      # a low, wide place: two real tabs side by side
        b.paste(shots[0].draw(cw, int(h)), m, y, 20)
        b.paste(shots[1].draw(w - cw - 24, int(h)), m + cw + 24, y, 20)
    else:
        b.paste(shots[0].draw(w, int(h)), m, y, 22)
    b.text(m, H - m - size * 1.2, product["fact"], "bold", size, ink, color, "fact")
    return b


# ------------------------------------------------------------------ the wide cover

def cover(product):
    color, tone, _, form, ink = _look(product)
    W, H = COVER
    b = Board(COVER, color)
    shape(b, form, tone, 930, 350, 330)
    left, room = 78, 500
    badge_fill, badge_ink = (WHITE, color) if ink == WHITE else (DARK, WHITE)
    probe, most = Board(COVER, color), 4
    if any(_balanced(product["title"], mockups.font("bold", z), room, 3) for z in range(76, 52, -4)):
        most = 3                                           # three lines read better than four
    end = probe.block(left, 0, room, product["title"], "bold", range(76, 40, -4), most, ink, color, "name", 1.1)
    tall = 48 + 26 + end + 20 + 44
    y = max(int(H * SAFE) + 2, (H - tall) // 2)
    b.pill(left, y, product["badge"], 30, badge_fill, badge_ink)
    y = b.block(left, y + 72, room, product["title"], "bold", range(76, 40, -4), most, ink, color, "name", 1.1)
    b.block(left, y + 18, room, product["fact"], "semibold", (36, 34, 32, 30, 28), 2, ink, color, "fact")
    _collage(b, product, (626, 60, 600, 600))
    if product["sample"]:
        _ribbon(b, W - int(W * SAFE), 48, 52)
    return b


def _collage(b, product, box, small=False):
    x, y, w, h = box
    shots, kind = product["shots"], product["type"]
    if kind == "bundle" and len(shots) > 1:
        n = min(4, len(shots))
        cols = 2 if n > 2 else n
        rows = -(-n // cols)
        cw, ch = int((w - 24) / cols), int((h - 24 * rows) / rows)
        ch = min(ch, int(cw * 1.1))
        oy = y + (h - rows * ch - (rows - 1) * 24) / 2
        for i, s in enumerate(shots[:n]):
            extra = (cw + 24) / 2 if n == 3 and i == 2 else 0
            px, py = x + (i % cols) * (cw + 24) + extra, oy + (i // cols) * (ch + 24)
            b.paste(s.draw(cw, ch - 78), px, py, 14, 16)
            for k, line in enumerate(_label(product["members"][i]["short"], mockups.font("semibold", 28), cw)):
                b.text(px + 4, py + ch - 72 + k * 33, line, "semibold", 28, WHITE if luminance(b.color) < 0.4 else DARK, b.color, "member")
    elif kind in ("sheet", "import"):
        sw = w - 20
        pic = _screen(shots[0].draw(int(sw - 24), int(sw * 0.66)))
        oy = y + (h - pic.height - 60) / 2
        cx = x + w / 2
        b.d.polygon([(cx - 54, oy + pic.height - 4), (cx + 54, oy + pic.height - 4), (cx + 74, oy + pic.height + 50), (cx - 74, oy + pic.height + 50)],
                    fill=(52, 58, 68))
        b.d.rounded_rectangle([cx - 130, oy + pic.height + 46, cx + 130, oy + pic.height + 60], radius=7, fill=(30, 34, 42))
        b.paste(pic, x + (w - pic.width) / 2, oy, 20, 24, edge=None)
        if kind == "sheet":
            b.pill(x + w - 252, oy + (22 if product["book"].charts(shots[0].title) else pic.height - 92), "Example data", 28, (255, 236, 170), DARK, "note", 0.5)
    elif kind == "tablet":
        import premium_covers as pc
        pc._tablet(b.im, {"picture": shots[0].whole}, box, None)
    elif kind == "docs":
        docs = [s for s in shots if s.kind == "doc"][:2]
        ph = int(h * 0.86)
        if len(docs) > 1:
            back = docs[1].whole(ph)
            b.paste(back, x + w - back.width - 4, y + 10, 8, 20, -4)
        front = docs[0].whole(ph)
        b.paste(front, x + (6 if len(docs) > 1 else (w - front.width) / 2), y + h - front.height - 6, 8, 24, 2 if len(docs) > 1 else 0)
    else:
        picks = _varied(shots, 3)
        ph = int(h * 0.88)
        pics = [s.whole(ph) for s in picks]
        spread = [(0, 0)] if len(pics) == 1 else [(-0.13, 3), (0.13, -4)] if len(pics) == 2 else [(-0.0, 0), (-0.21, 7), (0.21, -7)]
        for i in reversed(range(len(pics))):
            dx, angle = spread[i]
            pic = pics[i]
            b.paste(pic, x + w / 2 - pic.width / 2 + dx * w - abs(angle) * 4, y + (h - pic.height) / 2 + abs(dx) * 60 - abs(angle) * 2, 6, 22, angle)


def _varied(shots, n):
    """The n best pages with different titles (not three copies of one weekly page)."""
    out, seen = [], set()
    for s in shots:
        key = re.sub(r"\W*\d+\W*", " ", s.title.lower()).strip()
        if s.points > -30 and key not in seen:
            seen.add(key)
            out.append(s)
    out += [s for s in shots if s not in out and s.points > -30]
    return (out or shots)[:n]


# ------------------------------------------------------------------ five previews

INK2 = (66, 72, 84)


def _sheet_board(product, headline):
    color, _, paper, _, _ = _look(product)
    accent = color if luminance(color) < 0.4 else (138, 90, 0)
    b = Board(COVER, paper)
    b.d.rectangle([0, 0, 18, COVER[1]], fill=color)
    b.block(78, 44, 1124, headline, "bold", (54, 50, 46, 42, 38), 1, DARK, paper, "head")
    return b, accent, paper


def callouts(product, shot, w, h):
    """[(words, x, y)]: three headings / column titles really printed on this page, with their place."""
    out, seen = [], set()
    found = [m for m in shot.marks(w, h) if 0 < m[1] < w - 10 and 26 < m[2] < h - 12]
    if product["type"] == "sheet" and len(found) > 3:      # the first, a middle and the last column seen
        found = [found[0], found[len(found) // 2], found[-1]]
    for words, x, y in found:
        words = _nice(words)
        if words.lower() not in seen and len(words) > 3 and not _DULL.search(words) and words.lower() not in shot.title.lower():
            if any(abs(y - q) < 60 and abs(x - p) < 90 for _, p, q in out):
                continue
            seen.add(words.lower())
            out.append((words, x, y))
        if len(out) == 3:
            break
    return out


_DULL = re.compile(r"(?i)^((mon|tues?|wed(nes)?|thu(rs)?|fri|sat(ur)?|sun)(day)?|jan(uary)?|feb(ruary)?|march|april|may|june|july|august|"
                   r"september|october|november|december)\b|^\W*\d|\[|\d$|\bpack\b")


def _nice(text):
    text = _tidy(text).strip(" :.-")
    return text[:1].upper() + text[1:].lower() if text.isupper() else text


def best(product):
    b, accent, paper = _sheet_board(product, "See what is on the page" if product["type"] != "bundle" else "Real pages from the bundle")
    if product["type"] == "bundle":
        n = min(3, len(product["shots"]))
        cw = int((1124 - (n - 1) * 30) / n)
        for i, (s, m) in enumerate(zip(product["shots"][:n], product["members"])):
            b.paste(s.draw(cw, 400), 78 + i * (cw + 30), 132, 16)
            b.block(78 + i * (cw + 30), 552, cw, m["short"], "semibold", (34, 32, 30, 28), 3, DARK, paper)
        return b
    shot = product["shots"][0]
    w, h = 740, 540
    options = [s for s in product["shots"][:3] if s.points > -20]
    marks = []
    for s in options:                                      # the best page that has three printed headings to point at
        marks = callouts(product, s, w, h)
        if len(marks) == 3:
            shot = s
            product["shown"] = s.title
            break
    else:
        marks = callouts(product, shot, w, h)
    x0, y0 = 78, 132
    b.paste(shot.draw(w, h), x0, y0, 16)
    color = accent
    words = [m[0] for m in marks]
    spare = [t for t in _true_points(product) if t.lower() not in [q.lower() for q in words]]
    rows = words + spare[:3 - len(words)]
    for i, (_, x, y) in enumerate(marks, 1):
        if shot.wide:                                      # over the column's top edge: no number is covered
            _dot(b, x0 + min(max(x, 30), w - 30), y0 + 2, i, color)
        else:                                              # left of the printed heading
            _dot(b, x0 + max(x - 34, 6), y0 + min(max(y - 6, 30), h - 30), i, color)
    y = 190 if len(rows) == 3 else 260
    b.block(870, 136, 340, shot.title if len(shot.title) < 40 and max(map(len, shot.title.split())) > 3 else product["short"], "semibold", (34, 32, 30, 28), 2, accent, paper)
    y = 246
    for i, text in enumerate(rows, 1):
        if i <= len(marks):
            _dot(b, 894, y + 24, i, color)
        else:
            b.d.ellipse([884, y + 14, 904, y + 34], fill=color)
        b.block(938, y + 2, 270, text, "bold", (36, 34, 32, 30, 28), 3, DARK, paper)
        y += 142
    if product["type"] == "sheet":
        b.pill(x0 + w - 236, y0 + h - 82, "Example data", 28, (255, 236, 170), DARK, "note", 0.5)
    return b


def _dot(b, x, y, n, color):
    b.d.ellipse([x - 25, y - 25, x + 25, y + 25], fill=color, outline=WHITE, width=4)
    font = mockups.font("bold", 30)
    b.text(x - font.getlength(str(n)) / 2, y - 18, str(n), "bold", 30, WHITE, color)


def _true_points(product):
    """Short true lines when a page has fewer than three printed headings."""
    f, out = product["facts"], [product["fact"].replace(" · ", ", ")]
    if f.get("formulas"):
        out.append("Totals add up by themselves")
    if f.get("sizes") == ["A4", "Letter"]:
        out.append("A4 and US Letter files")
    if product["type"] == "docs":
        out += ["Change every word", "Replace the [brackets]"]
    if product["type"] == "import":
        out += ["Your own rows go in", "A step-by-step guide"]
    if product["type"] in ("pages", "tablet"):
        out += ["Real pages from the file", "Use a page again and again"]
    if product["type"] == "sheet":
        out += ["Real tabs from the file", "Type over the empty cells"]
    return out


def inside(product):
    shots = product.get("all") or product["shots"]
    if product["type"] == "sheet":
        shots = sorted(shots, key=lambda s: s.position)
        total, word = len(shots), "tab"
    elif product["type"] == "bundle":
        total, word = len(product["members"]), "product"
    elif product["type"] in ("docs", "import"):
        total, word = len(shots), "page"
    elif product["type"] == "tablet":
        total, word = product["facts"]["pages"], "page"
        for s in shots:
            s.wide = True
    else:
        total, word = product["facts"]["pages"], "page"
    cols, rows = (4, 3) if product["type"] == "sheet" and total > 6 else (3, 2) if product["type"] == "tablet" else (3, 2) if any(s.wide for s in shots) else (6, 2)
    room = cols * rows
    if total > room:
        chosen = sorted(_varied(sorted(shots, key=lambda s: -s.points), room), key=shots.index)
        head = f"{room} of the {total} {word}s inside"
    else:
        chosen, head = shots, f"All {total} {word}s inside" if total > 1 else "What is inside"
    n = len(chosen)
    if not any(s.wide for s in chosen):
        cols, rows = (n, 1) if n <= 4 else (-(-n // 2), 2)
    else:
        cols = min(cols, max(1, n if n < 4 else -(-n // 2) if n <= 6 else 4))
        rows = -(-n // cols)
    b, accent, paper = _sheet_board(product, head)
    gap, top = 22, 124
    cw, ch = (1124 - gap * (cols - 1)) / cols, (720 - top - 36 - gap * (rows - 1)) / rows
    label = 48 if any(s.wide for s in chosen) or product["type"] == "bundle" else 0
    for i, s in enumerate(chosen):
        x, y = 78 + (i % cols) * (cw + gap), top + (i // cols) * (ch + gap)
        if label:
            b.paste(s.draw(int(cw), int(ch - label)), x, y, 10, 10)
            title = product["members"][i]["short"] if product["type"] == "bundle" else s.title
            font = mockups.font("semibold", 28)
            parts = title.split()
            while len(parts) > 1 and (font.getlength(" ".join(parts)) > cw or parts[-1].lower() in _LOOSE):
                parts.pop()                                     # whole words only
            b.text(x + 2, y + ch - label + 8, " ".join(parts), "semibold", 28, DARK, paper)
        else:
            pic = s.whole(int(ch))
            if pic.width > cw:
                pic = pic.resize((int(cw), int(pic.height * cw / pic.width)))
            b.paste(pic, x + (cw - pic.width) / 2, y + (ch - pic.height) / 2, 6, 10)
    return b


def _example_page(product):
    """(picture, filled): a page with made-up entries; a page that cannot be filled comes as it is."""
    import sell_previews
    first = product["members"][0] if product["type"] == "bundle" else product
    shots, filled, pic = first["shots"], False, None
    if first["type"] == "sheet":
        entry = [s for s in shots if s.points > 0]
        typed = {tab for tab, _ in first["book"].seed}
        entry = [s for s in entry if s.title in typed and s.title != product.get("shown") and len(s.marks(700, 540)) > 2 and not first["book"].charts(s.title)] or entry[1:] or entry
        pic, filled = entry[0].draw(700, 540, True), True
    elif first["type"] in ("pages", "tablet"):
        for s in sorted(shots, key=lambda s: -s.points)[:8]:
            if s.points > -20 and not re.search(r"(?i)vaccin|medic|symptom|dose|weight|health", s.title):
                page, ok = sell_previews.written_page(s.pdf, s.number)
                if ok:
                    pic, filled = page, True
                    break
    elif first["type"] == "import":
        pic, filled = shots[0].draw(700, 540), True
    if pic is None:
        pic = shots[0].draw(700, 540)
    return pic, filled


def example(product):
    """The example page, clearly marked; a page that cannot be filled is shown as a real page."""
    first = product["members"][0] if product["type"] == "bundle" else product
    pic, filled = _example_page(product)
    head = "A filled example" if filled else "A real page, close up"
    b, accent, paper = _sheet_board(product, head)
    if pic.width > pic.height:
        pic = pic.resize((700, int(700 * pic.height / pic.width)))
        x = 78
    else:
        pic = _crop_top(pic, 700, 540)
        x = 78
    b.paste(pic, x, 132, 16)
    if filled:
        size = 40
        w = mockups.font("bold", size).getlength("EXAMPLE") + 1.1 * size
        b.pill(x + pic.width - w - 18, 132 + pic.height - 80, "EXAMPLE", size, accent, WHITE, "stamp")
    lines = (["Made-up entries show the idea.", "Your copy comes " + ("with empty rows for you." if first["type"] == "sheet" and first["book"].seed
             else "with these sample rows." if first["type"] in ("sheet", "import") else "blank.")]
             if filled else ["This is how it looks in the file.", {"docs": "Put in your own words.", "pages": "Print it and use it."}.get(
                 first["type"], "Put in your own details.")])
    y = 190
    for i, text in enumerate(lines):
        y = b.block(830, y, 380, text, "bold" if i == 0 else "regular", (40, 38, 36, 34, 32, 30, 28), 5, DARK if i == 0 else INK2, paper) + 34
    return b


def steps(product):
    kind, f = product["type"], product["facts"]
    get = "Your files are ready right after checkout."
    if product["sample"]:
        return [("Get it", "Download the free sample."), ("Open it", "Open the PDF on any device."),
                ("Try it", "Print a page or look at the layout first.")]
    if kind == "sheet":
        return [("Download", get), ("Open", "Use any app that opens .xlsx files."),
                ("Fill it in", "Type your numbers. Totals add up." if f.get("formulas") else "Type your own rows.")]
    if kind == "docs":
        return [("Download", get), ("Open", "Use any app that opens .docx files."), ("Make it yours", "Replace the words in [brackets].")]
    if kind == "import":
        return [("Download", get), ("Import", "Follow the guide, step by step."), ("Use it", "Replace the sample rows.")]
    if kind == "bundle":
        return [("Download", "All products in one download."), ("Pick one", "Every product has its own folder."),
                ("Start", "Open the README of that product.")]
    if f.get("html"):
        return [("Download", get), ("Pick one", f"Choose from {len(f['html'])} HTML files."), ("Set it up", "The PDF guide shows each step.")]
    if kind == "tablet":
        return [("Download", get), ("Open", "Use an app that writes on PDFs."), ("Write", "Tap the tabs to move around.")]
    paper = " or ".join("US Letter" if s == "Letter" else s for s in f.get("sizes", []))
    return [("Download", get), ("Print", f"Print on {paper} paper." if paper else "Print it at home."), ("Fill it in", "Write by hand, page by page.")]


def how(product):
    b, accent, paper = _sheet_board(product, "How it works")
    for i, (head, body) in enumerate(steps(product)):
        x = 78 + i * 385
        b.d.rounded_rectangle([x, 160, x + 354, 600], radius=26, fill=WHITE)
        b.d.ellipse([x + 32, 196, x + 122, 286], fill=accent)
        font = mockups.font("bold", 54)
        b.text(x + 77 - font.getlength(str(i + 1)) / 2, 208, str(i + 1), "bold", 54, WHITE, accent)
        b.block(x + 32, 318, 300, head, "bold", (46, 44, 40, 36, 34), 1, DARK, WHITE)
        b.block(x + 32, 392, 294, body, "regular", (34, 32, 30, 28), 5, INK2, WHITE, lead=1.25)
    return b


def file_rows(product):
    """[(what you get, what opens it)] counted from the files; at most five rows."""
    f, rows = product["facts"], []
    n = lambda count, one, many=None: f"{count} {one if count == 1 else many or one + 's'}"  # noqa: E731
    if product["type"] == "bundle":
        return [(m["short"], m["badge"] + ", " + m["fact"].replace(" · ", ", ")) for m in product["members"][:5]]
    if f.get("books"):
        sizes = len([x for x in f["files"] if x.endswith(".xlsx")])
        rows.append((n(sizes, "spreadsheet") + " (.xlsx)", "Any app that opens .xlsx files"))
    if f.get("docs"):
        rows.append((n(len(f["docs"]), "Word file") + " (.docx)", "Any app that opens .docx files"))
    if f.get("html"):
        rows.append((n(len(f["html"]), "HTML file"), "Any web browser"))
    if f.get("pdfs"):
        paper = " + ".join("US Letter" if s == "Letter" else s for s in f["sizes"])
        rows.append((n(len(f["pdfs"]), "PDF") + (f" ({paper})" if paper else ""), "Any PDF reader, or print it"))
    if f.get("zips"):
        rows.append((n(len(f["zips"]), "import file") + " (.zip)", "Import it with the guide"))
    tables = [x for x in f["files"] if x.endswith(".csv") or "csv-tabs" in x]
    if tables:
        rows.append(("Tables as CSV", "Any spreadsheet app"))
    if any(x.lower().startswith("readme") for x in f["files"]):
        rows.append(("Read-me guide", "Any text app"))
    return rows[:5]


def files(product):
    b, accent, paper = _sheet_board(product, "What you get" + (" in the bundle" if product["type"] == "bundle" else " and what opens it"))
    rows = file_rows(product)
    h = min(104, (720 - 140 - 44) / max(1, len(rows)))
    for i, (what, opens) in enumerate(rows):
        y = 140 + i * h
        b.d.rounded_rectangle([78, y, 1202, y + h - 14], radius=18, fill=WHITE)
        b.d.rounded_rectangle([78, y, 92, y + h - 14], radius=7, fill=accent)
        for x, w, words, weight, ink in ((120, 500, what, "bold", DARK), (640, 540, opens, "regular", INK2)):
            two = _balanced(words, mockups.font(weight, 34), w, 1) or _balanced(words, mockups.font(weight, 28), w, 2) or [words]
            size = 34 if len(two) == 1 and mockups.font(weight, 34).getlength(two[0]) <= w else 28
            yy = y + (h - 14 - len(two) * size * 1.18) / 2
            for line in two:
                b.text(x, yy, line, weight, size, ink, WHITE)
                yy += size * 1.18
    room = 720 - (140 + len(rows) * h + 20)
    if room > 200:                                         # few files: the free place shows their real pages
        shots = _varied(product["shots"], 3)
        cw = int((1124 - 28 * (len(shots) - 1)) / max(len(shots), 2))
        for i, s in enumerate(shots):
            b.paste(s.draw(cw, int(room - 44)), 78 + i * (cw + 28), 140 + len(rows) * h + 20, 12, 12)
    return b


# ------------------------------------------------------------------ the shop page as the shop shows it

def shop_view(rows, columns, width, title=""):
    """The product grid of the shop page: rows = [(name, square picture or None)]. None = the empty pink box."""
    from PIL import Image, ImageDraw
    gap, pad = max(12, width // 50), max(14, width // 40)
    side = (width - 2 * pad - gap * (columns - 1)) // columns
    size = max(13, side // 15)
    font, high = mockups.font("semibold", size), side + int(size * 1.25 * 3) + 18
    top = 60 if title else pad
    lines = -(-len(rows) // columns)
    im = Image.new("RGB", (width, top + lines * (high + gap) + pad), (244, 244, 240))
    d = ImageDraw.Draw(im)
    if title:
        d.text((pad, 16), title, font=mockups.font("bold", 26), fill=DARK)
    for i, (name, picture) in enumerate(rows):
        x, y = pad + (i % columns) * (side + gap), top + (i // columns) * (high + gap)
        d.rounded_rectangle([x, y, x + side, y + high], radius=8, fill=WHITE, outline=(24, 24, 24))
        if picture is None:
            d.rectangle([x + 1, y + 1, x + side - 1, y + side], fill=(255, 144, 232))
        else:
            with Image.open(picture) as image:
                image = image.convert("RGB")
                edge = min(image.size)                      # the shop cuts a wide picture to its middle
                image = image.crop(((image.width - edge) // 2, (image.height - edge) // 2, (image.width + edge) // 2, (image.height + edge) // 2))
                im.paste(image.resize((side - 1, side - 1), Image.LANCZOS), (x + 1, y + 1))
        d.line([x, y + side, x + side, y + side], fill=(24, 24, 24))
        for k, line in enumerate(mockups.wrap(name, font, side - 16)[:3]):
            d.text((x + 8, y + side + 8 + k * size * 1.25), line, font=font, fill=DARK)
    return im


def pairs_view(rows, columns=3, side=210):
    """The owner's ONE sheet: every product as before | after, side by side. rows = [(name, before or None, after)]."""
    from PIL import Image, ImageDraw
    pad, gap, small = 28, 26, mockups.font("semibold", 20)
    cell, high = 2 * side + 10, side + 40
    lines = -(-len(rows) // columns)
    im = Image.new("RGB", (2 * pad + columns * cell + (columns - 1) * gap, 118 + lines * (high + 16) + 10), WHITE)
    d = ImageDraw.Draw(im)
    d.text((pad, 14), f"Every product on the shop page: {len(rows)}", font=mockups.font("bold", 34), fill=DARK)
    for c in range(columns):
        x = pad + c * (cell + gap)
        d.text((x, 70), "BEFORE", font=mockups.font("bold", 26), fill=(150, 30, 60))
        d.text((x + side + 10, 70), "AFTER", font=mockups.font("bold", 26), fill=(18, 92, 68))
    for i, (name, before, after) in enumerate(rows):
        x, y = pad + (i % columns) * (cell + gap), 112 + (i // columns) * (high + 16)
        for k, picture in enumerate((before, after)):
            left = x + k * (side + 10)
            if picture is None:
                d.rectangle([left, y, left + side, y + side], fill=(255, 144, 232))
                d.text((left + 40, y + side // 2 - 14), "no picture", font=mockups.font("semibold", 24), fill=DARK)
                continue
            image = picture if isinstance(picture, Image.Image) else Image.open(picture)
            with image:
                edge = min(image.size)                          # the shop cuts a wide picture to its middle
                box = ((image.width - edge) // 2, (image.height - edge) // 2)
                im.paste(image.convert("RGB").crop(box + (box[0] + edge, box[1] + edge)).resize((side, side), Image.LANCZOS), (left, y))
        d.text((x, y + side + 6), mockups.wrap(name, small, cell)[0], font=small, fill=DARK)
    return im


# ------------------------------------------------------------------ pins and files

def pin(product, art=None):
    """A calm 1000x1500 cover pin: the name, one big real page, one fact."""
    color, tone, _, form, ink = _look(product)
    W, H = PIN
    b = Board(PIN, color)
    shape(b, form, tone, 700, 420, 460)
    m = 70
    fill, badge_ink = (WHITE, color) if ink == WHITE else (DARK, WHITE)
    b.pill(m, 74, product["badge"], 44, fill, badge_ink)
    y = b.block(m, 172, W - 2 * m, product["title"], "bold", range(104, 56, -4), 4, ink, color, "name", 1.08) + 30
    w, h = W - 2 * m, H - 200 - y
    shot = product["shots"][0]
    if shot.kind in ("tab", "table"):
        h = min(h, int(w * 0.95))
    b.paste(shot.draw(w, int(h)), m, y, 20)
    b.block(m, H - 150, W - 2 * m, product["fact"], "semibold", (52, 48, 44, 40), 1, ink, color, "fact")
    return b


def _pin_board(product, head):
    """The calm frame of the second and third pin: a headline, the product's whole name, one fact."""
    color, tone, _, form, ink = _look(product)
    W, H = PIN
    b = Board(PIN, color)
    shape(b, form, tone, 760, 300, 420)
    m = 70
    y = b.block(m, 84, W - 2 * m, head, "bold", range(92, 60, -4), 2, ink, color, "head", 1.08) + 34
    top, y = y, H - 70 - 60
    b.block(m, y - 4, W - 2 * m, product["fact"], "semibold", (48, 44, 40), 1, ink, color, "fact")
    probe = Board(PIN, color)
    tall = probe.block(m, 0, W - 2 * m, product["title"], "bold", (64, 60, 56, 52, 48), 3, ink, color, "name", 1.1)
    b.block(m, y - 26 - tall, W - 2 * m, product["title"], "bold", (64, 60, 56, 52, 48), 3, ink, color, "name", 1.1)
    return b, m, top, W - 2 * m, y - 26 - tall - 36 - top


def pin_inside(product):
    """Pin 2: four real pages or tabs (a bundle: its products)."""
    b, x, y, w, h = _pin_board(product, "See the pages inside" if product["type"] != "bundle" else "See what is in the bundle")
    shots = _varied(product["shots"], 4)
    gap = 26
    cols = 1 if len(shots) == 1 or (len(shots) == 2 and shots[0].kind in ("tab", "table")) else 2
    rows = -(-len(shots) // cols)
    cw, ch = (w - gap * (cols - 1)) // cols, int((h - gap * (rows - 1)) // rows)
    for i, s in enumerate(shots):
        wide = i == len(shots) - 1 and cols == 2 and len(shots) % 2
        b.paste(s.draw(w if wide else cw, ch), x + (0 if wide else (i % cols) * (cw + gap)), y + (i // cols) * (ch + gap), 14, 16)
    return b


def pin_example(product):
    """Pin 3: the filled example, marked EXAMPLE on the picture."""
    page, filled = _example_page(product)
    b, x, y, w, h = _pin_board(product, "A filled example" if filled else "A real page, close up")
    if page.width > page.height:
        page = page.resize((w, int(w * page.height / page.width)))
        h, y = min(h, page.height), y + max(0, (h - page.height) // 2)
    b.paste(_crop_top(page, w, int(h)), x, y, 18)
    if filled:
        size = 48
        width = mockups.font("bold", size).getlength("EXAMPLE") + 1.1 * size
        b.pill(x + w - width - 22, y + h - 100, "EXAMPLE", size, DARK, WHITE, "stamp")
    b.filled = filled
    return b


def make_free_pin(title, picture, out, kind="Free printable", line="Open it on our site", shelf_name="Free samples"):
    """A 1000x1500 pin for ONE free printable or free tool: its real name, its real picture, one plain line.
    picture = a picture file or image of the real thing. Returns {"file", "layout"} (pin_ready re-measures the layout)."""
    from PIL import Image
    color, tone, _, form = SHELVES[shelf_name]
    ink = DARK if luminance(color) > 0.4 else WHITE
    W, H = PIN
    b, m = Board(PIN, color), 70
    shape(b, form, tone, 700, 420, 460)
    b.pill(m, 74, kind, 44, DARK, WHITE)
    y = b.block(m, 172, W - 2 * m, real_name(title), "bold", range(104, 56, -4), 4, ink, color, "name", 1.08) + 30
    with (picture.copy() if isinstance(picture, Image.Image) else Image.open(picture)) as image:
        image = image.convert("RGB")
        w, h = W - 2 * m, int(H - 200 - y)
        if image.width >= image.height:                # a wide picture whole; a page from its top
            image = image.resize((w, max(1, round(w * image.height / image.width))), Image.LANCZOS)
            image = image.crop((0, 0, w, min(h, image.height)))
            y += (h - image.height) // 2
        else:
            image = _crop_top(image, w, h)
    b.paste(image, m, int(y), 20)
    b.block(m, H - 150, W - 2 * m, line, "semibold", (52, 48, 44, 40), 1, ink, color, "fact")
    return {"file": str(save(b.done(), out)), "layout": b.layout}


def boards(product):
    """{file name: Board} of the whole set, previews in 'previews/'."""
    out = {FILES["cover"]: cover(product)}
    for name, make in zip(NAMES, (best, inside, example, how, files)):
        out["previews/" + name] = make(product)
    out[FILES["thumb"]] = square(product)
    out[FILES["pin"]] = pin(product)
    out["pin-inside.png"], out["pin-example.png"] = pin_inside(product), pin_example(product)
    return out


def save(image, path):
    """A PNG under 500 KB: full colours when small enough, else its best 256 colours. The same picture = same bytes."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = io.BytesIO()
    image.save(data, "PNG", optimize=False, compress_level=6)
    if data.tell() > MAX_BYTES * 0.98:
        for colours in (256, 160, 96, 64):
            data = io.BytesIO()
            image.quantize(colours, method=2, dither=0).save(data, "PNG", optimize=True)
            if data.tell() <= MAX_BYTES * 0.98:
                break
    path.write_bytes(data.getvalue())
    return path


def write(folder, out, name="", members=(), sample=False):
    """The whole set as files in `out`. Returns {'style', 'covers': [cover, 5 previews], 'thumb', 'pin'}."""
    out = Path(out)
    with tempfile.TemporaryDirectory(prefix="chilli-shop-art-") as tmp:
        product = read(folder, name, members, sample, tmp)
        drawn = boards(product)
        made = {n: save(b.done(), out / n) for n, b in drawn.items()}
        group = product["members"] or [product]
        (out / PINS).write_text(json.dumps({
            "style": STYLE, "printable": any(m["facts"].get("pdfs") for m in group), "filled": drawn["pin-example.png"].filled,
            "layouts": [drawn[n].layout for n in (FILES["pin"], "pin-inside.png", "pin-example.png")]}), encoding="utf-8")
        save(product["shots"][0].draw(900, 1050), out / ART)
    return {"style": STYLE, "covers": [made[FILES["cover"]]] + [made["previews/" + n] for n in NAMES],
            "thumb": made[FILES["thumb"]], "pin": made[FILES["pin"]]}


if __name__ == "__main__":
    import sys
    for place in sys.argv[2:]:
        print(write(place, os.path.join(sys.argv[1], Path(place).name)))
