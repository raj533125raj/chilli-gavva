"""pdf_design.py — printable planner pages in the owner-approved design (mockups of 2026-10-16).

  Style A "Clean Accent" (teal)  — the default for every niche.
  Style B "Soft Pastel"          — ADHD Planners niche only.

A plain hand-written PDF with embedded OFL Inter fonts (nothing to install).
Every page:
  * uses the whole page: the last block in each column grows with writing lines down to the footer;
  * has a footer: product name · paper size · for personal use, and "Page X of N";
  * never cuts text off: long text wraps, or shrinks a little and wraps.
Every planner starts with a simple cover and a "How to use" page. Calendar dates come from Python's
calendar module, never from the AI.
"""
import calendar
import functools
from datetime import date, timedelta
import re
import unicodedata
import pdf_fonts

PAGE_SIZES = {"A4": (595.28, 841.89), "Letter": (612.0, 792.0), "A5": (419.53, 595.28), "HalfLetter": (396.0, 612.0)}
MARGIN = 42
BOTTOM = 60            # content never goes below this line; the footer lives under it
FOOTER_Y = 38
MAX_PDF_BYTES = 20 * 1024 * 1024
PLANNER_YEAR = 2027
WEEKDAYS_SUN = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]

STYLES = {
    "A": {"name": "Clean Accent", "page": None, "accent": "#2f7d78", "bar": "#e6f2f1", "line": "#c9d3d6",
          "weekend": "#f1f6f6", "ink": "#1f2933", "muted": "#5f6b73", "faded": "#87939a", "on_accent": "#ffffff",
          "on_accent_soft": "#d3e8e6", "round": False, "boxes": None, "cell": "#c9d3d6"},
    "B": {"name": "Soft Pastel", "page": "#fffaf3", "accent": "#c4657a", "bar": None, "line": "#e2cfc5",
          "weekend": "#fcebea", "ink": "#3d2c3e", "muted": "#7b6b78", "faded": "#9c8790", "on_accent": "#ffffff",
          "on_accent_soft": "#ffffff", "round": True, "boxes": ["#fbe3e1", "#ece6f6", "#e8f0e3"],
          "cell": "#e6d3ca", "pill": "#e8f0e3", "header": "#fbe3e1", "lavender": "#ece6f6"},
}


def style_for(spec):
    """Style B for the ADHD Planners niche, Style A for everything else (or the spec's own choice)."""
    if spec.get("style") in STYLES:
        return spec["style"]
    return "B" if spec.get("niche") == "ADHD Planners Agent" else "A"


# ---- text: Windows-1252 encoding and real Helvetica widths -----------------------------------------------
# The fonts use WinAnsi (Windows-1252), which HAS curly quotes, en/em dashes, bullets and the ellipsis.
# Anything it does not have becomes the closest plain text: a PDF never shows "?" for a dash or quote.
_PDF_SUBS = {"‐": "-", "‑": "-", "‒": "-", "⁃": "-", "−": "-", " ": " ",
             " ": " ", " ": " ", "​": "", "→": "->", "←": "<-", "≤": "<=",
             "≥": ">=", "∑": "Sum", "Σ": "Sum", "✓": "v", "✔": "v", "★": "*",
             "☆": "*", "≈": "~", "≠": "!="}

_HELVETICA = (
    "278 278 355 556 556 889 667 191 333 333 389 584 278 333 278 278 556 556 556 556 556 556 556 556 556 "
    "556 278 278 584 584 584 556 1015 667 667 722 722 667 611 778 722 278 500 667 556 833 722 778 667 778 "
    "722 667 611 722 667 944 667 667 611 278 278 278 469 556 333 556 556 500 556 556 278 556 556 222 222 "
    "500 222 833 556 556 556 556 333 500 278 556 500 722 500 500 500 334 260 334 584 634 744 556 222 556 "
    "333 1000 556 556 333 1000 667 333 1000 556 611 556 556 222 222 333 333 350 556 1000 333 1000 500 333 "
    "944 556 500 667 278 333 556 556 556 556 260 556 333 737 370 556 584 333 737 333 400 549 333 333 333 "
    "576 537 278 333 333 365 556 834 834 834 611 667 667 667 667 667 667 1000 722 667 667 667 667 278 278 "
    "278 278 722 722 778 778 778 778 778 584 778 722 722 722 722 667 667 611 556 556 556 556 556 556 889 "
    "500 556 556 556 556 278 278 278 278 556 556 556 556 556 556 556 549 611 556 556 556 556 500 556 500 ")
_HELVETICA_BOLD = (
    "278 333 474 556 556 889 722 238 333 333 389 584 278 333 278 278 556 556 556 556 556 556 556 556 556 "
    "556 333 333 584 584 584 611 975 722 722 722 722 667 611 778 722 278 556 722 611 833 722 778 667 778 "
    "722 667 611 722 667 944 667 667 611 333 278 333 584 556 333 556 611 556 611 556 333 611 611 278 278 "
    "556 278 889 611 611 611 611 389 556 333 611 556 778 556 556 500 389 280 389 584 722 744 556 278 556 "
    "500 1000 556 556 333 1000 667 333 1000 556 611 556 556 278 278 500 500 350 556 1000 333 1000 556 333 "
    "944 556 500 667 278 333 556 556 556 556 280 556 333 737 370 556 584 333 737 333 400 549 333 333 333 "
    "576 556 278 333 333 365 556 834 834 834 611 722 722 722 722 722 722 1000 722 667 667 667 667 278 278 "
    "278 278 722 722 778 778 778 778 778 584 778 722 722 722 722 667 667 611 556 556 556 556 556 556 889 "
    "556 556 556 556 556 278 278 278 278 611 611 611 611 611 611 611 549 611 611 611 611 611 556 611 556 ")
_WIDTHS = ([int(n) for n in _HELVETICA.split()], [int(n) for n in _HELVETICA_BOLD.split()])   # chars 32..255
# Resolve embedded-face metrics only when drawing. Import-only workflow steps
# (encryption, state restore) do not need the font asset directory.


def _one_char(ch):
    ch = _PDF_SUBS.get(ch, ch)
    try:
        ch.encode("cp1252")
        return ch
    except UnicodeEncodeError:
        return unicodedata.normalize("NFKD", ch).encode("ascii", "ignore").decode()    # unknown symbols are dropped, never shown as "?"


_KNOWN_CHARS = {}       # every character is looked at once per process, not once per word it stands in


def _winansi(s):
    s = str(s)
    if s.isascii():
        return s
    for ch in set(s) - _KNOWN_CHARS.keys():
        _KNOWN_CHARS[ch] = _one_char(ch)
    return "".join([_KNOWN_CHARS[ch] for ch in s])


def _pdf_text(s):
    s = _winansi(s).encode("cp1252").decode("latin-1")   # one byte per character, as the PDF expects
    return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


@functools.lru_cache(maxsize=2)
def _byte_widths(bold):
    return (556,) * 32 + tuple(pdf_fonts.face(bold)['widths'])


def text_width(s, size, bold=False, spacing=0.0):
    """Width in points, from the real Helvetica / Helvetica-Bold character widths."""
    table = _byte_widths(bool(bold))
    data = _winansi(s).encode("cp1252")
    return sum([table[b] for b in data]) * size / 1000.0 + spacing * len(data)


_TEXT_OP = re.compile(r"BT /(F[12]) ([\d.]+) Tf ([\d.-]+) ([\d.-]+) Td \((.*)\) Tj ET$")
_URL_START = re.compile(r"https?://\S+$")
_URL_PART = re.compile(r"[A-Za-z0-9._~:/?#\[\]@!$&'*+,;=%-]+$")


def _printed_urls(ops):
    """[(op index, full url, rect)] for every http(s) address printed on a page as text.

    A long address that wrap_text split goes on in the very next text lines: a line is a continuation when the
    line before it was long (>= 30 characters, it was wrapped), it has no spaces and only URL characters, and it
    sits at the same x just below."""
    texts = []
    for i, op in enumerate(ops):
        m = _TEXT_OP.match(op)
        if m:
            raw = m[5].replace("\\(", "(").replace("\\)", ")").replace("\\\\", "\\")
            texts.append((i, m[1], float(m[2]), float(m[3]), float(m[4]), raw))
    found, k = [], 0
    while k < len(texts):
        i, font, size, x, y, raw = texts[k]
        if not _URL_START.match(raw):
            k += 1
            continue
        url, last, j = raw, raw, k + 1
        while j < len(texts):
            _i, f2, s2, x2, y2, nxt = texts[j]
            if (len(last) >= 30 and f2 == font and s2 == size and abs(x2 - x) < 0.5 and y2 < y
                    and _URL_PART.match(nxt)):
                url, last, j = url + nxt, nxt, j + 1
            else:
                break
        width = max(text_width(t[5], size, font == "F2") for t in texts[k:j])
        found.append((i, url, (x, texts[j - 1][4] - 2, x + width, y + size)))
        k = j
    return found


def wrap_text(s, size, max_width, bold=False, spacing=0.0):
    words, lines, cur = _winansi(s).split(), [], ""
    for w in words:
        trial = f"{cur} {w}".strip()
        if cur and text_width(trial, size, bold, spacing) > max_width:
            lines.append(cur)
            cur = w
        else:
            cur = trial
    if cur:
        lines.append(cur)
    out = []
    for line in lines or [""]:       # a single very long word is split rather than cut off
        while text_width(line, size, bold, spacing) > max_width and len(line) > 1:
            n = len(line) - 1
            while n > 1 and text_width(line[:n], size, bold, spacing) > max_width:
                n -= 1
            out.append(line[:n])
            line = line[n:]
        out.append(line)
    return out


