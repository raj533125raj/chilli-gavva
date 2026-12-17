"""P1-G-1: private KDP paperback interior PDFs (6 x 9 in and 8.5 x 11 in). Built for the owner; never uploaded.

Margin rules are Amazon KDP's public help page "Set Trim Size, Bleed, and Margins"
(https://kdp.amazon.com/en_US/help/topic/GVBQ3CMEQW3W2VL6), read 16 Dec 2026:
- inside (gutter) margin by page count: 24-150 -> 0.375 in, 151-300 -> 0.5, 301-500 -> 0.625,
  501-700 -> 0.75, 701-828 -> 0.875;
- top, bottom and outside margins at least 0.25 in without bleed (0.375 in with bleed);
- with bleed the page grows 0.125 in in width and 0.25 in in height (these interiors use NO bleed);
- black ink on white paper: 24 pages minimum; 828 maximum at 6 x 9. 8.5 x 11 uses the lower 590 cap that
  the page lists for the large letter-like trims (the safe choice).
This module adds a safety allowance on top of every minimum (SAFETY_IN). Fonts are embedded (Inter,
SIL OFL), as KDP needs. Pages mirror: odd pages are right-hand pages with the gutter on the left.

build(kind, trim, out_dir) -> folder with interior.pdf + KDP_FACTS.json; check(path, trim) reads the PDF
bytes back and lists every rule it breaks. Nothing here uploads, lists or prices anything.
"""
import json
import shutil
import tempfile
from pathlib import Path

import builder_digital_planner as bdp

RULES_URL = "https://kdp.amazon.com/en_US/help/topic/GVBQ3CMEQW3W2VL6"
TRIMS = {"6x9": (6.0, 9.0), "8.5x11": (8.5, 11.0)}
MAX_PAGES = {"6x9": 828, "8.5x11": 590}
MIN_PAGES = 24
GUTTER_TABLE = ((150, 0.375), (300, 0.5), (500, 0.625), (700, 0.75), (828, 0.875))
OUTER_MIN_IN = 0.25          # no bleed
SAFETY_IN = 0.125            # added to every KDP minimum
OUTER_IN = 0.5               # top / bottom / outside used here (twice the minimum)
KINDS = ("habit_tracker", "weekly_planner", "habit_tracker_2027", "budget_notebook")   # Q1-G-1: last two
YEAR_2027 = 2027
TITLES = {"habit_tracker": "Habit Tracker Journal", "weekly_planner": "Weekly Planner Notebook",
          "habit_tracker_2027": "2027 Habit Tracker Journal", "budget_notebook": "Budget Notebook"}
INK = {"paper": "#ffffff", "ink": "#1f2933", "muted": "#5f6b73", "line": "#9aa5ab", "soft": "#e9eef1"}
PT = 72.0


def gutter_min(pages):
    """KDP's minimum inside margin (inches) for a page count; ValueError outside 24..828."""
    if not MIN_PAGES <= pages <= 828:
        raise ValueError(f"page count {pages} outside KDP's {MIN_PAGES}-828")
    return next(g for top, g in GUTTER_TABLE if pages <= top)


def margins(pages):
    """Margins used (inches): gutter = KDP minimum + safety; outside/top/bottom = OUTER_IN."""
    return {"gutter": gutter_min(pages) + SAFETY_IN, "outside": OUTER_IN, "top": OUTER_IN, "bottom": OUTER_IN}


def safe_box(number, trim, m):
    """(x0, y0, x1, y1) in points of the live area on page `number` (1-based; odd = right-hand page)."""
    w, h = (v * PT for v in TRIMS[trim])
    left = m["gutter"] if number % 2 else m["outside"]
    right = m["outside"] if number % 2 else m["gutter"]
    return left * PT, m["bottom"] * PT, w - right * PT, h - m["top"] * PT


class _Book:
    def __init__(self, trim, title):
        self.trim, self.title = trim, title
        self.pages = []

    def page(self, key):
        p = bdp.Page(key, INK)
        self.pages.append(p)
        return p


def _lines(p, x0, x1, top, bottom, step=22.0):
    y = top
    while y >= bottom:
        p.line(x0, y, x1, y, "line", 0.5)
        y -= step


