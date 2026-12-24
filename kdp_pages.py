"""kdp_pages.py - page parts for paperback insides (U1-C): a book is a list of P(...) pages, each a stack of parts.

A part knows its smallest height and how much of the free room it takes, so every page is filled from top to bottom and
nothing can fall off: a page that is too full stops the build. Lines for writing are at least 7 mm apart (ROW_PT).
Black ink only. Odd pages are right-hand pages; P(..., left=True) starts on a left-hand page so two pages lie side by side.
"""
import calendar

import kdp_interior
import kdp_pdf

ROW_PT = 20.0                 # 7 mm = 19.85 pt: never less between two writing lines
INK, GREY, LINE, SOFT, DARK = "#111111", "#4d4d4d", "#808080", "#e2e2e2", "#333333"
MONTHS = kdp_interior.MONTHS
DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


def P(kind, title, *parts, sub="", part="", left=False, foot=""):
    return {"kind": kind, "title": title, "parts": parts, "sub": sub, "part": part, "left": left, "foot": foot or part}


class Look:
    """Letter sizes and row height of one book; big=1.5 makes a large print book."""
    def __init__(self, head="line", big=1.0, row=23.0, small=False):
        self.head, self.big, self.small = head, big, small
        self.row = max(ROW_PT, row * (1 + (big - 1) * 0.6))
        self.label, self.body, self.title = 8.5 * big, 9.5 * big, (17 if small else 20) * (1 + (big - 1) * 0.6)


# ---- parts: (smallest height, share of the free room, draw(canvas, x0, x1, top, height)) -----------

def words(text, size=None, bold=False, color=GREY, gap=6, middle=False):
    def make(k, room):
        s = size or k.body
        lines = kdp_pdf.wrap(text, s, room, bold)
        if middle and len(lines) > 1:            # no single word alone on the last line
            narrow = room
            while narrow > room * 0.55:
                narrow -= 4
                try:
                    tried = kdp_pdf.wrap(text, s, narrow, bold)
                except ValueError:
                    break
                if len(tried) > len(lines):
                    break
                lines = tried

        def draw(c, x0, x1, top, h):
            y = top - s
            for line in lines:
                (c.center((x0 + x1) / 2, y, line, s, bold, color) if middle else c.text(x0, y, line, s, bold, color))
                y -= s * 1.42
        return len(lines) * s * 1.42 + gap, 0, draw
    return make


def sub(label, note=""):
    def make(k, room):
        s = 11 * k.big

        def draw(c, x0, x1, top, h):
            c.text(x0, top - s - 4, label, s, True, INK)
            if note:
                free = x1 - x0 - kdp_pdf.width(label, s, True) - 10
                c.right(x1, top - s - 4, note, kdp_pdf.fit(note, free, k.label), False, GREY)
        return s + 11, 0, draw
    return make


def gap(points=8, share=0):
    return lambda k, room: (points, share, lambda *a: None)


def fields(*rows, h=None):
    """Rows of (label, share) with a line to write on; a plain string is one full-width field."""
    rows = [[(r, 1)] if isinstance(r, str) else [(f, 1) if isinstance(f, str) else f for f in r] for r in rows]

    def make(k, room):
        step = h or max(26.0, k.row + 3)

        def draw(c, x0, x1, top, height):
            each = min(step * 1.45, (height - 6) / len(rows))
            y = top - each + 4
            for row in rows:
                total, x = sum(w for _, w in row), x0
                space = x1 - x0 - 12 * (len(row) - 1)
                for label, w in row:
                    wide = space * w / total
                    s = kdp_pdf.fit(label, wide * 0.72, k.label + 0.5) if label else k.label
                    c.text(x, y + 2, label, s, True, GREY)
                    c.line(x + (kdp_pdf.width(label, s, True) + 5 if label else 0), y, x + wide, y, LINE)
                    x += wide + 12
                y -= each
        return step * len(rows) + 6, 0.12 * len(rows), draw
    return make


def lines(label="", n=None, share=1, least=3, dotted=False):
    def make(k, room):
        head = k.label + 9 if label else 0

        def draw(c, x0, x1, top, h):
            if label:
                c.text(x0, top - k.label - 1, label, k.label + 1, True, GREY)
            count = n or int((h - head - 2) / k.row)
            step = min(k.row * (1.5 if n else 1.12), (h - head - 2) / max(1, count))
            for i in range(count):
                y = top - head - step * (i + 1)
                c.line(x0, y, x1, y, LINE)
        return head + (n or least) * k.row + 4, 0.12 * n if n else share, draw
    return make


