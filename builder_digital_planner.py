"""builder_digital_planner.py — Hyperlinked digital planner for tablet PDF note apps.

FORMAT = 'digital_planner'

COA-1 (CC-BIG-4): one build makes FOUR landscape tablet PDFs (P1-F-1: plus two PORTRAIT ones,
digital_planner_portrait.pdf and digital_planner_undated_portrait.pdf)
  digital_planner.pdf                 dated (2027 by default), light
  digital_planner_dark.pdf            dated, dark
  digital_planner_undated.pdf         undated (write your own dates), light
  digital_planner_undated_dark.pdf    undated, dark

Every page has clickable side tabs (Year, Jan..Dec, Week, Day, Notes) and page links:
  year -> month -> week -> day (and back), prev / next day and week, notes index -> notes pages.
The links are real PDF /Link annotations with an internal /Dest (no external links, no URI actions).
The font is Inter (SIL Open Font License 1.1, fonts/Inter-*.ttf), embedded as TrueType; the OFL text
ships with the pack. Previews are rendered from the SAME page drawings (Pillow), so they show the real
tabs. No stock images, no currency amounts, no network. Deterministic: same spec -> same bytes.
"""

from __future__ import annotations

import calendar
import datetime as _dt
import json
import shutil
import tempfile
import unicodedata
import zlib
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

try:
    from PIL import Image, ImageDraw, ImageFont
    HAS_PILLOW = True
except ImportError:
    Image = None  # type: ignore
    ImageDraw = None  # type: ignore
    ImageFont = None  # type: ignore
    HAS_PILLOW = False

FORMAT = "digital_planner"
KEYWORDS = [
    "digital planner", "ipad planner", "goodnotes planner",
    "hyperlinked planner", "tablet planner", "notability planner",
]

ROOT = Path(__file__).resolve().parent
FONT_DIR = ROOT / "fonts"
FONT_FILES = {"F1": "Inter-Regular.ttf", "F2": "Inter-Bold.ttf"}
FONT_LICENSE = "Inter-LICENSE.txt"

DEFAULT_TITLE = "Hyperlinked Digital Planner"
DEFAULT_YEAR = 2027
MONTHS = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]
WEEK_DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
WEEK_DAYS_LONG = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
NOTES_PAGES = 12

# Landscape tablet page (about the 10.9" / 11" tablet ratio), in PDF points.
PAGE_W = 1194.0
PAGE_H = 834.0
MARGIN = 40.0
TAB_W = 74.0
HEAD_H = 64.0
CONTENT_R = PAGE_W - TAB_W - 22.0          # right edge of the page content
TAB_LABELS = ["Year"] + [m[:3] for m in MONTHS] + ["Week", "Day", "Notes"]
TAB_KEYS = ["year"] + [f"month:{i}" for i in range(12)] + ["tab:week", "tab:day", "notes"]

THEMES = {
    "light": {
        "paper": "#fbfcfd", "ink": "#1f2933", "muted": "#5f6b73", "accent": "#4f6d7a",
        "soft": "#edf3f6", "line": "#cfd8dc", "tab": "#dce8ee", "tab_active": "#4f6d7a",
        "tab_ink": "#1f2933", "tab_active_ink": "#ffffff", "head": "#4f6d7a", "head_ink": "#ffffff",
        "head_muted": "#e3edf1", "button": "#3f5a66", "out": "#f1f3f4",
    },
    "dark": {
        "paper": "#1b1f24", "ink": "#e7ecef", "muted": "#a3afb7", "accent": "#8fb5c5",
        "soft": "#242a30", "line": "#3b444c", "tab": "#2a3137", "tab_active": "#8fb5c5",
        "tab_ink": "#d6dde1", "tab_active_ink": "#11161a", "head": "#2f3a42", "head_ink": "#f2f5f7",
        "head_muted": "#b9c6cd", "button": "#45535d", "out": "#20252a",
    },
}
EDITIONS = [
    # (file name, dated, theme)
    ("digital_planner.pdf", True, "light"),
    ("digital_planner_dark.pdf", True, "dark"),
    ("digital_planner_undated.pdf", False, "light"),
    ("digital_planner_undated_dark.pdf", False, "dark"),
]


# P1-F-1: the same planner in tablet PORTRAIT too (both orientations); the layout reads PAGE_W/PAGE_H at
# drawing time, so one switch makes every page, tab and link in the other shape.
ORIENTATIONS = {"landscape": (1194.0, 834.0), "portrait": (834.0, 1194.0)}
PORTRAIT_EDITIONS = [
    # (file name, dated, theme)
    ("digital_planner_portrait.pdf", True, "light"),
    ("digital_planner_undated_portrait.pdf", False, "light"),
]
PORTRAIT_DEFAULT = True
MAX_PDF_BYTES = 20 * 1024 * 1024      # per PDF; the whole pack stays far below the store's upload limit


class page_size:
    """with page_size("portrait"): ... -- draw pages in that orientation, then restore the default."""
    def __init__(self, orientation: str):
        if isinstance(orientation, tuple) and len(orientation) == 2 and all(
                isinstance(v, (int, float)) and 72 <= v <= 2000 for v in orientation):
            self.size = (float(orientation[0]), float(orientation[1]))   # P1-G-1: a print trim in points
            return
        if orientation not in ORIENTATIONS:
            raise ValueError(f"unknown orientation {orientation!r}")
        self.size = ORIENTATIONS[orientation]

    def __enter__(self):
        global PAGE_W, PAGE_H, CONTENT_R
        self.saved = (PAGE_W, PAGE_H, CONTENT_R)
        PAGE_W, PAGE_H = self.size
        CONTENT_R = PAGE_W - TAB_W - 22.0
        return self

    def __exit__(self, *exc):
        global PAGE_W, PAGE_H, CONTENT_R
        PAGE_W, PAGE_H, CONTENT_R = self.saved
        return False


def _clean_title(value: Any) -> str:
    title = " ".join(str(value or "").split())
    return title or DEFAULT_TITLE