def _plan(kind, trim):
    """[(key, drawer)] for the body; the number of pages is known before margins are chosen."""
    big = trim == "8.5x11"
    if kind == "habit_tracker":
        halves = [(1, 31)] if big else [(1, 16), (17, 31)]
        body = [(f"habit:{m}:{a}", ("habit", a, b)) for m in range(1, 13) for a, b in halves]
    elif kind == "weekly_planner":
        body = [(f"week:{n}", ("week", n)) for n in range(1, 53)]
    elif kind == "habit_tracker_2027":
        # Q1-G-1: real 2027 months: each month's true day count and weekday letters (calendar module)
        import calendar
        body = []
        for m in range(1, 13):
            last = calendar.monthrange(YEAR_2027, m)[1]
            halves = [(1, last)] if big else [(1, 16), (17, last)]
            body += [(f"habit27:{m}:{a}", ("habit27", m, a, b)) for a, b in halves]
        body += [("review27", ("review27",))]
    elif kind == "budget_notebook":
        # Q1-G-1: record-keeping only; no amounts printed, no currency sign, no advice
        body = [("goals", ("goals",))]
        for m in range(1, 13):
            body += [(f"budget:{m}", ("budget", m)), (f"spend:{m}", ("spend", m))]
        body += [("year_summary", ("year_summary",))]
    else:
        raise ValueError(f"unknown kind {kind!r}")
    keys = [("title", ("title",)), ("how", ("how",))] + body
    while len(keys) < MIN_PAGES or len(keys) % 2:
        keys.append((f"notes:{len(keys)}", ("notes",)))
    return keys


def _draw(book, number, key, job, box):
    x0, y0, x1, y1 = box
    p = book.page(key)
    what = job[0]
    if what == "title":
        mid = (x0 + x1) / 2
        p.text_center(mid, y1 - (y1 - y0) * 0.35, book.title, 22, True)
        p.text_center(mid, y1 - (y1 - y0) * 0.35 - 30,
                      "January - December 2027" if book.kind == "habit_tracker_2027" else "Undated - start any month",
                      11, False, "muted")
        p.text(x0, y0 + 60, "This book belongs to", 10, False, "muted")
        p.line(x0, y0 + 40, x1, y0 + 40, "line", 0.6)
        return p
    if what == "how":
        p.text(x0, y1 - 20, "How to use this book", 16, True)
        tips = (["Write the month at the top of each tracker page.",
                 "List up to ten habits in the left column.",
                 "Fill one small box each day you do the habit.",
                 "Look back at the end of the month and keep what works."]
                if book.kind == "habit_tracker" else
                ["Each month of 2027 already has its dates and weekday letters.",
                 "List up to ten habits in the left column.",
                 "Fill one small box each day you do the habit.",
                 "Use the year review page in December."]
                if book.kind == "habit_tracker_2027" else
                ["Write your money goals on the first page.",
                 "Each month, plan income and bills first.",
                 "Log spending on the page after the plan.",
                 "Tick each bill when it is paid.",
                 "Fill the year summary in December.",
                 "This is a record book, not advice."]
                if book.kind == "budget_notebook" else
                ["Write the dates of the week at the top of each page.",
                 "Plan each day in its own box.",
                 "Use the notes lines for lists and reminders.",
                 "Spare notes pages are at the back of the book."])
        y = y1 - 56
        for tip in tips:
            p.text(x0, y, "- " + tip, 10.5)
            y -= 24
        _lines(p, x0, x1, y - 20, y0 + 30)
        return p
    if what == "habit":
        a, b = job[1], job[2]
        p.text(x0, y1 - 18, "Month: ____________", 14, True)
        p.text_right(x1, y1 - 18, f"Days {a}-{b}", 10, False, "muted")
        days = b - a + 1
        label_w = min(120.0, (x1 - x0) * 0.32)
        col = (x1 - x0 - label_w) / days
        top, rows = y1 - 50, 10
        row_h = min(34.0, (top - (y0 + 120)) / rows)
        for i in range(days):
            cx = x0 + label_w + i * col
            p.text_center(cx + col / 2, top + 6, str(a + i), 7.5, False, "muted")
        for r in range(rows + 1):
            y = top - r * row_h
            p.line(x0, y, x1, y, "line", 0.6)
        for i in range(days + 1):
            cx = x0 + label_w + i * col
            p.line(cx, top, cx, top - rows * row_h, "line", 0.4)
        p.text(x0, top - rows * row_h - 24, "Notes", 11, True)
        _lines(p, x0, x1, top - rows * row_h - 44, y0 + 26)
        return p
    if what == "week":
        p.text(x0, y1 - 18, "Week of ____________", 14, True)
        names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        top, bottom = y1 - 36, y0 + 26
        cell = (top - bottom) / 8
        for i, name in enumerate(names + ["Notes"]):
            y = top - i * cell
            p.rect(x0, y - cell + 4, x1 - x0, cell - 4, "line", 0.6)
            p.text(x0 + 6, y - 14, name, 9.5, True, "muted")
        return p
    if what == "habit27":
        return _habit27(p, job, box)
    if what in ("goals", "budget", "spend", "year_summary", "review27"):
        return _record(p, job, box)
    p.text(x0, y1 - 18, "Notes", 14, True)
    _lines(p, x0, x1, y1 - 46, y0 + 26)
    return p


MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December")


def _habit27(p, job, box):
    """A dated 2027 habit grid: real day numbers with their weekday letter (Mon = M)."""
    import calendar
    x0, y0, x1, y1 = box
    _w, m, a, b = job
    p.text(x0, y1 - 18, f"{MONTHS[m - 1]} 2027", 14, True)
    p.text_right(x1, y1 - 18, f"Days {a}-{b}", 10, False, "muted")
    days = b - a + 1
    label_w = min(120.0, (x1 - x0) * 0.32)
    col = (x1 - x0 - label_w) / days
    top, rows = y1 - 58, 10
    row_h = min(34.0, (top - (y0 + 120)) / rows)
    for i in range(days):
        cx = x0 + label_w + i * col + col / 2
        p.text_center(cx, top + 16, "MTWTFSS"[calendar.weekday(YEAR_2027, m, a + i)], 7, False, "muted")
        p.text_center(cx, top + 5, str(a + i), 7.5, False, "muted")
    p.text(x0, top + 5, "Habit", 9, True, "muted")
    for r in range(rows + 1):
        y = top - r * row_h
        p.line(x0, y, x1, y, "line", 0.6)
    for i in range(days + 1):
        cx = x0 + label_w + i * col
        p.line(cx, top, cx, top - rows * row_h, "line", 0.4)
    p.text(x0, top - rows * row_h - 24, "Notes", 11, True)
    _lines(p, x0, x1, top - rows * row_h - 44, y0 + 26)
    return p


def _table(p, x0, x1, top, bottom, heads, step=22.0):
    """Ruled table with column headings; columns share the width (first column twice as wide)."""
    units = len(heads) + 1
    widths = [(x1 - x0) * (2 if i == 0 else 1) / units for i in range(len(heads))]
    x = x0
    for head, w in zip(heads, widths):
        p.text(x + 3, top - 12, head, 8.5, True, "muted")
        x += w
    y = top - 18
    p.line(x0, y, x1, y, "line", 0.8)
    while y - step >= bottom:
        y -= step
        p.line(x0, y, x1, y, "line", 0.5)
    x = x0
    for w in widths[:-1]:
        x += w
        p.line(x, top - 18, x, y, "line", 0.4)
    return y


def _record(p, job, box):
    x0, y0, x1, y1 = box
    what = job[0]
    if what == "goals":
        p.text(x0, y1 - 18, "My money goals", 14, True)
        _table(p, x0, x1, y1 - 40, y0 + 26, ["Goal", "Target date", "Why it matters"], 26.0)
    elif what == "budget":
        p.text(x0, y1 - 18, f"Month plan: {MONTHS[job[1] - 1]}", 14, True)
        mid = y1 - (y1 - y0) * 0.36
        p.text(x0, y1 - 40, "Income", 11, True)
        _table(p, x0, x1, y1 - 46, mid + 10, ["Source", "Expected", "Received"])
        p.text(x0, mid - 6, "Bills", 11, True)
        _table(p, x0, x1, mid - 12, y0 + 26, ["Bill", "Due date", "Amount", "Paid"])
    elif what == "spend":
        p.text(x0, y1 - 18, f"Spending log: {MONTHS[job[1] - 1]}", 14, True)
        _table(p, x0, x1, y1 - 40, y0 + 26, ["What", "Date", "Category", "Amount"])
    elif what == "year_summary":
        p.text(x0, y1 - 18, "Year summary", 14, True)
        _table(p, x0, x1, y1 - 40, y0 + 26, ["Month", "Income", "Bills", "Spent", "Saved"], 24.0)
    else:   # review27
        p.text(x0, y1 - 18, "2027 habit review", 14, True)
        _table(p, x0, x1, y1 - 40, y0 + 26, ["Habit", "Kept", "Dropped", "Next year"], 26.0)
    return p


def _number(p, number, box):
    x0, y0, x1, _ = box
    label = str(number)
    if number % 2:
        p.text_right(x1, y0 + 4, label, 8, False, "muted")
    else:
        p.text(x0, y0 + 4, label, 8, False, "muted")


def _op_box(op):
    kind = op[0]
    if kind in ("fill", "rect"):
        _, x, y, w, h = op[:5]
        return min(x, x + w), min(y, y + h), max(x, x + w), max(y, y + h)
    if kind == "line":
        _, x1, y1, x2, y2 = op[:5]
        return min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)
    _, x, y, s, size, font = op[:6]
    return x, y - size * 0.25, x + bdp.fonts().width(s, size, font), y + size * 0.8