def box(label="", hint="", share=1, least=60, ruled=False, soft=False):
    def make(k, room):
        s = kdp_pdf.fit(label, room - 14, k.label + 1, True) if label else 0
        hints = kdp_pdf.wrap(hint, max(7.5, k.label - 0.5), room - 14) if hint else []

        def draw(c, x0, x1, top, h):
            h -= 7
            head = s + 9
            if soft and label:
                c.fill(x0, top - head, x1 - x0, head, SOFT)
            c.rect(x0, top - h, x1 - x0, h, LINE)
            y = top - s - 4
            if label:
                c.text(x0 + 6, y, label, s, True, INK if soft else GREY)
            y -= 3
            for line in hints:
                y -= max(7.5, k.label - 0.5) * 1.35
                c.text(x0 + 6, y, line, max(7.5, k.label - 0.5), False, GREY)
            if ruled:
                y = min(y, top - head) - k.row
                while y > top - h + 5:
                    c.line(x0 + 6, y, x1 - 6, y, LINE)
                    y -= k.row
        return least + 7, share, draw
    return make


def table(heads, wide=None, rows=None, first=(), share=1, least=4, step=None, second=(), total="", tick=()):
    """Columns with headings. rows=None fills the page. first / second: printed words in the first two columns."""
    wide = wide or [1] * len(heads)

    def make(k, room):
        unit = sum(wide)
        spans = [room * w / unit for w in wide]
        cut = []
        s = k.label
        for h, w in zip(heads, spans):
            size = s
            while True:
                try:
                    got = kdp_pdf.wrap(h, size, w - 6, True)
                    if len(got) <= 2:
                        break
                except ValueError:
                    pass
                size -= 0.25
                if size < 7:
                    raise ValueError(f"heading does not fit: {h!r}")
            cut.append((got, size))
        deep = max(len(g) for g, _ in cut)
        head = deep * s * 1.25 + 8
        row = step or k.row
        count = rows or (len(first) if first else None)

        def draw(c, x0, x1, top, h):
            n = count or int((h - head - 6) / row)
            high = min(row * (1.5 if count else 1.1), (h - head - 6) / n)
            c.fill(x0, top - head, x1 - x0, head, SOFT)
            x = x0
            for (got, size), w in zip(cut, spans):
                y = top - 4 - size + (deep - len(got)) * -s * 0.6
                for part in got:
                    c.text(x + 3, y, part, size, True, INK)
                    y -= size * 1.22
                x += w
            bottom = top - head - n * high
            for i in range(n + 1):
                c.line(x0, top - head - i * high, x1, top - head - i * high, LINE)
            x = x0
            for i, w in enumerate([0] + spans):
                x += w
                c.line(x, top - head, x, bottom, LINE)
            for col, printed in ((0, first), (1, second)):
                left = x0 + sum(spans[:col])
                for i, word in enumerate(printed[:n]):
                    if word:
                        size = kdp_pdf.fit(str(word), spans[col] - 6, k.body)
                        c.text(left + 3, top - head - (i + 0.5) * high - size * 0.35, str(word), size, False, INK)
            for col in tick:
                left = x0 + sum(spans[:col]) + spans[col] / 2
                for i in range(n - 1 if total else n):
                    c.rect(left - 4.5, top - head - (i + 0.5) * high - 4.5, 9, 9, GREY)
            if total:
                c.text(x0 + 3, bottom + high / 2 - k.body * 0.35, total, k.body, True, INK)
        return head + (count or least) * row + 6, (0.35 if count else 1) * share, draw
    return make