def normalize_spec(spec: Any) -> Dict[str, Any]:
    if spec is None:
        spec = {}
    if not isinstance(spec, dict):
        raise ValueError("spec must be a dictionary")
    title = _clean_title(spec.get("title", DEFAULT_TITLE))
    try:
        year = int(spec.get("year", DEFAULT_YEAR))
    except (TypeError, ValueError):
        raise ValueError("year must be an integer")
    if not 1900 <= year <= 2200:
        raise ValueError("year must be between 1900 and 2200")
    # P1-F-1: portrait editions are opt-in until product_qa_deep knows the portrait tablet canvas
    # (docs/P1-HANDOFF-planner-portrait.patch); default packs stay exactly as before.
    return {"title": title, "year": year, "edition_year_only": spec.get("edition_year_only", False),
            "portrait": spec.get("portrait", PORTRAIT_DEFAULT) is True}


def _ascii(text: str) -> str:
    out = []
    for ch in str(text):
        if 32 <= ord(ch) <= 126:
            out.append(ch)
        elif ch in "–—":
            out.append("-")
        else:
            out.append(unicodedata.normalize("NFKD", ch).encode("ascii", "ignore").decode("ascii"))
    return "".join(out)


def _pdf_escape(text: str) -> str:
    return _ascii(text).replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _rgb(hex_color: str) -> Tuple[float, float, float]:
    h = hex_color.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))  # type: ignore


# ---- fonts ------------------------------------------------------------------------------------------

class _Fonts:
    """Inter metrics for both PDF widths and Pillow previews. Falls back to Helvetica metrics when the
    font files are missing (then the PDF uses the standard Helvetica font instead of embedding)."""

    def __init__(self):
        self.embedded = HAS_PILLOW and all((FONT_DIR / f).is_file() for f in FONT_FILES.values())
        self.widths: Dict[str, List[int]] = {}
        self.metrics: Dict[str, Tuple[int, int]] = {}
        self._pil: Dict[Tuple[str, int], Any] = {}
        for key, name in FONT_FILES.items():
            if self.embedded:
                face = ImageFont.truetype(str(FONT_DIR / name), 1000)
                self.widths[key] = [int(round(face.getlength(chr(c)))) for c in range(32, 127)]
                self.metrics[key] = face.getmetrics()
            else:
                avg = 556 if key == "F1" else 611
                self.widths[key] = [278 if c == 32 else avg for c in range(32, 127)]
                self.metrics[key] = (718, 207)

    def width(self, text: str, size: float, font: str = "F1") -> float:
        table = self.widths[font]
        return sum(table[ord(c) - 32] for c in _ascii(text) if 32 <= ord(c) <= 126) * size / 1000.0

    def pil(self, font: str, size: int):
        key = (font, max(6, int(size)))
        if key not in self._pil:
            if self.embedded:
                self._pil[key] = ImageFont.truetype(str(FONT_DIR / FONT_FILES[font]), key[1])
            else:
                try:
                    self._pil[key] = ImageFont.load_default(size=key[1])
                except TypeError:
                    self._pil[key] = ImageFont.load_default()
        return self._pil[key]


_FONTS: Optional[_Fonts] = None


def fonts() -> _Fonts:
    global _FONTS
    if _FONTS is None:
        _FONTS = _Fonts()
    return _FONTS


# ---- page model: drawing ops + links by page key ----------------------------------------------------

class Page:
    def __init__(self, key: str, theme: Dict[str, str]):
        self.key = key
        self.t = theme
        self.ops: List[tuple] = []
        self.links: List[Tuple[float, float, float, float, str]] = []

    def fill(self, x, y, w, h, color):
        self.ops.append(("fill", x, y, w, h, self.t.get(color, color)))

    def rect(self, x, y, w, h, color="line", width=0.8):
        self.ops.append(("rect", x, y, w, h, self.t.get(color, color), width))

    def line(self, x1, y1, x2, y2, color="line", width=0.6):
        self.ops.append(("line", x1, y1, x2, y2, self.t.get(color, color), width))

    def text(self, x, y, s, size=10.0, bold=False, color="ink"):
        self.ops.append(("text", x, y, _ascii(s), size, "F2" if bold else "F1", self.t.get(color, color)))

    def text_center(self, cx, y, s, size=10.0, bold=False, color="ink"):
        w = fonts().width(s, size, "F2" if bold else "F1")
        self.text(cx - w / 2.0, y, s, size, bold, color)

    def text_right(self, rx, y, s, size=10.0, bold=False, color="ink"):
        w = fonts().width(s, size, "F2" if bold else "F1")
        self.text(rx - w, y, s, size, bold, color)

    def link(self, x, y, w, h, dest: Optional[str]):
        if dest:
            self.links.append((x, y, w, h, dest))

    def button(self, x, y, w, h, label, dest, color="button", ink="head_ink", size=11.0):
        self.fill(x, y, w, h, color)
        self.text_center(x + w / 2.0, y + h / 2.0 - size * 0.36, label, size, True, ink)
        self.link(x, y, w, h, dest)


def _f(v: float) -> str:
    s = f"{v:.2f}"
    return "0.00" if s == "-0.00" else s


def _color(c: str, stroke: bool) -> str:
    r, g, b = _rgb(c)
    return f"{r:.3f} {g:.3f} {b:.3f} {'RG' if stroke else 'rg'}"


def _content_stream(page: Page) -> bytes:
    """Plain PDF operators, one text object per line ("BT /F1 10.00 Tf x y Td (..) Tj ET") so the
    robot's checkers can read the words back after inflating the stream."""
    out = []
    for op in page.ops:
        kind = op[0]
        if kind == "fill":
            _, x, y, w, h, c = op
            out.append(f"{_color(c, False)} {_f(x)} {_f(y)} {_f(w)} {_f(h)} re f")
        elif kind == "rect":
            _, x, y, w, h, c, lw = op
            out.append(f"{_color(c, True)} {_f(lw)} w {_f(x)} {_f(y)} {_f(w)} {_f(h)} re S")
        elif kind == "line":
            _, x1, y1, x2, y2, c, lw = op
            out.append(f"{_color(c, True)} {_f(lw)} w {_f(x1)} {_f(y1)} m {_f(x2)} {_f(y2)} l S")
        elif kind == "text":
            _, x, y, s, size, font, c = op
            out.append(_color(c, False))
            out.append(f"BT /{font} {_f(size)} Tf {_f(x)} {_f(y)} Td ({_pdf_escape(s)}) Tj ET")
    return "\n".join(out).encode("latin-1", "replace")