def outside_ops(pages, trim, m):
    """[(page, op kind)] of drawings that leave the live area: the build refuses these."""
    bad = []
    for number, page in enumerate(pages, 1):
        x0, y0, x1, y1 = safe_box(number, trim, m)
        for op in page.ops:
            a, b, c, d = _op_box(op)
            if a < x0 - 0.5 or b < y0 - 0.5 or c > x1 + 0.5 or d > y1 + 0.5:
                bad.append((number, op[0]))
    return bad


def build(kind, trim, out_dir, title=None):
    """Write <out_dir>/kdp-<kind>-<trim>/ with interior.pdf and KDP_FACTS.json. Returns the folder."""
    if trim not in TRIMS:
        raise ValueError(f"unknown trim {trim!r}; use one of {sorted(TRIMS)}")
    out_dir = Path(out_dir)
    if any(part in ("gumroad-upload", "upload") for part in out_dir.resolve().parts):
        raise ValueError("KDP interiors are private: never inside an upload folder")
    if kind not in KINDS:
        raise ValueError(f"unknown kind {kind!r}")
    title = title or TITLES[kind]
    plan = _plan(kind, trim)
    if len(plan) > MAX_PAGES[trim]:
        raise ValueError(f"{len(plan)} pages is over KDP's {MAX_PAGES[trim]} for {trim}")
    m = margins(len(plan))
    book = _Book(trim, title)
    book.kind = kind
    for number, (key, job) in enumerate(plan, 1):
        box = safe_box(number, trim, m)
        p = _draw(book, number, key, job, box)
        if number > 1:
            _number(p, number, box)
    bad = outside_ops(book.pages, trim, m)
    if bad:
        raise ValueError(f"drawing outside the KDP live area: {bad[:3]}")
    size = tuple(v * PT for v in TRIMS[trim])
    folder = out_dir / f"kdp-{kind}-{trim}"
    temp = Path(tempfile.mkdtemp(prefix=".kdp-", dir=str(out_dir) if out_dir.is_dir() else None))
    try:
        with bdp.page_size(size):
            info = bdp.write_pdf(temp / "interior.pdf", book.pages, f"{title} ({trim} paperback interior)")
        facts = {"kind": kind, "trim": trim, "trim_in": list(TRIMS[trim]), "bleed": False,
                 "page_count": info["page_count"], "margins_in": m,
                 "kdp_minimums_in": {"gutter": gutter_min(info["page_count"]), "outside_top_bottom": OUTER_MIN_IN},
                 "rules_source": RULES_URL, "fonts": "Inter, embedded (SIL OFL 1.1)",
                 "private": True, "upload": "none - the owner decides; nothing here uploads"}
        (temp / "KDP_FACTS.json").write_text(json.dumps(facts, indent=2) + "\n", encoding="utf-8")
        problems = check(temp / "interior.pdf", trim)
        if problems:
            raise ValueError(f"interior failed its own KDP check: {problems[:3]}")
        out_dir.mkdir(parents=True, exist_ok=True)
        if folder.exists():
            shutil.rmtree(folder)
        shutil.move(str(temp), str(folder))
    finally:
        shutil.rmtree(temp, ignore_errors=True)
    return folder


def check(path, trim):
    """Read the PDF bytes: every page the trim size, page count in KDP's range, fonts embedded, and every
    text line inside the mirrored live area. Returns a list of problems ([] = passes)."""
    import re
    import truth_check
    data = Path(path).read_bytes()
    problems = []
    w, h = (v * PT for v in TRIMS[trim])
    boxes = re.findall(rb"/MediaBox \[0 0 ([\d.]+) ([\d.]+)\]", data)
    pages = truth_check._pdf_pages(str(path))
    if not pages or len(boxes) != len(pages):
        return ["page boxes unreadable"]
    if any(abs(float(a) - w) > 0.5 or abs(float(b) - h) > 0.5 for a, b in boxes):
        problems.append(f"a page is not {trim} in")
    if not MIN_PAGES <= len(pages) <= MAX_PAGES[trim]:
        problems.append(f"{len(pages)} pages outside {MIN_PAGES}-{MAX_PAGES[trim]}")
        return problems
    if b"/FontFile2" not in data or b"/Subtype /Type1" in data:
        problems.append("fonts not embedded")
    kdp_min = {"gutter": gutter_min(len(pages)), "outside": OUTER_MIN_IN, "top": OUTER_MIN_IN,
               "bottom": OUTER_MIN_IN}
    for number, items in enumerate(pages, 1):
        x0, y0, x1, y1 = safe_box(number, trim, kdp_min)
        for font, size, x, y, text in items["items"]:
            right = x + bdp.fonts().width(text, size, font)
            if x < x0 or right > x1 or y < y0 or y + size * 0.8 > y1:
                problems.append(f"page {number}: text {text[:20]!r} inside KDP margin")
                break
    return problems