def wrap_counted(s, size, max_width, bold=False):
    """wrap_text, and no line longer than max_width / (size / 2) characters.

    Q1-0B: the deep QA's quick check (product_qa_deep, no PDF library) guesses a line's width as
    characters x size x 0.5. A full-width sentence of narrow letters really fits but was flagged
    "outside safe margin" and the pack stopped (a 2027 self-care planner's 'Who it is for' step). Only
    such long lines wrap a few words earlier; every other line is exactly as before."""
    cap = max(1, int(max_width / (size * 0.5)))
    lines = wrap_text(s, size, max_width, bold)
    if all(len(line) <= cap for line in lines):
        return lines
    out = []                                             # both limits at once, so no single word stands alone
    for word in " ".join(lines).split():
        trial = f"{out[-1]} {word}" if out else word
        if out and len(trial) <= cap and text_width(trial, size, bold) <= max_width:
            out[-1] = trial
        else:
            out.append(word)
    return out


def fit_text(s, size, max_width, bold=False, max_lines=1, min_size=None, spacing=0.0):
    """Shrink (down to min_size) until the text wraps into max_lines. Never cuts: if it still does not
    fit, ALL the lines are returned. Returns (lines, size)."""
    min_size = min_size or size
    while True:
        lines = wrap_text(s, size, max_width, bold, spacing)
        if len(lines) <= max_lines or size <= min_size:
            return lines, size
        size = max(min_size, round(size - 0.5, 1))


def _rgb(color):
    if isinstance(color, (tuple, list)):
        return color
    color = color.lstrip("#")
    return tuple(int(color[i:i + 2], 16) / 255 for i in (0, 2, 4))


def _c(color, stroke=False):
    r, g, b = _rgb(color)
    return f"{r:.3f} {g:.3f} {b:.3f} {'RG' if stroke else 'rg'}"


MIN_CONTRAST = 4.5        # WCAG AA for normal text (CVA-2: every word on a page must be readable)
MIN_CONTRAST_LARGE = 3.0  # text of 14pt and up