def write_pdf(path: Union[str, Path], pages: List[Page], title: str) -> Dict[str, Any]:
    """Write pages as a PDF with internal link annotations. Returns link facts."""
    fts = fonts()
    index = {p.key: i for i, p in enumerate(pages)}
    objects: List[bytes] = [b"", b""]           # 1 catalog, 2 pages

    def add(body: bytes) -> int:
        objects.append(body)
        return len(objects)

    font_ids: Dict[str, int] = {}
    for key, name in FONT_FILES.items():
        if fts.embedded:
            import pdf_fonts
            raw = pdf_fonts.face(key == "F2")["data"]                      # the same Inter, only the letters that can be printed
            packed = zlib.compress(raw, 9)
            file_id = add(b"<< /Length %d /Length1 %d /Filter /FlateDecode >>\nstream\n" % (len(packed), len(raw))
                          + packed + b"\nendstream")
            asc, desc = fts.metrics[key]
            base = name.rsplit(".", 1)[0]
            desc_id = add((f"<< /Type /FontDescriptor /FontName /{base} /Flags 32 "
                           f"/FontBBox [-200 -{desc} 1200 {asc}] /ItalicAngle 0 /Ascent {asc} /Descent -{desc} "
                           f"/CapHeight 727 /StemV {80 if key == 'F1' else 140} /FontFile2 {file_id} 0 R >>").encode())
            widths = " ".join(str(w) for w in fts.widths[key])
            font_ids[key] = add((f"<< /Type /Font /Subtype /TrueType /BaseFont /{base} /FirstChar 32 /LastChar 126 "
                                 f"/Widths [{widths}] /FontDescriptor {desc_id} 0 R "
                                 f"/Encoding /WinAnsiEncoding >>").encode())
        else:
            base = "Helvetica" if key == "F1" else "Helvetica-Bold"
            font_ids[key] = add(f"<< /Type /Font /Subtype /Type1 /BaseFont /{base} /Encoding /WinAnsiEncoding >>".encode())

    # reserve page + content ids first so links can point at any page
    page_ids, content_ids = [], []
    for _ in pages:
        content_ids.append(add(b""))
        page_ids.append(add(b""))
    link_counts: List[int] = []
    for i, page in enumerate(pages):
        stream = zlib.compress(_content_stream(page), 9)
        objects[content_ids[i] - 1] = (b"<< /Length %d /Filter /FlateDecode >>\nstream\n" % len(stream)
                                       + stream + b"\nendstream")
        refs = []
        for x, y, w, h, dest in page.links:
            if dest not in index:
                raise ValueError(f"link to a missing page: {dest}")
            target = page_ids[index[dest]]
            refs.append(f"{add(f'<< /Type /Annot /Subtype /Link /Rect [{_f(x)} {_f(y)} {_f(x + w)} {_f(y + h)}] /Border [0 0 0] /Dest [{target} 0 R /Fit] >>'.encode())} 0 R")
        link_counts.append(len(refs))
        annots = f" /Annots [{' '.join(refs)}]" if refs else ""
        objects[page_ids[i] - 1] = (
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {_f(PAGE_W)} {_f(PAGE_H)}] "
            f"/Resources << /Font << /F1 {font_ids['F1']} 0 R /F2 {font_ids['F2']} 0 R >> >> "
            f"/Contents {content_ids[i]} 0 R{annots} >>").encode()
    objects[1] = f"<< /Type /Pages /Kids [{' '.join(f'{p} 0 R' for p in page_ids)}] /Count {len(page_ids)} >>".encode()
    objects[0] = b"<< /Type /Catalog /Pages 2 0 R /PageMode /UseNone >>"
    info_id = add(f"<< /Producer (Chilli Gavva Product Builder) /Title ({_pdf_escape(title)}) >>".encode())

    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = []
    for i, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n".encode() + body + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
    for off in offsets:
        out += f"{off:010d} 00000 n \n".encode()
    out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R /Info {info_id} 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    Path(path).write_bytes(bytes(out))
    return {"page_count": len(pages), "links_per_page": link_counts, "links": sum(link_counts)}


# ---- planner structure ------------------------------------------------------------------------------

def _dated_weeks(year: int) -> List[List[_dt.date]]:
    """Monday-start weeks that touch the year (the first may start in December, the last end in January)."""
    start = _dt.date(year, 1, 1)
    start -= _dt.timedelta(days=start.weekday())
    weeks = []
    while start.year < year or (start.year == year):
        weeks.append([start + _dt.timedelta(days=n) for n in range(7)])
        start += _dt.timedelta(days=7)
        if start > _dt.date(year, 12, 31):
            break
    return weeks


def _dlabel(d: _dt.date) -> str:
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