def checks(items, cols=1, blank=0, step=None, share=0):
    items = list(items) + [""] * blank

    def make(k, room):
        rows = -(-len(items) // cols)
        col = room / cols
        high = step or max(ROW_PT + 1, k.row)
        sizes = [kdp_pdf.fit(t, col - 26, k.body + 0.5) if t else 0 for t in items]

        def draw(c, x0, x1, top, h):
            gap_ = min(high * 1.6, (h - 5) / rows)
            for i, (t, s) in enumerate(zip(items, sizes)):
                x, y = x0 + col * (i // rows), top - gap_ * (i % rows + 1) + gap_ * 0.3
                c.rect(x + 1, y - 1.5, 10, 10, GREY)
                if t:
                    c.text(x + 18, y, t, s, False, INK)
                else:
                    c.line(x + 18, y - 2, x + col - 10, y - 2, LINE)
        return rows * high + 6, share, draw
    return make


def grid(label="", share=1, least=120, cell=18.0, dots=True, note=""):
    def make(k, room):
        def draw(c, x0, x1, top, h):
            head = 0
            if label:
                head = k.label + 8
                c.text(x0, top - k.label - 1, label, k.label + 1, True, GREY)
                if note:
                    c.right(x1, top - k.label - 1, note, k.label, False, GREY)
            nx, ny = int((x1 - x0) / cell), int((h - head - 8) / cell)
            left, up = x0 + ((x1 - x0) - nx * cell) / 2, top - head - 2
            if dots:
                for i in range(nx + 1):
                    for j in range(ny + 1):
                        c.fill(left + i * cell - 0.6, up - j * cell - 0.6, 1.2, 1.2, GREY)
            else:
                for i in range(nx + 1):
                    c.line(left + i * cell, up, left + i * cell, up - ny * cell, "#a6a6a6")
                for j in range(ny + 1):
                    c.line(left, up - j * cell, left + nx * cell, up - j * cell, "#a6a6a6")
        return least, share, draw
    return make


def month_grid(year=None, month=None, share=1, least=260, big=False):
    """A month on one page: real dates when year and month are given, else empty boxes with day names."""
    def make(k, room):
        def draw(c, x0, x1, top, h):
            h -= 6
            head = k.label + 9
            col = (x1 - x0) / 7
            weeks = calendar.Calendar(0).monthdayscalendar(year, month) if year else [[0] * 7] * 6
            c.fill(x0, top - head, x1 - x0, head, SOFT)
            whole = all(kdp_pdf.width(d, k.label, True) < col - 6 for d in DAYS)      # all seven in full or all seven short
            for i, d in enumerate(DAYS):
                c.text(x0 + i * col + 4, top - head + 5, d if whole else d[:3], k.label, True, INK)
            high = (h - head) / len(weeks)
            for r in range(len(weeks) + 1):
                c.line(x0, top - head - r * high, x1, top - head - r * high, LINE)
            for i in range(8):
                c.line(x0 + i * col, top - head, x0 + i * col, top - h, LINE)
            for r, week in enumerate(weeks):
                for i, day in enumerate(week):
                    if day:
                        s = 15 * k.big if big else 11
                        c.text(x0 + i * col + 4, top - head - r * high - s - 1, str(day), s, True, INK)
                    elif year:
                        c.fill(x0 + i * col + 0.5, top - head - (r + 1) * high + 0.5, col - 1, high - 1, "#efefef")
        return least, share, draw
    return make


def small_year(year, share=1, least=420, cols=3, months=range(12)):
    def make(k, room):
        def draw(c, x0, x1, top, h):
            rows = len(months) // cols
            wide, high = (x1 - x0) / cols, h / rows
            for place, m in enumerate(months):
                x, y = x0 + (place % cols) * wide, top - (place // cols) * high
                cell, s = (wide - 16) / 7, min(9.5 * k.big, (high - 30) / 8.6)
                c.text(x, y - s * 1.4, MONTHS[m], s * 1.25, True, INK)
                step = (high - s * 1.4 - 14) / 7.6
                for i in range(7):
                    c.center(x + (i + 0.5) * cell, y - s * 1.4 - step, "MTWTFSS"[i], s if k.big > 1.8 else s * 0.9, True, GREY)
                for r, week in enumerate(calendar.Calendar(0).monthdayscalendar(year, m + 1)):
                    for i, d in enumerate(week):
                        if d:
                            c.center(x + (i + 0.5) * cell, y - s * 1.4 - step * (r + 2), str(d), s, False, INK)
        return least, share, draw
    return make


def scale(label, options, share=0):
    """A question with words to circle."""
    def make(k, room):
        def draw(c, x0, x1, top, h):
            y = top - k.body - 6
            c.text(x0, y, label, k.body, True, INK)
            x = x0 + kdp_pdf.width(label, k.body, True) + 14
            space = (x1 - x) / len(options)
            for i, o in enumerate(options):
                s = kdp_pdf.fit(str(o), space - 14, k.body)
                w = kdp_pdf.width(str(o), s) + 12
                c.outline(kdp_pdf.round_rect(x + i * space, y - 5, max(w, 17), s + 8, 8), LINE, 0.8)
                c.text(x + i * space + (max(w, 17) - w) / 2 + 6, y, str(o), s, False, INK)
        return k.body + 18, share, draw
    return make


def stars(label="My stars", n=5, size=15):
    def make(k, room):
        def draw(c, x0, x1, top, h):
            y = top - size - 2
            c.text(x0, y - 3, label, k.body + 1, True, INK)
            x = x0 + kdp_pdf.width(label, k.body + 1, True) + 22
            for i in range(n):
                star(c, x + i * size * 2.3, y, size * 0.8)
        return size * 2 + 6, 0, draw
    return make


def star(c, cx, cy, r, fill="", w=1.0):
    import math
    pts = [(cx + (r if i % 2 == 0 else r * 0.45) * math.sin(math.pi * i / 5),
            cy + (r if i % 2 == 0 else r * 0.45) * math.cos(math.pi * i / 5)) for i in range(10)]
    if fill:
        c.poly(pts, fill)
    else:
        c.outline(pts, GREY, w)


def bars(label, names, levels=8, share=1, least=150, note="Write your own scale on the left, then fill the bars."):
    """An empty chart to colour in."""
    def make(k, room):
        def draw(c, x0, x1, top, h):
            c.text(x0, top - k.label - 1, label, k.label + 1, True, GREY)
            c.text(x0, top - k.label * 2 - 5, note, kdp_pdf.fit(note, room, k.label), False, GREY)
            up, down, left = top - k.label * 2 - 14, top - h + 22, x0 + 34
            for i in range(levels + 1):
                y = down + (up - down) * i / levels
                c.line(left, y, x1, y, "#a6a6a6")
            step = (x1 - left) / len(names)
            for i, n in enumerate(names):
                c.rect(left + step * i + step * 0.18, down, step * 0.64, up - down, LINE)
                c.center(left + step * (i + 0.5), down - 12, n, kdp_pdf.fit(n, step - 2, k.label), False, INK)
        return least, share, draw
    return make


def side(left, right, ratio=0.5, share=1, space=14):
    """Two stacks next to each other."""
    def make(k, room):
        a, b = (room - space) * ratio, (room - space) * (1 - ratio)
        la, lb = [p(k, a) for p in left], [p(k, b) for p in right]
        need = max(sum(p[0] for p in la), sum(p[0] for p in lb))

        def draw(c, x0, x1, top, h):
            _stack(c, la, x0, x0 + a, top, h)
            _stack(c, lb, x1 - b, x1, top, h)
        return need, share, draw
    return make


def rows_of(n, *parts, share=1, rule=True):
    """The same block n times under each other (several entries on one page). A callable gets the number 0..n-1."""
    def make(k, room):
        blocks = [[(p(i) if getattr(p, "numbered", False) else p)(k, room) for p in parts] for i in range(n)]
        need = max(sum(p[0] for p in b) for b in blocks) + 10

        def draw(c, x0, x1, top, h):
            each = h / n
            for i, b in enumerate(blocks):
                _stack(c, b, x0, x1, top - i * each, each - 10)
                if rule and i < n - 1:
                    c.line(x0, top - (i + 1) * each + 5, x1, top - (i + 1) * each + 5, DARK, 1.6)
        return need * n, share, draw
    return make


def numbered(fn):
    fn.numbered = True
    return fn


def tag(text, right=""):
    """A dark label, for example the number of an entry."""
    def make(k, room):
        s = 10.5 * k.big

        def draw(c, x0, x1, top, h):
            w = kdp_pdf.width(text, s, True) + 16
            c.fill(x0, top - s - 9, w, s + 9, DARK)
            c.text(x0 + 8, top - s - 2.5, text, s, True, "#ffffff")
            if right:
                c.right(x1, top - s - 2, right, k.label, False, GREY)
        return s + 15, 0, draw
    return make


def picture(draw_fn, high):
    """Free drawing: draw_fn(canvas, x0, x1, top, height)."""
    return lambda k, room: (high, 0, draw_fn)


# ---- putting a page and a book together ----------------------------------------------------------------

def _stack(c, made, x0, x1, top, h):
    need, share = sum(p[0] for p in made), sum(p[1] for p in made)
    if need > h + 0.5:
        raise ValueError(f"parts need {need:.0f} pt, the page has {h:.0f}")
    free = h - need
    for least, part, draw in made:
        high = least + (free * part / share if share else 0)
        draw(c, x0, x1, top, high)
        top -= high


def _head(c, page, k, x0, x1, y1):
    s = kdp_pdf.fit(page["title"], (x1 - x0) * (0.62 if page["sub"] else 0.94), k.title, True)
    small = kdp_pdf.fit(page["sub"], (x1 - x0) * 0.34, k.body) if page["sub"] else 0
    high = k.title + 14
    base = y1 - k.title - 2
    if k.head == "bar":
        c.fill(x0, y1 - high + 2, x1 - x0, high - 2, DARK)
        c.text(x0 + 10, base, page["title"], s, True, "#ffffff")
        c.right(x1 - 10, base, page["sub"], small or 1, False, "#ffffff")
    elif k.head == "block":
        c.fill(x0, y1 - high + 2, x1 - x0, high - 2, SOFT)
        c.fill(x0, y1 - high + 2, 7, high - 2, INK)
        c.text(x0 + 16, base, page["title"], s, True, INK)
        c.right(x1 - 8, base, page["sub"], small or 1, False, INK)
    elif k.head == "double":
        c.text(x0, base, page["title"], s, True, INK)
        c.right(x1, base, page["sub"], small or 1, False, GREY)
        c.line(x0, y1 - high + 4, x1, y1 - high + 4, INK, 1.8)
        c.line(x0, y1 - high + 1, x1, y1 - high + 1, INK, 0.75)
    elif k.head == "dots":
        c.text(x0, base, page["title"], s, True, INK)
        c.right(x1, base, page["sub"], small or 1, False, GREY)
        n = int((x1 - x0) / 9)
        for i in range(n + 1):
            c.disc(x0 + 1.5 + (x1 - x0 - 3) * i / n, y1 - high + 3, 1.4, INK)
    else:
        c.text(x0, base, page["title"], s, True, INK)
        c.right(x1, base, page["sub"], small or 1, False, GREY)
        c.line(x0, y1 - high + 3, x1, y1 - high + 3, INK, 1.2)
        c.fill(x0, y1 - high + 1.5, 64, 4, INK)
    return high + 8


def draw_page(page, number, trim, m, k):
    w, h = (v * 72 for v in kdp_interior.TRIMS[trim])
    x0, y0, x1, y1 = kdp_interior.safe_box(number, trim, m)
    c = kdp_pdf.Canvas(w, h)
    top = y1
    if page["title"]:
        top -= _head(c, page, k, x0, x1, y1)
    try:
        _stack(c, [p(k, x1 - x0) for p in page["parts"]], x0, x1, top, top - y0 - 18)
    except ValueError as exc:
        raise ValueError(f"page {number} {page['kind']!r}: {exc}") from None
    if number > 1:
        label = str(number)
        s = 16.2 if k.big > 1.8 else 8.5            # a large print book has no small print at all
        if number % 2:
            c.right(x1, y0 + 3, label, s, True, GREY)
            c.text(x0, y0 + 3, page["foot"], s - 0.5 if s < 9 else s, False, GREY)
        else:
            c.text(x0, y0 + 3, label, s, True, GREY)
            c.right(x1, y0 + 3, page["foot"], s - 0.5 if s < 9 else s, False, GREY)
    return c


def paginate(pages, fillers):
    """Left-hand pages get an even number: where one is missing, a useful extra page of the book goes in between."""
    out, extra = [], iter(fillers)
    for page in pages:
        if page["left"] and len(out) % 2 == 0:
            out.append(next(extra))
        out.append(page)
    if len(out) % 2:
        out.append(next(extra))
    return out


def content_key(canvas, part=""):
    """What a page says and how its lines lie, without its page number: used to compare pages of books."""
    texts = tuple(o[3] for o in canvas.ops if o[0] == "text" and not o[3].isdigit() and o[3] != part)
    return texts or ("no words", sum(o[0] == "line" for o in canvas.ops) // 4)


def draw_book(pages, trim, look):
    if not kdp_interior.MIN_PAGES <= len(pages) <= kdp_interior.MAX_PAGES[trim]:
        raise ValueError(f"{len(pages)} pages")
    m = kdp_interior.margins(len(pages))
    return [draw_page(p, n, trim, m, look) for n, p in enumerate(pages, 1)]