def _lum(rgb):
    def lin(c):
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = rgb
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def contrast(a, b):
    la, lb = sorted((_lum(_rgb(a)), _lum(_rgb(b))), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def readable(color, under, size=11):
    """The text colour, moved toward black (or white on a dark fill) in small steps, keeping its hue,
    until it reaches WCAG AA against the colour under it. A colour that already passes is unchanged."""
    need = MIN_CONTRAST_LARGE if size >= 14 else MIN_CONTRAST
    rgb = tuple(float(c) for c in _rgb(color))
    if contrast(rgb, under) >= need:
        return color
    target = 0.0 if _lum(_rgb(under)) > 0.18 else 1.0
    for step in range(1, 21):
        t = step / 20
        moved = tuple(c + (target - c) * t for c in rgb)
        if contrast(moved, under) >= need:
            return tuple(round(c, 3) for c in moved)
    return (target, target, target)


NOTES_GAP = 0.18          # share of the page height left blank before a Notes area is added
NOTES_BOTTOM = 64         # pt: the Notes lines stop above the footer
_LOW_TEXT = re.compile(r"Tf [\d.-]+ ([\d.-]+) Td")
_LOW_PATH = re.compile(r"[\d.-]+ ([\d.-]+) (?:m|l)\b")
_LOW_RECT = re.compile(r"[\d.-]+ ([\d.-]+) [\d.-]+ ([\d.-]+) re\b")


def lowest_point(ops):
    """The lowest y (above the footer zone, y > 50) that the page's text, lines and boxes reach."""
    ys = _drawn_ys(ops)
    return min(ys) if ys else None


def _drawn_ys(ops):
    ys = []
    for op in ops:
        ys += [float(v) for v in _LOW_TEXT.findall(op)] + [float(v) for v in _LOW_PATH.findall(op)]
        for y, h in _LOW_RECT.findall(op):
            if abs(float(h)) < 700:                 # a full-page background is not content
                ys += [float(y), float(y) + float(h)]
    return sorted(y for y in ys if y > 50)


def blank_gap(ops, page_h):
    """(top, bottom) of the tallest stretch of the page with nothing drawn across it, between the top
    content and the footer zone; None when the page has no content."""
    ys = _drawn_ys(ops)
    if not ys:
        return None
    best = (ys[0], NOTES_BOTTOM - 20)                   # under the lowest drawing
    for lower, upper in zip(ys, ys[1:]):
        if upper - lower > best[0] - best[1]:
            best = (upper, lower)
    return best


MIN_LABEL = 7.0           # pt: day numbers and weekday letters are never printed smaller (CVA-2)


def label_size(s, size):
    """Short labels (day numbers, weekday letters: 3 characters or fewer) are at least MIN_LABEL pt so a
    printed mini calendar stays readable; longer text keeps the size its layout fitted."""
    return MIN_LABEL if size < MIN_LABEL and len(str(s).strip()) <= 3 else size


class Pdf:
    """A tiny PDF writer: text, lines, boxes, filled and rounded shapes. The footer with 'Page X of N'
    is added to every page when the file is saved (only then is N known)."""

    def __init__(self, size, footer=None, style=None):
        self.size = size
        self.w, self.h = PAGE_SIZES[size]
        self.pages = []
        # Assemblers can supply finished page operators through pages. Keep
        # those drawings intact; automatic notes/footers belong to pages drawn
        # by this writer. Retaining the lists also prevents object-id reuse.
        self._authored_pages = {}
        self.footer = footer
        self.style_key = style if style in STYLES else None
        self.style = STYLES.get(style) if isinstance(style, str) else style
        self._fills = []          # per page: [(x0, y0, x1, y1, colour)] in paint order
        self._current = None      # the page being finished in save() (notes / footer), else the last page
        self.footer_from = 1      # first page that gets the footer (a framed cover page can skip it)
        self.auto_notes = True    # CVA-2: a page left more than NOTES_GAP blank gets a ruled Notes area

    def new_page(self):
        self.pages.append([])
        self._authored_pages[id(self.pages[-1])] = self.pages[-1]
        while len(self._fills) < len(self.pages):
            self._fills.append([])
        if self.style and self.style.get("page"):
            self.fill(0, 0, self.w, self.h, self.style["page"])

    def _note_fill(self, x, y, w, h, color):
        while len(self._fills) < len(self.pages):
            self._fills.append([])
        if self.pages and color:
            self._fills[len(self.pages) - 1].append((min(x, x + w), min(y, y + h), max(x, x + w), max(y, y + h),
                                                     _rgb(color)))

    def under(self, x, y):
        """The colour painted under the point (x, y) on the current page (white paper when nothing is)."""
        colour = (1.0, 1.0, 1.0)
        index = self._current if getattr(self, "_current", None) is not None else len(self.pages) - 1
        fills = self._fills[index] if 0 <= index < len(self._fills) else []
        for x0, y0, x1, y1, c in fills:
            if x0 - 1 <= x <= x1 + 1 and y0 - 1 <= y <= y1 + 1:
                colour = c
        return colour

    def text(self, x, y, s, size=11, bold=False, color=None, spacing=0):
        size = label_size(s, size)
        ops = self.pages[-1]
        # faded day numbers of the next / last month in a calendar are inactive on purpose: kept as drawn
        if not re.fullmatch(r"\d{1,2}", str(s).strip()):
            color = readable(color or (0.0, 0.0, 0.0), self.under(x, y), size) if color else color
        if color:
            ops.append(_c(color))
        if spacing:
            ops.append(f"{spacing:g} Tc")
        ops.append(f"BT /{'F2' if bold else 'F1'} {size:g} Tf {x:.1f} {y:.1f} Td ({_pdf_text(s)}) Tj ET")
        if spacing:
            ops.append("0 Tc")
        if color:
            ops.append("0 g")

    def text_right(self, x_right, y, s, size=11, bold=False, color=None, spacing=0):
        size = label_size(s, size)
        self.text(x_right - text_width(s, size, bold, spacing) + spacing, y, s, size, bold, color, spacing)

    def text_center(self, x_mid, y, s, size=11, bold=False, color=None, spacing=0):
        size = label_size(s, size)
        self.text(x_mid - (text_width(s, size, bold, spacing) - spacing) / 2, y, s, size, bold, color, spacing)

    def line(self, x1, y1, x2, y2, gray=0.7, color=None, width=0.6):
        stroke = _c(color, True) if color else f"{gray} G"
        self.pages[-1].append(f"{stroke} {width:g} w {x1:.1f} {y1:.1f} m {x2:.1f} {y2:.1f} l S 0 G")

    def box(self, x, y, size=10, color=None, width=0.8):
        stroke = _c(color, True) if color else "0.3 G"
        self.pages[-1].append(f"{stroke} {width:g} w {x:.1f} {y:.1f} {size:g} {size:g} re S 0 G")

    def rect(self, x, y, w, h, gray=0.7, color=None, width=0.6):
        stroke = _c(color, True) if color else f"{gray} G"
        self.pages[-1].append(f"{stroke} {width:g} w {x:.1f} {y:.1f} {w:.1f} {h:.1f} re S 0 G")

    def fill(self, x, y, w, h, color):
        self._note_fill(x, y, w, h, color)
        self.pages[-1].append(f"{_c(color)} {x:.1f} {y:.1f} {w:.1f} {h:.1f} re f 0 g")

    def _paint(self, path, fill, stroke, width):
        paint = "B" if fill and stroke else ("f" if fill else "S")
        pre = (_c(fill) + " " if fill else "") + (_c(stroke, True) + f" {width:g} w " if stroke else "")
        self.pages[-1].append(f"{pre}{path} {paint} 0 g 0 G")

    def round_rect(self, x, y, w, h, r, fill=None, stroke=None, width=0.8):
        r = max(0.0, min(r, w / 2, h / 2))
        if fill:
            self._note_fill(x, y, w, h, fill)
        k = 0.5523 * r
        p = (f"{x + r:.1f} {y:.1f} m {x + w - r:.1f} {y:.1f} l "
             f"{x + w - r + k:.1f} {y:.1f} {x + w:.1f} {y + r - k:.1f} {x + w:.1f} {y + r:.1f} c "
             f"{x + w:.1f} {y + h - r:.1f} l "
             f"{x + w:.1f} {y + h - r + k:.1f} {x + w - r + k:.1f} {y + h:.1f} {x + w - r:.1f} {y + h:.1f} c "
             f"{x + r:.1f} {y + h:.1f} l "
             f"{x + r - k:.1f} {y + h:.1f} {x:.1f} {y + h - r + k:.1f} {x:.1f} {y + h - r:.1f} c "
             f"{x:.1f} {y + r:.1f} l {x:.1f} {y + r - k:.1f} {x + r - k:.1f} {y:.1f} {x + r:.1f} {y:.1f} c h")
        self._paint(p, fill, stroke, width)

    def circle(self, cx, cy, r, fill=None, stroke=None, width=0.8):
        self.round_rect(cx - r, cy - r, 2 * r, 2 * r, r, fill, stroke, width)

    def _draw_footer(self, number, total):
        st = self.style or STYLES["A"]
        right = f"Page {number} of {total}"
        self.line(MARGIN, 49, self.w - MARGIN, 49, color=st["line"], width=0.6)
        self.text_right(self.w - MARGIN, FOOTER_Y, right, 8, color=st["muted"])
        room = self.w - 2 * MARGIN - text_width(right, 8) - 24
        lines, size = fit_text(self.footer, 8, room, max_lines=1, min_size=8)
        for i, line in enumerate(lines[:2] if len(lines) <= 2 else lines):
            self.text(MARGIN, FOOTER_Y + 4 * (len(lines) - 1) - 8 * i, line, size, color=st["muted"])

    def _add_notes(self):
        """CVA-2: buyers see half-blank pages as 'unfinished'. A page (not the cover) whose drawing ends
        more than NOTES_GAP of the page height above the footer gets a quiet ruled Notes area there: real
        writing space, nothing invented. Pages with pictures are left as they are."""
        for number, ops in enumerate(self.pages, 1):
            if id(ops) not in self._authored_pages:
                continue
            if number < 2 or not any(" Tj ET" in op for op in ops) or any(op.endswith(" Do") for op in ops):
                continue
            texts = sum(" Tj ET" in op for op in ops)
            shapes = sum(bool(re.search(r" (?:l|re|h) [SfB]\b", op)) for op in ops)
            if texts <= 4 and shapes < 8:
                continue                        # an almost empty page stays visible to the Truth Checker
            gap = blank_gap(ops, self.h)
            if gap is None or gap[0] - gap[1] < NOTES_GAP * self.h:
                continue
            st = self.style or STYLES["A"]
            saved, self.pages = self.pages, [ops]
            self._current = number - 1          # colours under the text: this page's own fills
            try:
                top, bottom = gap[0] - 30, max(NOTES_BOTTOM, gap[1] + 26)
                self.text(MARGIN, top, "Notes", 9, bold=True, color=st.get("muted", (0.35, 0.35, 0.35)))
                y = top - 22
                while y >= bottom:
                    self.line(MARGIN, y, self.w - MARGIN, y, color=st.get("line", (0.8, 0.8, 0.8)), width=0.5)
                    y -= 22
            finally:
                self.pages, self._current = saved, None

    def headings(self):
        """[(largest bold text of the page, page index)]: bookmarks for builders that name none."""
        found = []
        for index, ops in enumerate(self.pages):
            candidates = []
            for op in ops:
                match = re.search(r'BT /F2 ([\d.]+) Tf [\d.-]+ ([\d.-]+) Td \((.*?)\) Tj ET', op)
                if match and float(match[1]) >= 14:
                    candidates.append((float(match[2]), match[3]))
            heading = max(candidates)[1] if candidates else 'Page ' + str(index + 1)
            found.append((heading.replace('\\(', '(').replace('\\)', ')'), index))
        return found

    def save(self, path, title="", meta=None, outlines=None, page_links=None):
        """page_links = [(page index, (x0, y0, x1, y1), target page index)]: extra tap areas inside the file."""
        if self.footer is None:
            self.footer = f'{title or "Personal records"} · {self.size} · for personal use'
        if self.auto_notes:
            self._add_notes()
        if self.footer:
            for i, ops in enumerate(self.pages, 1):
                if i < self.footer_from or id(ops) not in self._authored_pages:
                    continue
                saved, self.pages, self._current = self.pages, [ops], i - 1
                self._draw_footer(i, len(saved))
                self.pages, self._current = saved, None
        objs = [None, None, None, None]
        kids = []
        page_obj_ids = []
        for ops in self.pages:
            stream = "\n".join(ops).encode("latin-1")
            objs.append(b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream")
            content_id = len(objs)
            page_obj_id = content_id + 1
            objs.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {self.w} {self.h}] "
                        f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {content_id} 0 R >>")
            page_obj_ids.append(page_obj_id)
            kids.append(f"{page_obj_id} 0 R")
        objs[1] = f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {len(kids)} >>"

        # Older format builders already draw a contents list on their cover.
        # Infer real page headings when the builder has not supplied bookmarks.
        if outlines is None and len(self.pages) > 1:
            outlines = self.headings()

        # Outlines (bookmarks)
        outline_items = []
        if outlines:
            for item in outlines:
                if isinstance(item, (tuple, list)) and len(item) == 2:
                    t_name, p_idx = item
                elif isinstance(item, str):
                    t_name, p_idx = item, len(outline_items)
                else:
                    continue
                if 0 <= p_idx < len(page_obj_ids):
                    outline_items.append((str(t_name), page_obj_ids[p_idx]))

        if outline_items:
            outlines_id = len(objs) + 1
            objs[0] = f"<< /Type /Catalog /Pages 2 0 R /Outlines {outlines_id} 0 R >>"
            first_item_id = outlines_id + 1
            last_item_id = outlines_id + len(outline_items)
            objs.append(f"<< /Type /Outlines /First {first_item_id} 0 R /Last {last_item_id} 0 R /Count {len(outline_items)} >>")
            for idx, (item_title, target_page_id) in enumerate(outline_items):
                curr_id = outlines_id + 1 + idx
                parts = [f"/Title ({_pdf_text(item_title)})", f"/Parent {outlines_id} 0 R"]
                if idx > 0:
                    parts.append(f"/Prev {curr_id - 1} 0 R")
                if idx < len(outline_items) - 1:
                    parts.append(f"/Next {curr_id + 1} 0 R")
                parts.append(f"/Dest [{target_page_id} 0 R /Fit]")
                objs.append(f"<< {' '.join(parts)} >>")
        else:
            objs[0] = "<< /Type /Catalog /Pages 2 0 R >>"

        # The cover already has an exact page index. Make each printed Page/Pages
        # label clickable without inserting pages or changing existing file facts.
        for page_index, ops in enumerate(self.pages[:2]):
            links = []
            for op in ops:
                match = re.search(r'BT /F[12] ([\d.]+) Tf ([\d.-]+) ([\d.-]+) Td \((Pages? (\d+)(?:-\d+)?)\) Tj', op)
                if not match:
                    continue
                size, x, y = map(float, match.groups()[:3])
                target = int(match[5]) - 1
                if 0 <= target < len(page_obj_ids):
                    width = text_width(match[4], size)
                    objs.append(f'<< /Type /Annot /Subtype /Link /Rect [{x:g} {y - 2:g} {x + width:g} {y + size:g}] '
                                f'/Border [0 0 0] /Dest [{page_obj_ids[target]} 0 R /Fit] >>')
                    links.append(f'{len(objs)} 0 R')
            # Existing cover lists in the specialized builders contain section
            # names instead of printed page numbers. Link them to actual headings.
            if page_index == 0:
                for op in ops:
                    match = re.search(r'BT /F[12] ([\d.]+) Tf ([\d.-]+) ([\d.-]+) Td \((.*?)\) Tj ET', op)
                    if not match:
                        continue
                    label = match[4].replace('\\(', '(').replace('\\)', ')')
                    words = {w.rstrip('s') for w in re.findall(r'[a-z]{4,}', label.lower())} - {'planner', 'page', 'personal', 'pack', 'sample'}
                    targets = []
                    for heading, target_page_id in outline_items[1:]:
                        target_words = {w.rstrip('s') for w in re.findall(r'[a-z]{4,}', heading.lower())}
                        overlap = len(words & target_words)
                        if overlap:
                            targets.append((overlap, target_page_id))
                    if not targets:
                        continue
                    size, x, y = map(float, match.groups()[:3])
                    target_page_id = max(targets, key=lambda item: (item[0], -item[1]))[1]
                    objs.append(f'<< /Type /Annot /Subtype /Link /Rect [{x:g} {y - 2:g} {x + text_width(label, size):g} {y + size:g}] '
                                f'/Border [0 0 0] /Dest [{target_page_id} 0 R /Fit] >>')
                    links.append(f'{len(objs)} 0 R')
            if links:
                page_id = page_obj_ids[page_index]
                objs[page_id - 1] = objs[page_id - 1][:-2] + f" /Annots [{' '.join(links)}] >>"

        by_page = {}
        for page_index, rect, target in page_links or ():
            if 0 <= page_index < len(page_obj_ids) and 0 <= target < len(page_obj_ids):
                objs.append(f'<< /Type /Annot /Subtype /Link /Rect [{" ".join(f"{v:.1f}" for v in rect)}] '
                            f'/Border [0 0 0] /Dest [{page_obj_ids[target]} 0 R /Fit] >>')
                by_page.setdefault(page_index, []).append(f"{len(objs)} 0 R")
        for page_index, refs in by_page.items():
            page_id = page_obj_ids[page_index]
            page = objs[page_id - 1]
            objs[page_id - 1] = (page.replace(" /Annots [", " /Annots [" + " ".join(refs) + " ", 1)
                                 if " /Annots [" in page else page[:-2] + f" /Annots [{' '.join(refs)}] >>")

        # Q1-0B: a web link printed on a page (wrap_text may split a long one over several lines) becomes ONE
        # clickable link carrying the whole address, so a buyer can tap it and the file holds the full link.
        for page_index, ops in enumerate(self.pages):
            uri_links = []
            for start, url, rect in _printed_urls(ops):
                objs.append(f"<< /Type /Annot /Subtype /Link /Rect [{rect[0]:g} {rect[1]:g} {rect[2]:g} {rect[3]:g}] "
                            f"/Border [0 0 0] /A << /S /URI /URI ({_pdf_text(url)}) >> >>")
                uri_links.append(f"{len(objs)} 0 R")
            if uri_links and page_index < len(page_obj_ids):
                page_id = page_obj_ids[page_index]
                page = objs[page_id - 1]
                if " /Annots [" in page:
                    objs[page_id - 1] = page.replace(" /Annots [", " /Annots [" + " ".join(uri_links) + " ", 1)
                else:
                    objs[page_id - 1] = page[:-2] + f" /Annots [{' '.join(uri_links)}] >>"

        objs[2] = pdf_fonts.embed(objs, False)
        objs[3] = pdf_fonts.embed(objs, True)

        # Document Information dictionary
        meta_dict = meta if isinstance(meta, dict) else {}
        doc_title = meta_dict.get("Title") if meta_dict.get("Title") is not None else title
        doc_author = meta_dict.get("Author", "Chilli Gavva")
        doc_subject = meta_dict.get("Subject", "")
        doc_keywords = meta_dict.get("Keywords", "")
        if isinstance(doc_keywords, (list, tuple)):
            doc_keywords = ", ".join(str(k) for k in doc_keywords)
        doc_creator = meta_dict.get("Creator", "Chilli Gavva robot")

        info_entries = [
            "/Producer (Chilli Gavva Product Builder)",
            f"/Title ({_pdf_text(doc_title)})",
            f"/Author ({_pdf_text(doc_author)})",
            f"/Creator ({_pdf_text(doc_creator)})",
            f"/ChilliStyle ({self.style_key or 'none'})",
            '/ChilliPrint (X23)',
        ]
        if doc_subject:
            info_entries.append(f"/Subject ({_pdf_text(doc_subject)})")
        if doc_keywords:
            info_entries.append(f"/Keywords ({_pdf_text(doc_keywords)})")

        objs.append(f"<< {' '.join(info_entries)} >>")
        out, offsets = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n"), []
        for i, obj in enumerate(objs, 1):
            offsets.append(len(out))
            out += f"{i} 0 obj\n".encode() + (obj if isinstance(obj, bytes) else obj.encode("latin-1")) + b"\nendobj\n"
        xref = len(out)
        out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
        out += b"".join(f"{o:010d} 00000 n \n".encode() for o in offsets)
        out += (f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R /Info {len(objs)} 0 R >>\n"
                f"startxref\n{xref}\n%%EOF\n").encode()
        if len(out) > MAX_PDF_BYTES:
            raise ValueError('Printable PDF exceeds the file size cap')
        with open(path, "wb") as f:
            f.write(bytes(out))


def simple_cover(pdf, title, subtitle, inside, colors, owner_label="This pack belongs to"):
    """CVA-2: one shared cover page for the simple printable packs: the title and subtitle sit INSIDE the
    colour band (never half on, half off), then the real list of what is inside and a name line, so the
    first page looks finished. `inside` lists the pack's own sections; `colors` has soft/ink/accent/
    muted/line."""
    w, h = pdf.w, pdf.h
    room = w - 2 * MARGIN - 48
    lines, size = fit_text(title, 30, room, bold=True, max_lines=3, min_size=18)
    band_h = 44 + len(lines) * size * 1.25 + (34 if subtitle else 6)
    band_y = h - 60 - band_h
    pdf.fill(MARGIN, band_y, w - 2 * MARGIN, band_h, colors["soft"])
    pdf.fill(MARGIN, band_y, 6, band_h, colors["accent"])
    y = h - 60 - 30 - size * 0.75
    for line in lines:
        pdf.text_center(w / 2, y, line, size, bold=True, color=colors["ink"])
        y -= size * 1.25
    if subtitle:
        pdf.text_center(w / 2, y - 6, subtitle, 15, color=colors["accent"])
    y = band_y - 48
    if inside:
        pdf.text(MARGIN, y, "WHAT'S INSIDE", 10, bold=True, color=colors["accent"], spacing=1.0)
        y -= 26
        for item in inside[:12]:
            pdf.circle(MARGIN + 4, y + 3.5, 2.2, fill=colors["accent"])
            pdf.text(MARGIN + 16, y, item, 12, color=colors["ink"])
            pdf.line(MARGIN + 16, y - 8, w - MARGIN, y - 8, color=colors["line"], width=0.4)
            y -= 26
    # the name block sits at the foot of the page, in a soft panel, so the cover never ends half-way
    box_y, box_h = 76, 96
    pdf.fill(MARGIN, box_y, w - 2 * MARGIN, box_h, colors["soft"])
    pdf.fill(MARGIN, box_y, 6, box_h, colors["accent"])
    pdf.text(MARGIN + 22, box_y + box_h - 28, owner_label.upper(), 10, bold=True, color=colors["accent"], spacing=1.0)
    pdf.line(MARGIN + 22, box_y + 26, w - MARGIN - 22, box_y + 26, color=colors["muted"], width=0.8)


def pdf_style(path):
    """'A' or 'B' as written by Pdf.save, or None for older files."""
    try:
        with open(path, "rb") as f:
            m = re.search(rb"/ChilliStyle \((\w+)\)", f.read())
        return m.group(1).decode() if m and m.group(1).decode() in STYLES else None
    except OSError:
        return None


# ---- page headers -------------------------------------------------------------------------------------
def _header(pdf, title, subtitle="", right=None):
    """Title band (Style A) or soft title (Style B). Returns the y where the content starts."""
    st, w, h = pdf.style, pdf.w, pdf.h
    room = w - 2 * MARGIN - (170 if right else 0)
    lines, size = fit_text(title, 26, room, True, max_lines=2, min_size=18)
    y = h - 30 - size
    title_ys = [y - i * size * 1.3 for i in range(len(lines))]
    y = title_ys[-1]
    subs = wrap_text(subtitle, 10.5, room)[:3] if subtitle else []
    sub_ys = [y - 18 - 13 * i for i in range(len(subs))]
    bottom = (sub_ys[-1] if subs else y) - 20
    if st["round"]:
        title_color, sub_color = st["accent"], st["muted"]
    else:
        pdf.fill(0, bottom, w, h - bottom, st["accent"])
        title_color, sub_color = st["on_accent"], st["on_accent_soft"]
    for line, yy in zip(lines, title_ys):
        pdf.text(MARGIN, yy, line, size, True, title_color)
    for line, yy in zip(subs, sub_ys):
        pdf.text(MARGIN, yy, line, 10.5, False, sub_color)
    if right == "date_energy":
        _date_energy(pdf, title_ys[0])
    return bottom - (20 if st["round"] else 22)


def _date_energy(pdf, y_top):
    st, x_r = pdf.style, pdf.w - MARGIN
    if st["round"]:
        pdf.round_rect(x_r - 168, y_top - 16, 168, 30, 15, fill=st["lavender"])
        ink = st["ink"]
        y1 = y2 = y_top - 4
        x_date, x_energy = x_r - 156, x_r - 82
    else:
        ink = st["on_accent"]
        y1, y2 = y_top + 4, y_top - 18
        x_date, x_energy = x_r - 150, x_r - 150
    pdf.text(x_date, y1, "Date", 9.5, color=ink)
    pdf.line(x_date + 24, y1 - 2, x_date + (66 if st["round"] else 150), y1 - 2, color=ink, width=0.6)
    if st["round"]:
        pdf.text(x_energy, y2, "Energy", 9.5, color=ink)
        cx = x_energy + 36
    else:
        pdf.text(x_energy + 46, y2, "Energy", 9.5, color=ink)
        cx = x_energy + 86
    for i in range(5):
        pdf.circle(cx + 3 + i * 8.5, y2 + 3, 2.6, stroke=ink, width=0.6)


# ---- blocks: one section = heading + rows; the layout places them in 1 or 2 columns ------------------------
ROW = 20
GAP = 14


def _grid_section(sec):
    """Accept explicit grids and the existing habit-table specs without changing their files."""
    columns = sec.get("columns") or []
    habit_table = (sec.get("type") == "table" and len(columns) > 1
                   and str(columns[0]).lower().startswith("habit")
                   and all(re.fullmatch(r"(?:[1-9]|[12][0-9]|3[01]|mon|tue|wed|thu|fri|sat|sun)",
                                        str(label), re.I) for label in columns[1:]))
    if sec.get("type") == "grid" or habit_table:
        if not columns:
            days = max(1, min(31, int(sec.get("days") or 7)))
            columns = ["Habit"] + [str(day) for day in range(1, days + 1)]
        return {**sec, "type": "grid", "columns": columns}
    return sec


def _grid_widths(width, labels):
    name_width = max(90, width * .25)
    return [name_width] + [(width - name_width) / max(1, len(labels) - 1)] * (len(labels) - 1)


class _Block:
    def __init__(self, sec, index, style, colw):
        self.sec, self.index, self.st = sec, index, style
        self.round = style["round"]
        self.pad_x = 12 if self.round else 0
        self.pad_top = 12 if self.round else 0
        self.pad_bottom = 10 if self.round else 2
        self.inner = colw - 2 * self.pad_x
        self.heading = (sec.get("heading") or "").upper()
        self.head_lines, self.head_size = (fit_text(self.heading, 11, self.inner - (0 if self.round else 16), True,
                                                    max_lines=2, min_size=10.5, spacing=0.9)
                                           if self.heading else ([], 11))
        self.head_h = (13 * len(self.head_lines) + (8 if self.round else 16)) if self.head_lines else 0
        self.rows = self._rows()
        self.grow_kind = "line"     # a growing box gets WRITING LINES, never extra checkboxes or rows
        self.needs_label = sec.get("type") not in ("lines", "notes", None)
        self.column = sec.get("column")

    def _rows(self):
        sec, iw = self.sec, self.inner
        stype, items, count = sec.get("type"), sec.get("items") or [], int(sec.get("count") or 3)
        rows = []
        if stype == "checklist" and items:
            for item in items:
                lines = wrap_text(item, 10.5, iw - 18)
                rows.append(("check", lines, ROW + 12.5 * (len(lines) - 1)))
        elif stype == "checkboxes":
            rows = [("checkbox", None, ROW)] * count
        elif stype == "schedule" and items:
            for item in items:
                lines = wrap_text(item, 9.5, 92, True)
                rows.append(("sched", lines, ROW + 11.5 * (len(lines) - 1)))
        elif stype == "numbered":
            for i, item in enumerate(items, 1):
                lines = wrap_counted(item, 10.5, iw - 20)
                rows.append(("num", (i, lines), ROW + 12.5 * (len(lines) - 1)))
        elif stype == "index":
            for label, pages in items:
                lines = wrap_text(label, 10.5, iw - 80)
                rows.append(("index", (pages, lines), ROW + 12.5 * (len(lines) - 1)))
        elif stype == "bullets":
            for item in items:
                lines = wrap_counted(item, 10, iw - 14)
                rows.append(("bullet", lines, 6 + 12.5 * len(lines)))
        elif stype == "grid":
            labels = sec.get("columns") or ["Habit"]
            name_width = _grid_widths(iw, labels)[0]
            rows = [("grid_head", labels, 22)]
            for i in range(count):
                text = str(items[i]) if i < len(items) else ""
                lines = wrap_text(text, 10, name_width - 8)
                rows.append(("grid_row", lines, max(24, 6 + 12 * len(lines))))
        elif stype == "table":
            labels = sec.get("columns") or []
            cell_width = iw / max(1, len(labels))
            header_h = max(18, 6 + 12 * max((len(wrap_text(label, 10, cell_width - 6, True))
                                            for label in labels), default=1))
            rows = [("thead", labels, header_h)] + [("trow", labels, ROW + 1)] * count
        elif stype == "nnl":
            rows = [("nnl_head", None, 16)] + [("nnl", None, ROW)] * count
        elif stype == "blocks":
            size = min(26.0, (iw - 7 * 5) / 8)
            rows = [("blocks", size, 2 * size + 10)]
            note = sec.get("note")
            if note:
                rows += [("caption", line, 11) for line in wrap_text(note, 8, iw)]
        else:
            rows = [("line", None, ROW)] * count
        return rows

    def height(self, rows):
        return self.pad_top + self.head_h + sum(r[2] for r in rows) + self.pad_bottom

    def grow_row(self):
        return ("line", None, ROW)

    def grown(self, rows, room):
        """The rows plus writing lines down to `room`. Boxes with checkboxes, a schedule or a table keep
        exactly their own rows; below them comes a small 'Notes' label and plain lines."""
        rows = list(rows)
        if self.needs_label and self.height(rows + [("notes_label", None, 22), self.grow_row(),
                                                    self.grow_row()]) <= room:
            rows.append(("notes_label", None, 22))
        while self.height(rows + [self.grow_row()]) <= room:
            rows.append(self.grow_row())
        return rows

    def draw(self, pdf, x, y_top, colw, height, rows, cont):
        st = self.st
        ink, line_c, accent = st["ink"], st["line"], st["accent"]
        if self.round:
            pdf.round_rect(x, y_top - height, colw, height, 12, fill=st["boxes"][self.index % 3])
        y = y_top - self.pad_top
        ix = x + self.pad_x
        if self.head_lines:
            lines = self.head_lines if not cont else wrap_text(self.heading + " (CONT.)", self.head_size,
                                                               self.inner, True, 0.9)
            if not self.round:
                bar_h = 13 * len(lines) + 9
                pdf.round_rect(x, y - bar_h, colw, bar_h, 3, fill=st["bar"])
                for i, line in enumerate(lines):
                    pdf.text(ix + 8, y - 15 - 13 * i, line, self.head_size, True, accent, 0.9)
            else:
                for i, line in enumerate(lines):
                    pdf.text(ix, y - 11 - 13 * i, line, self.head_size, True, accent, 0.9)
            y -= 13 * len(lines) + (8 if self.round else 16)
        right = ix + self.inner
        for kind, data, h in rows:
            bottom = y - h
            if kind == "check":
                pdf.box(ix, y - 14, 9, ink, 0.8)
                for i, line in enumerate(data):
                    pdf.text(ix + 17, y - 13 - 12.5 * i, line, 10.5, color=ink)
                pdf.line(ix, bottom + 2, right, bottom + 2, color=line_c)
            elif kind == "checkbox":
                pdf.box(ix, y - 14, 9, ink, 0.8)
                pdf.line(ix, bottom + 2, right, bottom + 2, color=line_c)
            elif kind == "sched":
                for i, line in enumerate(data):
                    pdf.text(ix, y - 13 - 11.5 * i, line, 9.5, True, ink)
                pdf.line(ix + 100, bottom + 2, right, bottom + 2, color=line_c)
            elif kind == "num":
                number, lines = data
                pdf.text(ix, y - 13, f"{number}.", 10.5, True, accent)
                for i, line in enumerate(lines):
                    pdf.text(ix + 18, y - 13 - 12.5 * i, line, 10.5, color=ink)
                pdf.line(ix, bottom + 2, right, bottom + 2, color=line_c)
            elif kind == "index":
                pages, lines = data
                for i, line in enumerate(lines):
                    pdf.text(ix, y - 13 - 12.5 * i, line, 10.5, color=ink)
                pdf.text_right(right, y - 13, pages, 10, True, accent)
                pdf.line(ix, bottom + 2, right, bottom + 2, color=line_c)
            elif kind == "bullet":
                pdf.circle(ix + 3, y - 9.5, 1.8, fill=accent)
                for i, line in enumerate(data):
                    pdf.text(ix + 12, y - 13 - 12.5 * i, line, 10, color=ink)
            elif kind == "thead":
                cell_width = self.inner / max(1, len(data))
                for c, label in enumerate(data):
                    for line_no, line in enumerate(wrap_text(label, 10, cell_width - 6, True)):
                        pdf.text(ix + c * cell_width + 3, y - 12 - line_no * 12, line, 10, True, ink)
                pdf.line(ix, bottom + 2, right, bottom + 2, color=ink, width=0.9)
            elif kind in ("grid_head", "grid_row"):
                labels = self.sec["columns"]
                widths = _grid_widths(self.inner, labels)
                cx = ix
                for c, width in enumerate(widths):
                    pdf.rect(cx, bottom, width, h, color=line_c)
                    if kind == "grid_head":
                        pdf.text_center(cx + width / 2, y - 15, str(labels[c]), 10, True, ink)
                    elif c:
                        pdf.box(cx + (width - 9) / 2, bottom + (h - 9) / 2, 9, ink, .7)
                    else:
                        for line_no, line in enumerate(data):
                            pdf.text(cx + 4, y - 15 - line_no * 12, line, 10, color=ink)
                    cx += width
            elif kind == "nnl_head":
                third = (self.inner - 20) / 3
                for i, label in enumerate(("NOW", "NEXT", "LATER")):
                    pdf.text(ix + i * (third + 10), y - 11, label, 9, True, accent)
            elif kind == "nnl":
                third = (self.inner - 20) / 3
                for i in range(3):
                    x0 = ix + i * (third + 10)
                    pdf.line(x0, bottom + 2, x0 + third, bottom + 2, color=line_c)
            elif kind == "blocks":
                size = data
                for r in range(2):
                    for c in range(8):
                        bx = ix + c * (size + 5)
                        by = y - 4 - (r + 1) * size - r * 4
                        pdf.round_rect(bx, by, size, size, 5 if self.round else 3,
                                       fill="#ffffff" if self.round else None, stroke=accent, width=1)
            elif kind == "notes_label":
                pdf.text(ix, y - 15, "NOTES", 8.5, True, accent, 0.8)
            elif kind == "caption":
                pdf.text(ix, y - 9, data, 8, color=st["muted"])
            elif kind == "trow":
                cell_width = self.inner / max(1, len(data))
                pdf.rect(ix, bottom, self.inner, h, color=line_c)
                for c in range(1, len(data)):
                    cx = ix + c * cell_width
                    pdf.line(cx, bottom, cx, y, color=line_c)
                for c, label in enumerate(data):
                    if str(label).strip().lower() in ("paid", "paid tick", "paid?", "done"):
                        pdf.box(ix + (c + .5) * cell_width - 4.5, bottom + (h - 9) / 2, 9, ink, .7)
            else:   # writing line
                pdf.line(ix, bottom + 2, right, bottom + 2, color=line_c)
            y = bottom


def _pack(blocks, ncols, col_h):
    """Place blocks in columns, page by page. A block too tall for the room left is split by rows and
    continues ('cont.') in the next column or on the next page. Returns pages: [[ [placements] per column ]]."""
    if ncols == 2:
        if all(b.column in (1, 2) for b in blocks):
            groups = [[b for b in blocks if b.column == c] for c in (1, 2)]
            for g in groups:   # the last block grows anyway, so it may start with fewer writing lines
                last = g[-1] if g else None
                while last and len(last.rows) > 1 and last.rows[-1][0] == last.grow_kind and \
                        sum(b.height(b.rows) for b in g) + GAP * (len(g) - 1) > col_h:
                    last.rows = last.rows[:-1]
        else:
            groups = None
            heights = [b.height(b.rows) for b in blocks]
            best = None
            for k in range(1, len(blocks)):
                left = sum(heights[:k]) + GAP * (k - 1)
                right = sum(heights[k:]) + GAP * (len(blocks) - k - 1)
                if left <= col_h and right <= col_h and (best is None or max(left, right) < best[0]):
                    best = (max(left, right), k)
            if best:
                groups = [blocks[:best[1]], blocks[best[1]:]]
        if groups and all(sum(b.height(b.rows) for b in g) + GAP * (len(g) - 1) <= col_h for g in groups):
            return [[[(b, list(b.rows), False) for b in g] for g in groups]]
    pages = [[[] for _ in range(ncols)]]
    state = {"col": 0, "used": 0.0}

    def advance():
        state["col"] += 1
        state["used"] = 0.0
        if state["col"] == ncols:
            pages.append([[] for _ in range(ncols)])
            state["col"] = 0

    for b in blocks:
        rows, cont = list(b.rows), False
        while True:
            gap = GAP if state["used"] else 0
            avail = col_h - state["used"] - gap
            if b.height(rows) <= avail:
                pages[-1][state["col"]].append((b, rows, cont))
                state["used"] += gap + b.height(rows)
                break
            k, acc = 0, b.height([])
            while k < len(rows) and acc + rows[k][2] <= avail:
                acc += rows[k][2]
                k += 1
            if k >= 2 or (state["used"] == 0 and k >= 1):
                pages[-1][state["col"]].append((b, rows[:k], cont))
                rows, cont = rows[k:], True
            elif state["used"] == 0:      # nothing fits even in an empty column: draw it anyway
                pages[-1][state["col"]].append((b, rows, cont))
                state["used"] = col_h
                break
            advance()
    return pages


def _notes_block(style, colw, index):
    return _Block({"heading": "Notes", "type": "lines", "count": 1}, index, style, colw)


def render_page(pdf, page, header_right=None):
    """Draw one planner page (and its 'cont.' pages). The last block of every column grows with writing
    lines down to the footer, so no page ends with a big empty area."""
    st = pdf.style
    width = pdf.w - 2 * MARGIN
    sections = [_grid_section(sec) for sec in page["sections"]]
    for index, section in enumerate(sections):
        if section.get("type") == "grid" and len(section["columns"]) > 17:
            days = section["columns"][1:]
            for offset in range(0, len(days), 16):
                part = days[offset:offset + 16]
                split = {**section, "columns": [section["columns"][0]] + part}
                split_sections = [*sections[:index], split, *sections[index + 1:]] if offset == 0 else [split]
                day_range = f"Days {part[0]} to {part[-1]}"
                subtitle, replacements = re.subn(r"\bdays?\s+\d+\s*(?:to|[-–—])\s*\d+\b", day_range,
                                                  page.get("subtitle") or "", flags=re.I)
                if not replacements:
                    subtitle = f"{subtitle} · {day_range}" if subtitle else day_range
                render_page(pdf, {**page, "title": page["title"] + f" (days {part[0]}-{part[-1]})",
                                  "subtitle": subtitle, "sections": split_sections, "columns": 1}, header_right)
            return False
    ncols = 1 if any(sec.get("type") == "grid" for sec in sections) else (2 if len(sections) >= 4 or page.get("columns") == 2 else 1)
    colw = (width - 18) / 2 if ncols == 2 else width
    blocks = [_Block(sec, i, st, colw) for i, sec in enumerate(sections)]
    first = True
    pdf.new_page()
    top = _header(pdf, page["title"], page.get("subtitle", ""), header_right)
    col_h = top - BOTTOM
    for p_i, columns in enumerate(_pack(blocks, ncols, col_h)):
        if p_i:
            pdf.new_page()
            top = _header(pdf, page["title"] + " (cont.)", "")
            col_h = top - BOTTOM
        first = False
        for c_i, placed in enumerate(columns):
            if not placed:
                placed.append((_notes_block(st, colw, c_i + 1), [], False))
            x = MARGIN + c_i * (colw + 18)
            y = top
            for n, (b, rows, cont) in enumerate(placed):
                h = b.height(rows)
                if n == len(placed) - 1:          # the last block grows down to the footer
                    room = y - BOTTOM
                    rows = b.grown(rows, room)
                    h = room
                b.draw(pdf, x, y, colw, h, rows, cont)
                y -= h + GAP
    return first


# ---- the code-made pages: Today (ADHD / time blindness), cover, How to use ---------------------------
TODAY_PAGE = {
    "title": "Today", "subtitle": "Plan by anchors, not by the clock", "columns": 2, "header_right": "date_energy",
    "sections": [
        {"heading": "Time anchors", "type": "checklist", "column": 1,
         "items": ["Wake up / breakfast", "Medication or water", "Leave the house / start work", "Lunch",
                   "Wind-down alarm"]},
        {"heading": "Top 3 (only 3)", "type": "checkboxes", "count": 3, "column": 1},
        {"heading": "Now · Next · Later", "type": "nnl", "count": 2, "column": 1},
        {"heading": "Waiting for / errands", "type": "checkboxes", "count": 4, "column": 1},
        {"heading": "Wins today (even small)", "type": "lines", "count": 3, "column": 1},
        {"heading": "Guess vs real time", "type": "table", "columns": ["Task", "My guess", "Real time"],
         "count": 4, "column": 2},
        {"heading": "Focus blocks (15 min each)", "type": "blocks", "column": 2,
         "note": "Colour one box for every 15 minutes you work. 16 boxes = 4 hours."},
        {"heading": "Tomorrow’s first step", "type": "lines", "count": 2, "column": 2},
        {"heading": "Brain dump", "type": "lines", "count": 4, "column": 2},
    ]}


def _cover(pdf, spec, inside, label=None):
    """A simple cover: a compact title box (label, product name, who it is for), then what is inside
    (with page numbers) and a 'belongs to' area. The same layout in both styles."""
    st, w, h = pdf.style, pdf.w, pdf.h
    pdf.new_page()
    label = f"PRINTABLE PLANNER \u00b7 {label}" if label else "PRINTABLE PLANNER"
    pad = 24
    room = w - 2 * MARGIN - 2 * pad
    lines, size = fit_text(spec.get("name") or spec["listing"]["title"], 34, room, True, max_lines=3, min_size=24)
    buyer = spec.get("listing", {}).get("buyer") or ""
    buyer_lines = wrap_text(f"Made for {buyer}", 12, room)[:3] if buyer else []
    box_h = 34 + 22 + len(lines) * size * 1.3 + 8 + 16 * len(buyer_lines) + 22
    box_top = h - MARGIN
    box_bottom = box_top - box_h
    if st["round"]:
        pdf.round_rect(MARGIN, box_bottom, w - 2 * MARGIN, box_h, 22, fill=st["header"])
        title_c, sub_c, label_c = st["accent"], st["ink"], st["muted"]
    else:
        pdf.round_rect(MARGIN, box_bottom, w - 2 * MARGIN, box_h, 6, fill=st["accent"])
        title_c, sub_c, label_c = st["on_accent"], st["on_accent_soft"], st["on_accent_soft"]
    tx, y = MARGIN + pad, box_top - 34
    pdf.text(tx, y, label, 10, False, label_c, 2.4)
    y -= 14
    for line in lines:
        y -= size * 1.3
        pdf.text(tx, y + size * 0.25, line, size, True, title_c)
    y -= 8
    for line in buyer_lines:
        y -= 16
        pdf.text(tx, y + 4, line, 12, False, sub_c)
    width = w - 2 * MARGIN
    top = box_bottom - 20
    blocks = [_Block({"heading": "What\u2019s inside", "type": "index", "items": inside}, 0, st, width),
              _Block({"heading": "This planner belongs to", "type": "lines", "count": 2}, 1, st, width)]
    columns = _pack(blocks, 1, top - BOTTOM)
    yy = top
    placed = columns[0][0]
    for n, (b, rows, cont) in enumerate(placed):
        hh = b.height(rows)
        if n == len(placed) - 1:
            rows = b.grown(rows, yy - BOTTOM)
            hh = yy - BOTTOM
        b.draw(pdf, MARGIN, yy, width, hh, rows, cont)
        yy -= hh + GAP


def _how_to(pdf, spec, week_start=None):
    import buyer_use
    use = buyer_use.guide(spec)
    steps = [s for s in (spec.get("instructions") or []) if s][:6] or [
        "Print the pages you need at 100% (actual size).",
        "Start with the page that fits your day, and keep the rest for later."]
    steps = (steps + use['steps'])[:3] + ["Who it is for: " + use['buyer'], "Filled example: " + use['example']]
    tips = ["Both paper sizes are included: print the A4 file or the US Letter file at 100% (actual size).",
            "Print as many copies as you need for your own personal use."]
    if week_start:
        tips.append(f"Every date was made by a calendar program: weeks start on {week_start}, weekends are "
                    "shaded.")
    page = {"title": "How to use", "subtitle": "Start here: a step-by-step workflow and filled example",
            "sections": [{"heading": "Steps", "type": "numbered", "items": steps},
                         {"heading": "Printing tips", "type": "bullets", "items": tips},
                         {"heading": "My notes", "type": "lines", "count": 3}]}
    render_page(pdf, page)


def _is_month(title):
    m = re.fullmatch(r"(\w+) (\d{4})", title)
    return bool(m and m.group(1) in calendar.month_name[1:])


def _inside(titles, offset):
    """[(label, 'Page N' / 'Pages N-M')] from the content page titles, grouping cont. pages and months."""
    groups = []
    for i, t in enumerate(titles):
        number = offset + i + 1
        base = t.replace(" (cont.)", "")
        if re.fullmatch(r"\d{1,2} \w+ \d{4}", base):
            key = "daily"
        elif re.fullmatch(r"Week of \d{1,2} \w+ \d{4}", base):
            key = "weekly"
        else:
            key = "months" if _is_month(base) else base
        if groups and groups[-1][0] == key:
            groups[-1][2] = number
            groups[-1][4] = base
        else:
            groups.append([key, number, number, base, base])
    out = []
    for key, a, b, first, last in groups:
        if key == "months":
            (m1, y1), (m2, y2) = first.split(), last.split()
            span = f"{m1} to {m2} {y1}" if y1 == y2 else f"{first} to {last}"
            label = f"{span} (one page per month)"
        elif key in ("daily", "weekly"):
            label = f"Dated {key} pages: {first.removeprefix('Week of ')} to {last.removeprefix('Week of ')}"
        else:
            label = first
        out.append((label, f"Page {a}" if a == b else f"Pages {a}-{b}"))
    return out


def _finish(path, spec, size, body, label=None, week_start=None):
    """Cover + How to use + the body pages; page numbers in the cover index are exact."""
    style = style_for(spec)
    footer = f"{spec.get('name') or spec['listing']['title']} \u00b7 {size} \u00b7 for personal use"
    content = Pdf(size, footer, style)
    titles = body(content)
    offset = 2
    for _ in range(3):
        front = Pdf(size, footer, style)
        _cover(front, spec, _inside(titles, offset), label)
        _how_to(front, spec, week_start)
        if len(front.pages) == offset:
            break
        offset = len(front.pages)
    front_pages_count = len(front.pages)
    front.pages += content.pages
    front._fills += content._fills
    front._authored_pages.update(content._authored_pages)

    # Bookmarks / outlines: one entry per section/page title the builder already knows
    outlines = []
    if front_pages_count >= 1:
        outlines.append(("Cover", 0))
    if front_pages_count >= 2:
        outlines.append(("How to use", 1))
    for idx, t in enumerate(titles):
        outlines.append((t, front_pages_count + idx))

    # Document metadata:
    # Document Title (product name), Author 'Chilli Gavva', Subject (short description),
    # Keywords (tags), Creator 'Chilli Gavva robot'
    listing = spec.get("listing") or {}
    meta = {
        "Title": spec.get("name") or listing.get("title") or "",
        "Author": "Chilli Gavva",
        "Subject": listing.get("description") or "",
        "Keywords": listing.get("tags") or [],
        "Creator": "Chilli Gavva robot",
    }
    front.save(path, spec.get("name") or "", meta=meta, outlines=outlines)
    return len(front.pages)


def _content_pages(spec):
    pages = list(spec.get("pages") or [])
    if spec.get("daily_page"):
        pages = [TODAY_PAGE] + pages
    return pages


def build_planner_pdf(path, spec, size):
    def body(pdf):
        titles = []
        options = dated_page_options(spec)
        if options["year_overview"]:
            months, first_weekday = planner_months(spec)
            _year_page(pdf, months, first_weekday)
            titles.append(f"{year_label(months)} at a glance")
        titles += _dated_pages(pdf, options)
        for page in _content_pages(spec):
            before = len(pdf.pages)
            render_page(pdf, page, page.get("header_right"))
            titles += [page["title"]] + [page["title"] + " (cont.)"] * (len(pdf.pages) - before - 1)
        return titles
    return _finish(path, spec, size, body)


# ---- dated planners: every date comes from code, never from the AI ------------------------------------
MONTH_BOXES = ["This month’s focus", "Key dates", "Notes"]


# Calendar kinds: a calendar year, or a school year. Start month and first weekday are fixed by code.
CALENDARS = {"jan-dec": {"start_month": 1, "first_weekday": 6},          # 6 = Sunday (Python's calendar)
             "us-academic": {"start_month": 8, "first_weekday": 6},      # August-July, Sunday start
             "uk-academic": {"start_month": 9, "first_weekday": 0}}      # September-August, Monday start
DAY_NAMES = {6: "Sunday", 0: "Monday"}


def weekdays(first_weekday=6):
    """Short day names in grid order: Sun..Sat (first_weekday 6) or Mon..Sun (first_weekday 0)."""
    names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    return names[first_weekday:] + names[:first_weekday]


def planner_months(spec, year=PLANNER_YEAR):
    """The 12 (year, month) pairs of a dated planner, from its calendar kind. Made by code only."""
    kind = CALENDARS.get(spec.get("calendar") or "jan-dec", CALENDARS["jan-dec"])
    start_year = int(spec.get("year") or year)
    out, y, m = [], start_year, kind["start_month"]
    for _ in range(12):
        out.append((y, m))
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out, kind["first_weekday"]


def dated_requests(text):
    """Which dated pages a listing positively promises; plain daily/weekly templates stay undated."""
    patterns = {
        "daily": r"\b(?:daily dated pages?|dated daily pages?)\b",
        "weekly": r"\b(?:weekly dated pages?|dated weekly pages?|weekly spreads?|week of)\b",
        "year_overview": r"\b(?:year[- ](?:at[- ]a[- ]glance|overview)|at a glance)\b",
    }
    def asserted(match):
        prefix = text[max(0, match.start() - 80):match.start()]
        return not re.search(r"\b(?:no|not|without|undated)\s+(?:[\w-]+\s+){0,3}$", prefix, re.I)
    return {key: any(asserted(m) for m in re.finditer(rx, text, re.I)) for key, rx in patterns.items()}


def dated_page_options(spec):
    """Validate an explicit dated_pages request. Ranges are inclusive and inside one planner year.

    daily/weekly/year_overview default to false; start/end default to the calendar bounds.
    Only normalization infers requests from listing text, so direct renders remain explicit.
    """
    raw = spec.get("dated_pages", {})
    if not isinstance(raw, dict):
        raise ValueError("dated_pages must be an object")
    flags = {key: raw.get(key) is True for key in ("daily", "weekly", "year_overview")}
    if any(key in raw and not isinstance(raw[key], bool) for key in flags):
        raise ValueError("dated_pages flags must be booleans")
    year = spec.get("year", PLANNER_YEAR)
    if not isinstance(year, int) or isinstance(year, bool) or not 2000 <= year <= 2099:
        raise ValueError("planner year must be between 2000 and 2099")
    months, first_weekday = planner_months(spec)
    first = date(*months[0], 1)
    last = date(*months[-1], calendar.monthrange(*months[-1])[1])
    if any(key in raw and (not isinstance(raw[key], str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw[key]))
           for key in ("start", "end")):
        raise ValueError("dated_pages start/end must be ISO dates (YYYY-MM-DD)")
    try:
        start = date.fromisoformat(raw.get("start", first.isoformat()))
        end = date.fromisoformat(raw.get("end", last.isoformat()))
    except (TypeError, ValueError):
        raise ValueError("dated_pages start/end must be ISO dates (YYYY-MM-DD)") from None
    if not first <= start <= end <= last:
        raise ValueError("dated_pages range must be ordered and inside the planner calendar")
    return {**flags, "start": start.isoformat(), "end": end.isoformat(), "first_weekday": first_weekday,
            "edition_year": months[0][0] if spec.get("edition_year_only") else None,
            "edition_last_year": months[-1][0]}


def _date_label(day):
    return f"{day.day} {calendar.month_name[day.month]} {day.year}"


def _dated_pages(pdf, options):
    """Draw real calendar dates with existing section styles; no dates supplied by the model."""
    start, end = date.fromisoformat(options["start"]), date.fromisoformat(options["end"])
    pages = []
    if options["weekly"]:
        week = start - timedelta(days=(start.weekday() - options["first_weekday"]) % 7)
        while week <= end:
            days = [week + timedelta(days=n) for n in range(7)]
            only = options.get('edition_year')
            inside = lambda d: not only or only <= d.year <= options['edition_last_year']
            visible = [d for d in days if inside(d)]
            sections = [{"heading": (f"{calendar.day_name[d.weekday()]} {_date_label(d)}" if inside(d)
                                      else calendar.day_name[d.weekday()] + " outside this edition"),
                         "type": "lines", "count": 3, "column": 1 if n < 4 else 2}
                        for n, d in enumerate(days)]
            sections.append({"heading": "Weekly focus / notes", "type": "lines", "count": 3, "column": 2})
            pages.append({"title": f"Week of {_date_label(visible[0])}", "columns": 2, "sections": sections,
                          "subtitle": f"{_date_label(visible[0])} to {_date_label(visible[-1])}. "
                                      + ("Days outside this edition are blank." if only else "Boundary days outside your selected range are included.")})
            week += timedelta(days=7)
    if options["daily"]:
        day = start
        while day <= end:
            pages.append({**TODAY_PAGE, "title": _date_label(day), "header_right": None,
                          "subtitle": f"{calendar.day_name[day.weekday()]} | Plan by anchors, not by the clock"})
            day += timedelta(days=1)
    titles = []
    for page in pages:
        before = len(pdf.pages)
        render_page(pdf, page)
        titles += [page["title"]] + [page["title"] + " (cont.)"] * (len(pdf.pages) - before - 1)
    return titles


def year_label(months):
    """'2027' for a calendar year, '2027-28' for a school year."""
    first, last = months[0][0], months[-1][0]
    return str(first) if first == last else f"{first}-{str(last)[2:]}"


def month_weeks(year, month, first_weekday=6):
    """Weeks of a month (Sunday first unless told otherwise): lists of 7 day numbers (0 = blank)."""
    return calendar.Calendar(firstweekday=first_weekday).monthdayscalendar(year, month)


def month_cells(year, month, first_weekday=6):
    """6 weeks x 7 days of (day, in_this_month), other months' days included."""
    dates = list(calendar.Calendar(firstweekday=first_weekday).itermonthdates(year, month))
    while len(dates) < 42:
        import datetime
        dates.append(dates[-1] + datetime.timedelta(days=1))
    return [[(d.day, d.month == month) for d in dates[r * 7:(r + 1) * 7]] for r in range(6)]


def _month_page(pdf, year, month, first_weekday=6):
    st, w, h = pdf.style, pdf.w, pdf.h
    width = w - 2 * MARGIN
    pdf.new_page()
    name = calendar.month_name[month]
    if st["round"]:
        box_top = h - 34
        pdf.round_rect(MARGIN, box_top - 84, width, 84, 20, fill=st["header"])
        pdf.text(MARGIN + 22, box_top - 26, "MONTHLY PLAN", 9.5, False, st["muted"], 2.4)
        pdf.text(MARGIN + 22, box_top - 64, name, 30, True, st["accent"])
        pdf.circle(MARGIN + width - 46, box_top - 42, 30, fill="#ffffff")
        pdf.text_center(MARGIN + width - 46, box_top - 48, str(year), 18, True, st["ink"])
        top = box_top - 84 - 18
    else:
        band = 104
        pdf.fill(0, h - band, w, band, st["accent"])
        pdf.text(MARGIN, h - 42, "MONTHLY PLAN", 9.5, False, st["on_accent_soft"], 2.4)
        pdf.text(MARGIN, h - 74, name, 32, True, st["on_accent"])
        pdf.text_right(w - MARGIN, h - 74, str(year), 28, True, st["on_accent_soft"])
        top = h - band - 24
    boxes_h = round((top - BOTTOM) * 0.27)
    grid_bottom = BOTTOM + boxes_h + 22
    col = width / 7
    head_h = 17
    if st["round"]:
        for i, day in enumerate(weekdays(first_weekday)):
            pdf.round_rect(MARGIN + i * col + 2, top - head_h, col - 4, head_h, 8.5, fill=st["pill"])
            pdf.text_center(MARGIN + i * col + col / 2, top - 12, day, 9, True, st["ink"])
    else:
        pdf.fill(MARGIN, top - head_h, width, head_h, st["accent"])
        for i, day in enumerate(weekdays(first_weekday)):
            pdf.text_center(MARGIN + i * col + col / 2, top - 12, day, 9, True, st["on_accent"])
    grid_top = top - head_h - (5 if st["round"] else 0)
    row_h = (grid_top - grid_bottom) / 6
    weekend_cols = [i for i, d in enumerate(weekdays(first_weekday)) if d in ("Sat", "Sun")]
    for r, week in enumerate(month_cells(year, month, first_weekday)):
        for c, (day, here) in enumerate(week):
            x, y = MARGIN + c * col, grid_top - (r + 1) * row_h
            weekend = c in weekend_cols and here
            if st["round"]:
                pdf.round_rect(x + 2, y + 2, col - 4, row_h - 4, 8,
                               fill=st["weekend"] if weekend else "#ffffff", stroke=st["cell"], width=0.8)
            else:
                if weekend:
                    pdf.fill(x, y, col, row_h, st["weekend"])
                pdf.rect(x, y, col, row_h, color=st["cell"], width=0.7)
            if here:
                pdf.text(x + 6, y + row_h - 14, str(day), 9, True, st["ink"])
            else:
                pdf.text(x + 6, y + row_h - 14, str(day), 8, False, st["faded"])
    # the three boxes at the bottom
    gap = 16
    bw = (width - 2 * gap) / 3
    for i, heading in enumerate(MONTH_BOXES):
        x = MARGIN + i * (bw + gap)
        box_top = BOTTOM + boxes_h
        if st["round"]:
            pdf.round_rect(x, BOTTOM, bw, boxes_h, 12, fill=st["pill"])
            hx, y = x + 12, box_top - 20
        else:
            pdf.fill(x, box_top - 2.5, bw, 2.5, st["accent"])
            hx, y = x, box_top - 20
        lines, size = fit_text(heading.upper(), 10.5, bw - (24 if st["round"] else 0), True, 2, 10.5, 1)
        for line in lines:
            pdf.text(hx, y, line, size, True, st["accent"], 1)
            y -= 13
        y -= 6
        x0, x1 = (x + 12, x + bw - 12) if st["round"] else (x, x + bw)
        while y - ROW >= BOTTOM + (8 if st["round"] else 0):
            y -= ROW
            pdf.line(x0, y, x1, y, color=st["line"])


def _year_page(pdf, months, first_weekday=6):
    st = pdf.style
    width = pdf.w - 2 * MARGIN
    pdf.new_page()
    (y1, m1), (y2, m2) = months[0], months[-1]
    sub = (f"Every month from {calendar.month_name[m1]} {y1} to {calendar.month_name[m2]} {y2}. "
           f"Weeks start on {DAY_NAMES[first_weekday]}.")
    top = _header(pdf, f"{year_label(months)} at a glance", sub)
    cols, rows_n, gap = 3, 4, 14
    cw = (width - gap * (cols - 1)) / cols
    ch = (top - BOTTOM - gap * (rows_n - 1)) / rows_n
    names = weekdays(first_weekday)
    weekend_cols = [i for i, d in enumerate(names) if d in ("Sat", "Sun")]
    for i_m, (year, m) in enumerate(months):
        r, c = divmod(i_m, cols)
        x0, y0 = MARGIN + c * (cw + gap), top - r * (ch + gap)
        if st["round"]:
            pdf.round_rect(x0, y0 - ch, cw, ch, 10, fill=st["boxes"][i_m % 3])
            pad = 8
        else:
            pdf.rect(x0, y0 - ch, cw, ch, color=st["cell"], width=0.7)
            pdf.fill(x0, y0 - 18, cw, 18, st["bar"])
            pad = 6
        title = calendar.month_name[m].upper() + (f" {year}" if y1 != y2 else "")
        pdf.text(x0 + pad, y0 - 13, title, 10.5, True, st["accent"], 0.8)
        gx, gw = x0 + pad, cw - 2 * pad
        colw = gw / 7
        for i, day in enumerate(names):
            pdf.text_center(gx + i * colw + colw / 2, y0 - 30, day[0], 8, True, st["muted"])
        row_h = (ch - 40) / 6
        for wr, week in enumerate(month_cells(year, m, first_weekday)):
            for wc, (day, here) in enumerate(week):
                if not here:
                    continue
                cy = y0 - 36 - (wr + 1) * row_h
                if wc in weekend_cols:
                    pdf.fill(gx + wc * colw + 1, cy + 1, colw - 2, row_h - 1, st["weekend"])
                pdf.text_center(gx + wc * colw + colw / 2, cy + row_h / 2 - 2.5, str(day), 8, False, st["ink"])


def build_dated_planner_pdf(path, spec, size, year=PLANNER_YEAR):
    months, first_weekday = planner_months(spec, year)

    def body(pdf):
        _year_page(pdf, months, first_weekday)
        titles = [f"{year_label(months)} at a glance"]
        for y, m in months:
            _month_page(pdf, y, m, first_weekday)
            titles.append(f"{calendar.month_name[m]} {y}")
        titles += _dated_pages(pdf, dated_page_options(spec))
        for page in spec.get("pages") or []:
            before = len(pdf.pages)
            render_page(pdf, page)
            titles += [page["title"]] + [page["title"] + " (cont.)"] * (len(pdf.pages) - before - 1)
        return titles
    return _finish(path, spec, size, body, year_label(months), DAY_NAMES[first_weekday])