class Planner:
    """Builds the list of pages for one edition and draws them."""

    def __init__(self, norm: Dict[str, Any], dated: bool, theme_name: str):
        self.norm = norm
        self.year = norm["year"]
        self.edition_year_only = norm.get("edition_year_only", False)
        self.dated = dated
        self.t = THEMES[theme_name]
        self.pages: List[Page] = []
        if dated:
            self.weeks = _dated_weeks(self.year)
            self.week_of: Dict[_dt.date, int] = {d: i for i, w in enumerate(self.weeks) for d in w}
        else:
            self.weeks = []
            self.week_of = {}

    # page keys
    @staticmethod
    def k_month(m):
        return f"month:{m}"

    def k_day(self, m, d):
        return f"day:{m}:{d}"

    @staticmethod
    def k_week(i):
        return f"week:{i}"

    def week_month(self, i: int) -> int:
        """The month a week belongs to (dated: its first day inside the year; undated: week:m:n)."""
        if self.dated:
            first = next(d for d in self.weeks[i] if d.year == self.year)
            return first.month - 1
        return int(str(i).split(":")[0])

    def tab_targets(self, month: int) -> Dict[str, str]:
        targets = {"year": "year", "notes": "notes"}
        for m in range(12):
            targets[self.k_month(m)] = self.k_month(m)
        if self.dated:
            targets["tab:week"] = self.k_week(self.week_of[_dt.date(self.year, month + 1, 1)])
        else:
            targets["tab:week"] = self.k_week(f"{month}:0")
        targets["tab:day"] = self.k_day(month, 1)
        return targets

    # -- shared chrome --
    def new_page(self, key: str) -> Page:
        p = Page(key, self.t)
        p.fill(0, 0, PAGE_W, PAGE_H, "paper")
        self.pages.append(p)
        return p

    def chrome(self, p: Page, title: str, subtitle: str, month: int, active: str,
               buttons: List[Tuple[str, Optional[str]]]):
        p.fill(0, PAGE_H - HEAD_H, PAGE_W - TAB_W, HEAD_H, "head")
        p.text(MARGIN, PAGE_H - 36, title, 22, True, "head_ink")
        if subtitle:
            p.text(MARGIN, PAGE_H - 55, subtitle, 9.5, False, "head_muted")
        # header buttons (right side): links back up the tree and to the next / previous page
        x = CONTENT_R
        for label, dest in reversed(buttons):
            if not dest:
                continue
            w = fonts().width(label, 11, "F2") + 26
            x -= w
            p.button(x, PAGE_H - HEAD_H + 16, w, 32, label, dest)
            x -= 8
        # side tabs on every page
        targets = self.tab_targets(month)
        tab_h = (PAGE_H - 24) / len(TAB_KEYS)
        p.fill(PAGE_W - TAB_W, 0, TAB_W, PAGE_H, "soft")
        for i, (label, key) in enumerate(zip(TAB_LABELS, TAB_KEYS)):
            y = PAGE_H - 12 - (i + 1) * tab_h
            on = key == active
            p.fill(PAGE_W - TAB_W + 6, y + 2, TAB_W - 12, tab_h - 4, "tab_active" if on else "tab")
            p.text_center(PAGE_W - TAB_W / 2.0, y + tab_h / 2.0 - 4, label, 11, on,
                          "tab_active_ink" if on else "tab_ink")
            p.link(PAGE_W - TAB_W + 6, y + 2, TAB_W - 12, tab_h - 4, targets[key])

    def lines(self, p: Page, x, y_top, w, y_bottom, step=26.0):
        y = y_top
        while y > y_bottom:
            p.line(x, y, x + w, y, "line", 0.6)
            y -= step

    # -- page order --
    def build(self) -> List[Page]:
        self.pages = []
        self.page_year()
        for m in range(12):
            self.page_month(m)
        if self.dated:
            for i in range(len(self.weeks)):
                self.page_week_dated(i)
            for m in range(12):
                for d in range(1, calendar.monthrange(self.year, m + 1)[1] + 1):
                    self.page_day_dated(_dt.date(self.year, m + 1, d))
        else:
            for m in range(12):
                for w in range(5):
                    self.page_week_undated(m, w)
            for m in range(12):
                for d in range(1, 32):
                    self.page_day_undated(m, d)
        self.page_notes_index()
        for n in range(1, NOTES_PAGES + 1):
            self.page_notes(n)
        return self.pages

    # -- year --
    def page_year(self):
        p = self.new_page("year")
        title = f"{self.year} at a Glance" if self.dated else "Year at a Glance"
        sub = (f"{self.norm['title']} - tap a month name, a date or a side tab to jump" if self.dated else
               "Undated planner - write your own year, tap a month to jump")
        self.chrome(p, title, sub, 0, "year", [("Notes", "notes")])
        cols, rows, gap = 4, 3, 18.0
        top = PAGE_H - HEAD_H - 18
        cw = (CONTENT_R - MARGIN - (cols - 1) * gap) / cols
        ch = (top - MARGIN - (rows - 1) * gap) / rows
        for m in range(12):
            c, r = m % cols, m // cols
            x = MARGIN + c * (cw + gap)
            y = top - (r + 1) * ch - r * gap
            p.fill(x, y, cw, ch, "soft")
            p.rect(x, y, cw, ch, "line", 0.8)
            p.text(x + 12, y + ch - 24, MONTHS[m], 14, True, "accent")
            p.link(x, y + ch - 32, cw, 32, self.k_month(m))
            if self.dated:
                cell_w = (cw - 16) / 7
                cell_h = (ch - 56) / 6
                for i, wd in enumerate(WEEK_DAYS):
                    p.text_center(x + 8 + (i + 0.5) * cell_w, y + ch - 46, wd[0], 8, True, "muted")
                first, days = calendar.monthrange(self.year, m + 1)
                for d in range(1, days + 1):
                    slot = first + d - 1
                    cx = x + 8 + (slot % 7) * cell_w
                    cy = y + ch - 56 - (slot // 7 + 1) * cell_h
                    p.text_center(cx + cell_w / 2, cy + cell_h / 2 - 3, str(d), 8.5, False, "ink")
                    p.link(cx, cy, cell_w, cell_h, self.k_day(m, d))
            else:
                p.text(x + 12, y + ch - 50, "Goals for this month", 9, False, "muted")
                self.lines(p, x + 12, y + ch - 70, cw - 24, y + 10, 22)
                p.link(x, y, cw, ch - 32, self.k_month(m))

    # -- month --
    def page_month(self, m: int):
        p = self.new_page(self.k_month(m))
        if self.dated:
            title, sub = f"{MONTHS[m]} {self.year}", "Monthly calendar - tap a date for its day page, W for its week"
        else:
            title, sub = MONTHS[m], "Undated month - write the dates in; tap a box for that day page, W for the week"
        self.chrome(p, title, sub, m, self.k_month(m), [("Year", "year")])
        grid_l, grid_r = MARGIN + 46, MARGIN + (CONTENT_R - MARGIN) * 0.72
        top = PAGE_H - HEAD_H - 22
        cell_w = (grid_r - grid_l) / 7
        if self.dated:
            first, days = calendar.monthrange(self.year, m + 1)
            rows = (first + days + 6) // 7
            heads = WEEK_DAYS
        else:
            first, days, rows = 0, 31, 5
            heads = ["", "", "", "", "", "", ""]
        cell_h = (top - 24 - MARGIN) / rows
        for i in range(7):
            p.fill(grid_l + i * cell_w, top - 24, cell_w, 24, "soft")
            p.rect(grid_l + i * cell_w, top - 24, cell_w, 24, "line", 0.6)
            if heads[i]:
                p.text(grid_l + i * cell_w + 8, top - 16, heads[i], 9, True, "accent")
            else:
                p.line(grid_l + i * cell_w + 8, top - 17, grid_l + (i + 1) * cell_w - 8, top - 17, "line", 0.6)
        for r in range(rows):
            y = top - 24 - (r + 1) * cell_h
            # week button
            if self.dated:
                d0 = max(1, r * 7 - first + 1)
                wk = self.week_of[_dt.date(self.year, m + 1, d0)]
                label, dest = f"W{wk + 1}", self.k_week(wk)
            else:
                label, dest = f"W{r + 1}", self.k_week(f"{m}:{r}")
            p.button(MARGIN, y + 4, 38, cell_h - 8, label, dest, size=10)
            for c in range(7):
                x = grid_l + c * cell_w
                d = r * 7 + c - first + 1
                inside = 1 <= d <= days
                if not inside:
                    p.fill(x, y, cell_w, cell_h, "out")
                p.rect(x, y, cell_w, cell_h, "line", 0.6)
                if inside:
                    p.text(x + 6, y + cell_h - 15, str(d), 8, False, "ink")
                    p.link(x, y, cell_w, cell_h, self.k_day(m, d))
        # side panel
        px = grid_r + 18
        pw = CONTENT_R - px
        p.rect(px, MARGIN, pw, top - MARGIN, "line", 0.8)
        p.fill(px, top - 28, pw, 28, "soft")
        p.text(px + 10, top - 19, "Focus this month", 11, True, "accent")
        self.lines(p, px + 10, top - 54, pw - 20, top - 200, 26)
        p.fill(px, top - 238, pw, 28, "soft")
        p.text(px + 10, top - 229, "Notes", 11, True, "accent")
        self.lines(p, px + 10, top - 264, pw - 20, MARGIN + 8, 26)

    # -- weeks --
    def _week_columns(self, p: Page, cols: List[Tuple[str, str, Optional[str], bool]], top: float):
        col_w = (CONTENT_R - MARGIN) / 7
        for i, (head, sub, dest, inside) in enumerate(cols):
            x = MARGIN + i * col_w
            if not inside:
                p.fill(x, MARGIN, col_w, top - MARGIN, "out")
            p.fill(x, top - 44, col_w, 44, "soft")
            p.rect(x, MARGIN, col_w, top - MARGIN, "line", 0.7)
            p.text(x + 8, top - 18, head, 11, True, "accent")
            if sub:
                p.text(x + 8, top - 34, sub, 9, False, "muted")
            else:
                p.line(x + 8, top - 36, x + col_w - 8, top - 36, "line", 0.6)
            p.link(x, top - 44, col_w, 44, dest)
            self.lines(p, x + 6, top - 70, col_w - 12, MARGIN + 6, 26)

    def page_week_dated(self, i: int):
        week = self.weeks[i]
        p = self.new_page(self.k_week(i))
        m = self.week_month(i)
        prev_key = self.k_week(i - 1) if i > 0 else None
        next_key = self.k_week(i + 1) if i + 1 < len(self.weeks) else None
        first = next(d for d in week if d.year == self.year) if self.edition_year_only else week[0]
        self.chrome(p, f"Week of {_dlabel(first)}", f"Week {i + 1} of {len(self.weeks)} - tap a day to open it",
                    m, "tab:week", [("< Prev", prev_key), (MONTHS[m], self.k_month(m)), ("Next >", next_key)])
        top = PAGE_H - HEAD_H - 20
        cols = []
        for n, d in enumerate(week):
            inside = d.year == self.year
            cols.append((WEEK_DAYS_LONG[n], _dlabel(d) if inside or not self.edition_year_only else "", self.k_day(d.month - 1, d.day) if inside else None, inside))
        self._week_columns(p, cols, top)

    def page_week_undated(self, m: int, w: int):
        p = self.new_page(self.k_week(f"{m}:{w}"))
        prev_key = self.k_week(f"{m}:{w - 1}") if w > 0 else None
        next_key = self.k_week(f"{m}:{w + 1}") if w < 4 else None
        first = w * 7 + 1
        last = min(31, first + 6)
        self.chrome(p, f"{MONTHS[m]} - Week {w + 1}", f"Days {first}-{last} of the month - write the weekday under each day",
                    m, "tab:week", [("< Prev", prev_key), (MONTHS[m], self.k_month(m)), ("Next >", next_key)])
        top = PAGE_H - HEAD_H - 20
        cols = []
        for n in range(7):
            d = first + n
            inside = d <= 31
            cols.append((f"Day {d}" if inside else "Extra", "", self.k_day(m, d) if inside else None, inside))
        self._week_columns(p, cols, top)

    # -- days --
    def _day_body(self, p: Page, date_line: bool):
        top = PAGE_H - HEAD_H - 20
        left_w = (CONTENT_R - MARGIN) * 0.52
        # schedule
        p.fill(MARGIN, top - 28, left_w, 28, "soft")
        p.text(MARGIN + 10, top - 19, "Schedule", 11, True, "accent")
        hours = list(range(6, 22))
        row_h = (top - 28 - MARGIN) / len(hours)
        for n, hour in enumerate(hours):
            y = top - 28 - (n + 1) * row_h
            p.rect(MARGIN, y, left_w, row_h, "line", 0.5)
            p.text(MARGIN + 8, y + row_h / 2 - 3.5, f"{hour}:00", 9, False, "muted")
            p.line(MARGIN + 52, y, MARGIN + 52, y + row_h, "line", 0.5)
        # priorities, to-do, notes
        x = MARGIN + left_w + 18
        w = CONTENT_R - x
        y = top
        if date_line:
            p.text(x, y - 14, "Date:", 10, True, "muted")
            p.line(x + 40, y - 16, x + w, y - 16, "line", 0.8)
            y -= 30
        sections = [("Top 3 priorities", 3, True), ("To-do", 7, True), ("Notes", 99, False)]
        for name, count, boxes in sections:
            p.fill(x, y - 28, w, 28, "soft")
            p.text(x + 10, y - 19, name, 11, True, "accent")
            y -= 28
            n = 0
            while n < count and y - 26 > MARGIN:
                y -= 26
                if boxes:
                    p.rect(x + 8, y + 4, 11, 11, "muted", 0.8)
                    p.line(x + 26, y + 2, x + w - 8, y + 2, "line", 0.6)
                else:
                    p.line(x + 8, y + 2, x + w - 8, y + 2, "line", 0.6)
                n += 1
            y -= 14
        p.rect(x, MARGIN, w, top - MARGIN, "line", 0.8)

    def page_day_dated(self, d: _dt.date):
        m = d.month - 1
        p = self.new_page(self.k_day(m, d.day))
        prev_d, next_d = d - _dt.timedelta(days=1), d + _dt.timedelta(days=1)
        prev_key = self.k_day(prev_d.month - 1, prev_d.day) if prev_d.year == self.year else None
        next_key = self.k_day(next_d.month - 1, next_d.day) if next_d.year == self.year else None
        wk = self.week_of[d]
        doy = d.timetuple().tm_yday
        total = 366 if calendar.isleap(self.year) else 365
        self.chrome(p, _dlabel(d), f"{WEEK_DAYS_LONG[d.weekday()]} - day {doy} of {total}", m, "tab:day",
                    [("< Prev", prev_key), (f"Week {wk + 1}", self.k_week(wk)), (MONTHS[m][:3], self.k_month(m)),
                     ("Next >", next_key)])
        self._day_body(p, date_line=False)

    def page_day_undated(self, m: int, d: int):
        p = self.new_page(self.k_day(m, d))
        prev_key = self.k_day(m, d - 1) if d > 1 else None
        next_key = self.k_day(m, d + 1) if d < 31 else None
        w = (d - 1) // 7
        self.chrome(p, f"{MONTHS[m]} - Day {d}", "Undated day page - write the date and weekday", m, "tab:day",
                    [("< Prev", prev_key), (f"Week {w + 1}", self.k_week(f"{m}:{w}")), (MONTHS[m][:3], self.k_month(m)),
                     ("Next >", next_key)])
        self._day_body(p, date_line=True)

    # -- notes --
    def page_notes_index(self):
        p = self.new_page("notes")
        self.chrome(p, "Notes", f"{NOTES_PAGES} lined notes pages - tap one to open it", 0, "notes", [("Year", "year")])
        top = PAGE_H - HEAD_H - 30
        cols, gap = 4, 18.0
        bw = (CONTENT_R - MARGIN - (cols - 1) * gap) / cols
        rows = (NOTES_PAGES + cols - 1) // cols
        bh = (top - MARGIN - (rows - 1) * gap) / rows
        for n in range(NOTES_PAGES):
            c, r = n % cols, n // cols
            x = MARGIN + c * (bw + gap)
            y = top - (r + 1) * bh - r * gap
            p.fill(x, y, bw, bh, "soft")
            p.rect(x, y, bw, bh, "line", 0.8)
            p.text(x + 14, y + bh - 28, f"Notes page {n + 1}", 14, True, "accent")
            p.text(x + 14, y + bh - 46, "Topic:", 9, False, "muted")
            self.lines(p, x + 14, y + bh - 70, bw - 28, y + 10, 22)
            p.link(x, y, bw, bh, f"note:{n + 1}")

    def page_notes(self, n: int):
        p = self.new_page(f"note:{n}")
        prev_key = f"note:{n - 1}" if n > 1 else None
        next_key = f"note:{n + 1}" if n < NOTES_PAGES else None
        self.chrome(p, f"Notes {n}", "Lined page", 0, "notes",
                    [("< Prev", prev_key), ("All notes", "notes"), ("Next >", next_key)])
        top = PAGE_H - HEAD_H - 20
        p.rect(MARGIN, MARGIN, CONTENT_R - MARGIN, top - MARGIN, "line", 0.8)
        p.text(MARGIN + 12, top - 22, "Topic:", 10, True, "muted")
        p.line(MARGIN + 58, top - 24, CONTENT_R - 12, top - 24, "line", 0.8)
        self.lines(p, MARGIN + 12, top - 52, CONTENT_R - MARGIN - 24, MARGIN + 8, 26)


def build_edition(path: Union[str, Path], norm: Dict[str, Any], dated: bool = True, theme: str = "light") -> Dict[str, Any]:
    pages = Planner(norm, dated, theme).build()
    title = f"{norm['title']} - {norm['year'] if dated else 'Undated'} ({theme})"
    info = write_pdf(path, pages, title)
    info.update({"dated": dated, "theme": theme, "keys": [p.key for p in pages]})
    return info


def build_pdf(path: Path, norm: Dict[str, Any]) -> Dict[str, Any]:
    """The main (dated, light) edition. Kept for callers of the first version."""
    return build_edition(path, norm, True, "light")


# ---- previews: the same page drawings rendered with Pillow ------------------------------------------

def render_page(page: Page, width: int = 1600):
    scale = width / PAGE_W
    height = int(round(PAGE_H * scale))
    im = Image.new("RGB", (width, height), page.t["paper"])
    dr = ImageDraw.Draw(im)
    fts = fonts()

    def X(v):
        return v * scale

    def Y(v):
        return height - v * scale

    for op in page.ops:
        kind = op[0]
        if kind == "fill":
            _, x, y, w, h, c = op
            dr.rectangle([X(x), Y(y + h), X(x + w), Y(y)], fill=c)
        elif kind == "rect":
            _, x, y, w, h, c, lw = op
            dr.rectangle([X(x), Y(y + h), X(x + w), Y(y)], outline=c, width=max(1, int(round(lw * scale))))
        elif kind == "line":
            _, x1, y1, x2, y2, c, lw = op
            dr.line([X(x1), Y(y1), X(x2), Y(y2)], fill=c, width=max(1, int(round(lw * scale))))
        elif kind == "text":
            _, x, y, s, size, font, c = op
            dr.text((X(x), Y(y)), s, fill=c, font=fts.pil(font, int(round(size * scale))), anchor="ls")
    return im


def _callout(im, xy: Tuple[int, int], text: str, accent: str):
    dr = ImageDraw.Draw(im)
    f = fonts().pil("F2", 30)
    w = int(f.getlength(text)) + 40
    x, y = xy
    dr.rounded_rectangle([x, y, x + w, y + 58], radius=14, fill=accent)
    dr.text((x + 20, y + 40), text, fill="#ffffff", font=f, anchor="ls")


def _page(pages: List[Page], key: str) -> Page:
    return next(p for p in pages if p.key == key)


def make_images(out: Path, norm: Dict[str, Any], light: List[Page], dark: List[Page], undated: List[Page]) -> List[str]:
    accent = THEMES["light"]["accent"]
    names = []
    # cover: title + two real page renders (light month, dark day)
    w, h = 1600, 1200
    cover = Image.new("RGB", (w, h), "#eef3f5")
    dr = ImageDraw.Draw(cover)
    dr.rectangle([0, 0, w, 150], fill=accent)
    dr.text((60, 95), _ascii(norm["title"])[:44], fill="#ffffff", font=fonts().pil("F2", 56), anchor="ls")
    dr.text((60, 135), f"Hyperlinked tablet PDF - {norm['year']} dated + undated - light + dark",
            fill="#e3edf1", font=fonts().pil("F1", 28), anchor="ls")
    a = render_page(_page(light, "month:0"), 1000)
    b = render_page(_page(dark, "day:0:1"), 1000)
    cover.paste(b, (540, 520))
    dr.rectangle([538, 518, 1541, 1219], outline="#9fb3bc", width=2)
    cover.paste(a, (60, 200))
    dr.rectangle([58, 198, 1061, 899], outline="#9fb3bc", width=2)
    _callout(cover, (1090, 230), "Tap a tab to jump", accent)
    dr.text((1090, 340), "Year > Month > Week > Day", fill="#1f2933", font=fonts().pil("F2", 30), anchor="ls")
    dr.text((1090, 385), "Side tabs on every page", fill="#5f6b73", font=fonts().pil("F1", 26), anchor="ls")
    dr.text((1090, 425), "4 PDFs in one download", fill="#5f6b73", font=fonts().pil("F1", 26), anchor="ls")
    cover.save(out / "cover.png", format="PNG", optimize=True)
    names.append("cover.png")
    shots = [
        (render_page(_page(light, "year"), 1600), "Tap a date or a month to jump"),
        (render_page(_page(light, "week:1"), 1600), "Tap a day to open its page"),
        (render_page(_page(dark, "day:0:4"), 1600), "Dark edition - side tabs on every page"),
    ]
    for i, (shot, label) in enumerate(shots, 1):
        im = Image.new("RGB", (shot.size[0], shot.size[1] + 96), "#eef3f5")
        im.paste(shot, (0, 0))
        _callout(im, (40, shot.size[1] + 19), label, accent)
        im.save(out / f"preview_{i}.png", format="PNG", optimize=True)
        names.append(f"preview_{i}.png")
    del undated
    return names


# ---- pack text ----------------------------------------------------------------------------------------

def _readme(norm: Dict[str, Any], editions: Dict[str, Dict[str, Any]]) -> str:
    y = norm["year"]
    lines = [
        f"{norm['title']} - {y}",
        "=" * 52,
        "",
        "WHAT IS INSIDE",
        f"- digital_planner.pdf: dated {y}, light ({editions['digital_planner.pdf']['page_count']} pages)",
        f"- digital_planner_dark.pdf: dated {y}, dark ({editions['digital_planner_dark.pdf']['page_count']} pages)",
        f"- digital_planner_undated.pdf: undated, light ({editions['digital_planner_undated.pdf']['page_count']} pages)",
        f"- digital_planner_undated_dark.pdf: undated, dark ({editions['digital_planner_undated_dark.pdf']['page_count']} pages)",
    ] + [f"- {name}: {'dated ' + str(y) if info['dated'] else 'undated'}, {info['theme']}, portrait ({info['page_count']} pages)"
         for name, info in editions.items() if info.get("orientation") == "portrait"] + [
        f"- Dated: year at a glance, 12 months, {len(_dated_weeks(y))} weeks (Monday start), one page for every day, {NOTES_PAGES} notes pages",
        f"- Undated: year page, 12 months, 5 weeks per month, 31 day pages per month, {NOTES_PAGES} notes pages",
        "- Side tabs on every page: Year, Jan-Dec, Week, Day, Notes",
        "- cover.png and three preview images",
        "",
        "HOW THE LINKS WORK",
        "- Tap a tab to jump. Year > Month > Week > Day: tap a month, then a date or W (week), then a day.",
        "- Every week and day page has buttons back to its month, plus < Prev and Next >.",
        "- The Week and Day tabs open the first week and the first day of the month you are in.",
        "- All links stay inside the PDF. There are no web links.",
        "",
        "HOW TO USE IN A NOTE APP",
        "1. Download the PDF to your tablet or cloud drive.",
        "2. Open or import it in a PDF app that supports links, e.g. GoodNotes, Notability or Xodo.",
        "3. Tap links in read / select mode; switch to pen mode to write.",
        ("4. Pick the landscape or the portrait files (tablet shapes). Print is possible but the planner is made for screens."
         if any(i.get("orientation") == "portrait" for i in editions.values()) else
         "4. Pages are landscape (tablet shape). Print is possible but the planner is made for screens."),
        "",
        "FONT",
        "Inter, by The Inter Project Authors, SIL Open Font License 1.1 (see Inter-OFL.txt).",
        "",
        "LICENSE",
        "Personal use only. Do not resell or redistribute the files.",
    ]
    return "\n".join(lines) + "\n"


def _license(norm: Dict[str, Any]) -> str:
    return "\n".join([
        f"LICENSE - {norm['title']}",
        "",
        "This digital planner is for personal use only.",
        "You may use it on your own devices and note apps.",
        "You may not resell, redistribute, share, or claim the files as your own.",
        "The embedded Inter font is under the SIL Open Font License 1.1 (Inter-OFL.txt).",
        "",
    ])


def link_facts(pdf_path: Union[str, Path]) -> Dict[str, Any]:
    """Read the link annotations back from a PDF file: pages, links per page, internal-only, bad targets."""
    import re
    data = Path(pdf_path).read_bytes().decode("latin-1")
    objs = {int(m.group(1)): m.group(2) for m in re.finditer(r"(\d+) 0 obj\n(.*?)\nendobj", data, re.S)}
    pages = [n for n, b in objs.items() if re.match(r"<< /Type /Page\b(?!s)", b)]
    page_set = set(pages)
    per_page, bad, external = [], 0, 0
    for n in pages:
        m = re.search(r"/Annots \[([^\]]*)\]", objs[n])
        refs = [int(r) for r in re.findall(r"(\d+) 0 R", m.group(1))] if m else []
        count = 0
        for r in refs:
            body = objs.get(r, "")
            if "/Subtype /Link" not in body:
                continue
            if "/URI" in body or "/Launch" in body:
                external += 1
            d = re.search(r"/Dest \[(\d+) 0 R", body)
            if not d or int(d.group(1)) not in page_set:
                bad += 1
            count += 1
        per_page.append(count)
    return {"pages": len(pages), "links_per_page": per_page, "links": sum(per_page),
            "min_links": min(per_page) if per_page else 0, "bad_targets": bad, "external": external}


def quality_report(folder: Union[str, Path], orientations=("landscape", "portrait")) -> Dict[str, Any]:
    """P1-F-1: the planner pack's own QA, read from the PDF bytes (nothing assumed from the builder).

    Flags: a link to a page that is not in the file, any link that leaves the file, a page without all
    side tabs, a PDF over MAX_PDF_BYTES, a missing orientation. {'ok': bool, 'flags': [...], 'pdfs': {...}}."""
    import truth_check
    folder = Path(folder)
    flags, pdfs, shapes = [], {}, set()
    for path in sorted(folder.glob("digital_planner*.pdf")):
        data = path.read_bytes()
        facts = truth_check.pdf_link_facts(data)
        shape = "landscape" if facts["landscape"] else "portrait"
        shapes.add(shape)
        pdfs[path.name] = dict(facts, orientation=shape, bytes=len(data))
        if facts["bad"]:
            flags.append(f"{path.name}: {facts['bad']} links point to no page")
        if facts["external"]:
            flags.append(f"{path.name}: {facts['external']} links leave the PDF")
        if facts["min_links"] < len(TAB_KEYS):
            flags.append(f"{path.name}: a page has {facts['min_links']} links (side tabs need {len(TAB_KEYS)})")
        if len(data) > MAX_PDF_BYTES:
            flags.append(f"{path.name}: {len(data)} bytes over the {MAX_PDF_BYTES} cap")
    if not pdfs:
        flags.append("no planner PDF")
    for shape in orientations:
        if shape not in shapes:
            flags.append(f"no {shape} edition")
    return {"ok": not flags, "flags": flags, "pdfs": pdfs}


def build(spec: Dict[str, Any], out_dir: Union[str, Path]) -> List[str]:
    if not HAS_PILLOW:
        raise RuntimeError("Pillow is required for the digital planner builder")
    norm = normalize_spec(spec)
    out_path = Path(out_dir).resolve()
    temp_dir = Path(tempfile.mkdtemp(prefix="digital_planner_build_"))
    names: List[str] = []
    try:
        editions: Dict[str, Dict[str, Any]] = {}
        page_sets: Dict[Tuple[bool, str], List[Page]] = {}
        for name, dated, theme in EDITIONS:
            pages = Planner(norm, dated, theme).build()
            page_sets[(dated, theme)] = pages
            title = f"{norm['title']} - {norm['year'] if dated else 'Undated'} ({theme})"
            info = write_pdf(temp_dir / name, pages, title)
            editions[name] = {"dated": dated, "theme": theme, "page_count": info["page_count"],
                              "links": info["links"], "min_links_per_page": min(info["links_per_page"])}
            names.append(name)
        with page_size("portrait"):
            for name, dated, theme in (PORTRAIT_EDITIONS if norm["portrait"] else []):
                pages = Planner(norm, dated, theme).build()
                title = f"{norm['title']} - {norm['year'] if dated else 'Undated'} ({theme}, portrait)"
                info = write_pdf(temp_dir / name, pages, title)
                editions[name] = {"dated": dated, "theme": theme, "page_count": info["page_count"],
                                  "links": info["links"], "min_links_per_page": min(info["links_per_page"]),
                                  "orientation": "portrait"}
                names.append(name)
        for name in editions:
            editions[name].setdefault("orientation", "landscape")
        names += make_images(temp_dir, norm, page_sets[(True, "light")], page_sets[(True, "dark")],
                             page_sets[(False, "light")])
        (temp_dir / "README.txt").write_text(_readme(norm, editions), encoding="utf-8")
        (temp_dir / "LICENSE.txt").write_text(_license(norm), encoding="utf-8")
        names += ["README.txt", "LICENSE.txt"]
        if (FONT_DIR / FONT_LICENSE).is_file():
            shutil.copyfile(FONT_DIR / FONT_LICENSE, temp_dir / "Inter-OFL.txt")
            names.append("Inter-OFL.txt")
        main = editions["digital_planner.pdf"]
        manifest = {
            "format": FORMAT,
            "title": norm["title"],
            "year": norm["year"],
            "page_count": main["page_count"],
            "hyperlinked": True,
            "external_links": 0,
            "tab_links": list(TAB_KEYS),
            "editions": editions,
            "font": "Inter (SIL Open Font License 1.1)",
            "files": sorted(names + ["manifest.json"]),
        }
        (temp_dir / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
                                                 encoding="utf-8")
        names.append("manifest.json")
        out_path.mkdir(parents=True, exist_ok=True)
        for name in names:
            shutil.copy2(temp_dir / name, out_path / name)
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)
    return sorted(names)
