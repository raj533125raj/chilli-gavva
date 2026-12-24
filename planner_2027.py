"""planner_2027.py — the year planner engine (V1-B): real dates, every link checked, four paper sizes, three looks.

  build(path, edition, size="A4", first_weekday=0, look=None, days=True, year=2027, start_month=1)  -> facts
  plan(...)                                                                                          -> the page list

One planner = cover, start page, contents, year, year plan, goals, holidays, 12 months over two pages, a budget page for
each month, every week that touches the year, 365 day pages (or an edition without them), the pages of its own topic
(planner_2027_editions.py), birthdays, contacts and notes. The dates come from Python's calendar only.
Pages stand in the order of the year (month, its weeks, its days), so a printed month can go straight into a binder.
Both side margins leave 16 mm for a punch hole, so printing on two sides works as well.
"""
import calendar
from collections import namedtuple
from datetime import date, timedelta
import re
import zlib

import holidays_2027
import pdf_book
import pdf_design
import pdf_themes
from pdf_design import BOTTOM, fit_text, text_width, wrap_text
from planner_pages import C, G, K, L, R, T

SIZES = {"A4": "A4", "Letter": "US Letter", "A5": "A5", "HalfLetter": "Half Letter"}
SMALL = ("A5", "HalfLetter")
LOOKS = ("calm", "bold", "ink")
HOLE = 46.0            # pt: free strip on both sides (a 6 mm hole 12 mm from the edge ends at 42.5 pt)
TAB_W = 20.0
MONTHS = list(calendar.month_name)[1:]
SHORT = list(calendar.month_abbr)[1:]
DAY_NAMES = list(calendar.day_name)
Item = namedtuple("Item", "key title group tab draw calendar")
MAX_BYTES = 15 * 1024 * 1024


# ---- dates ------------------------------------------------------------------------------------------------
def label(day):
    return f"{day.day} {MONTHS[day.month - 1]} {day.year}"


def month_list(year=2027, start_month=1):
    return [(year + (start_month - 1 + n) // 12, (start_month - 1 + n) % 12 + 1) for n in range(12)]


def span(year=2027, start_month=1):
    months = month_list(year, start_month)
    return date(*months[0], 1), date(*months[-1], calendar.monthrange(*months[-1])[1])


def weeks(first, last, first_weekday=0):
    """First days of every week that touches the range."""
    day = first - timedelta((first.weekday() - first_weekday) % 7)
    out = []
    while day <= last:
        out.append(day)
        day += timedelta(7)
    return out


def week_number(start, first_weekday, first):
    """Monday weeks carry the ISO number; Sunday weeks count from the week with the first day of the planner."""
    if first_weekday == 0:
        return start.isocalendar()[1]
    return (start - weeks(first, first, first_weekday)[0]).days // 7 + 1


# ---- looks --------------------------------------------------------------------------------------------------
def style(theme, look):
    pdf_themes.register_themes_in_pdf_design()
    if look == "ink":
        return dict(pdf_book.INK_SAVER, line="#9aa0a6", kind="ink")
    st = pdf_book.look(theme)
    st["kind"] = look
    if theme == "B":
        st["soft"] = "#fbe9e8"
    red, green, blue = (int(st["line"][i:i + 2], 16) for i in (1, 3, 5))
    if (red + green + blue) / 3 > 186:                  # a home printer must still show the writing lines
        factor = 186 / ((red + green + blue) / 3)
        st["line"] = "#%02x%02x%02x" % tuple(int(c * factor) for c in (red, green, blue))
    st["cell"] = st["line"]
    return st


class YearBook(pdf_book.Book):
    """A Book with month tabs, a path back to the year on every page, and links by page key."""

    def __init__(self, size, name, theme, look, tabs):
        super().__init__(size, name, theme, saver=look == "ink", footer=f"{name[:44]} \u00b7 " + ("" if size in SMALL else f"{SIZES[size]} \u00b7 ") + "for personal use")
        self.look = look
        self.st = self.pdf.style = style(theme, look)
        self.small = size in SMALL
        self.left, self.right = HOLE, self.w - HOLE - TAB_W - 6
        self.width = self.right - self.left
        self.tabs = tabs                       # [(label, key)]
        self.links = []                        # (page index, rect, key)

    # ---- writing room: 7 mm on big paper, 6 mm on small paper, never under 5 mm ----------------------------------
    def _step(self, room, wanted=pdf_book.LINE):
        low = 14.2 if self.small else pdf_book.MIN_LINE
        rows = max(1, int(room / (wanted * (.85 if self.small else 1)) + 1e-6))
        if room / rows < low:
            rows = max(1, int(room / low + 1e-6))
        return rows, max(low, room / rows)

    def _frame(self, x, top, width, bottom, heading, hint=""):
        """As in Book, but a heading first tries to stay on one line (a date must not break)."""
        if heading and len(wrap_text(heading, 10.5, width - 18, True)) > 1:
            one, size = fit_text(heading, 10.5, width - 12, True, max_lines=1, min_size=7.5)
            if len(one) == 1:
                pdf, st = self.pdf, self.st
                x0, inner, w0, low = super()._frame(x, top, width, bottom, " ", hint)
                pdf.text(x + 7, top - 15, one[0], size, True, st["accent"])
                return x0, inner, w0, low
        return super()._frame(x, top, width, bottom, heading, hint)

    def _written(self, x, y, text, width, size=9.0):
        lines, size = fit_text(text, size, width, max_lines=1, min_size=7 if self.small else 8)
        if len(lines) > 1:
            raise ValueError(f"example does not fit: {text}")
        self.pdf.text(x, y, lines[0], size, False, self.st["accent"])

    def _grid(self, x, top, width, bottom, heading="", rows=(), columns=31, label="Habit", marks=None, row_count=None, headers=None):
        if columns <= 16 or width > 400:
            return super()._grid(x, top, width, bottom, heading, rows, columns, label, marks, row_count, headers)
        half = (columns + 1) // 2                                    # 31 boxes on a small page: two rows of days
        names = list(headers or [str(n + 1) for n in range(columns)])
        if heading:
            x0, inner, w0, low = self._frame(x, top, width, bottom, heading)
            x, top, width, bottom = x0, inner - 4, w0, low
        mid = (top + bottom) / 2
        for a, b, up, low in ((0, half, top, mid + 4), (half, columns, mid - 4, bottom)):
            cut = [{c - a for c in row if a <= c < b} for row in marks] if marks else None
            super()._grid(x, up, width, low, "", rows, b - a, label, cut, row_count, names[a:b])

    def _table(self, x, top, width, bottom, heading="", columns=(), shares=None, rows=(), row_h=pdf_book.LINE, first=()):
        """A few printed rows do not grow into giant boxes: free rows follow them."""
        room, want = top - bottom - 40, max(30.0, row_h)
        if first and room / len(first) > max(46.0, row_h):
            first = list(first) + [""] * (int(room / want) - len(first))
        shares = list(shares or [1] * len(columns))
        inner = width                                                 # no heading word may break in the middle
        need = [max([text_width(word, 8, True) for word in c.split()] or [0]) + 9.5 for c in columns]
        for _ in columns:
            cols = [inner * v / sum(shares) for v in shares]
            short = [i for i, (c, n) in enumerate(zip(cols, need)) if c < n - .01]
            if not short or sum(need) > inner:
                break
            free = sum(cols) - sum(max(c, n) if i in short else 0 for i, (c, n) in enumerate(zip(cols, need)))
            rest = sum(c for i, c in enumerate(cols) if i not in short)
            shares = [need[i] if i in short else c * free / rest for i, c in enumerate(cols)]
        super()._table(x, top, width, bottom, heading, columns, shares, rows, row_h, first)

    # ---- page frame -------------------------------------------------------------------------------------------
    def tap(self, rect, key):
        self.links.append((len(self.pdf.pages) - 1, rect, key))

    def sheet(self, title, path=(), sub="", tab=None, side=()):
        """A new page: tabs on the right, the way back above the title. path / side = [(words, key)]."""
        pdf, st = self.pdf, self.st
        pdf.new_page()
        solid = st["kind"] == "bold"
        pad = 9 if solid else 0
        size = 19 if self.small else 23
        top = self.h - 40
        under, tiny = fit_text(sub, 9.5, self.width - 2 * pad, max_lines=1, min_size=8) if sub else ([], 8)
        if len(under) > 3:
            raise ValueError(f"line under the title too long: {sub}")
        foot = top - 12 - size - (14 + 10 * (len(under) - 1) if under else 0) - 8
        if solid:
            pdf.fill(self.left, foot, self.width, self.h - 34 - foot, st["accent"])
        colour, quiet = (st["on_accent"], st["on_accent_soft"]) if solid else (st["ink"], st["muted"])
        x = self.left + pad
        for n, (words, key) in enumerate(path):
            if n:
                pdf.text(x, top - 4, "/", 8, False, quiet)
                x += 7
            pdf.text(x, top - 4, words, 8, True, quiet if solid else st["accent"])
            wide = text_width(words, 8, True)
            self.tap((x - 3, top - 9, x + wide + 3, top + 9), key)
            x += wide + 6
        x = self.right - pad
        for words, key in reversed(side):
            wide = text_width(words, 8, True)
            x -= wide
            pdf.text(x, top - 4, words, 8, True, quiet if solid else st["accent"])
            self.tap((x - 4, top - 9, x + wide + 4, top + 9), key)
            x -= 12
        lines, size = fit_text(title, size, self.width - 2 * pad, True, max_lines=1, min_size=18)
        if len(lines) > 1:
            lines, size = fit_text(title, 18, self.width - 2 * pad, True, max_lines=1, min_size=13)
        if len(lines) > 1:
            raise ValueError(f"title too long for {self.size}: {title}")
        y = top - 12 - size
        pdf.text(self.left + pad, y, lines[0], size, True, colour)
        for n, line in enumerate(under):
            pdf.text(self.left + pad, y - 14 - 10 * n, line, tiny, False, quiet)
        if not solid:
            pdf.fill(self.left, foot, 40, 2.2, st["accent"])
            pdf.line(self.left + 40, foot + .4, self.right, foot + .4, color=st["cell"], width=.6)
        self._tabs(tab)
        self.y = foot - 10
        self._head = (title, "")
        return self.left, self.y, self.width, BOTTOM

    def _tabs(self, active):
        pdf, st = self.pdf, self.st
        x, high = self.w - HOLE - TAB_W, self.h - 34
        step, shown = (high - BOTTOM) / len(self.tabs), set()
        for n, (words, key) in enumerate(self.tabs):
            y = high - (n + 1) * step
            on = key == active and (key, 'index') not in shown      # in a sample several tabs lead to the contents
            shown.add((key, 'index'))
            if st["kind"] == "ink":
                pdf.round_rect(x, y + 1.5, TAB_W, step - 3, 3, stroke=st["ink"] if on else st["cell"], width=1.6 if on else .7)
                colour = st["ink"]
            else:
                full = on != (st["kind"] == "bold")       # calm: the open month is dark; bold: the open month is light
                pdf.round_rect(x, y + 1.5, TAB_W, step - 3, 3, fill=st["accent"] if full else st["soft"], stroke=st["accent"] if on else None)
                colour = st["on_accent"] if full else st["ink"]
            pdf.text_center(x + TAB_W / 2, y + step / 2 - 2.6, words, 7, True, colour)
            self.tap((x - 1, y, self.w, y + step), key)

    def put(self, node, top=None):
        if callable(node):                               # a page of planner_ideas draws itself
            return node(self)
        self.draw(node, self.left, top or self.y, self.width, BOTTOM)

    def save_year(self, path, front, keys, outline, subject):
        """keys = page keys in order. Every link must have a target: a missing one stops the build."""
        where = {key: n for n, key in enumerate(keys)}
        jumps = [(page, rect, where[key]) for page, rect, key in self.links]
        self.pdf.save(path, self.name, meta={"Title": self.name, "Author": "Chilli Gavva", "Subject": subject, "Creator": "Chilli Gavva robot"},
                      outlines=[(words, where[key]) for words, key in outline], page_links=jumps)
        return pack(path, len([1 for page, _rect, _key in self.links if page == 0]))


def pack(path, cover_links):
    """Compress the page drawings of a finished PDF (same words, about a fifth of the size). Returns the bytes.

    The PDF writer guesses links from the words of a cover; only the drawn ones (the first cover_links) may stay."""
    with open(path, "rb") as handle:
        data = handle.read()
    parts = re.split(rb"(?m)^(\d+) 0 obj\n", data)
    out, offsets = bytearray(parts[0]), []
    trailer = re.search(rb"trailer\n<< (.*?) >>", data, re.S).group(1)
    for number, body in zip(parts[1::2], parts[2::2]):
        body = body[:body.index(b"\nendobj\n", body.rfind(b"endstream") if b"endstream" in body else 0)]
        plain = re.match(rb"<< /Length (\d+) >>\nstream\n", body)
        if plain:
            raw = body[plain.end():plain.end() + int(plain.group(1))]
            small = zlib.compress(raw, 6)
            body = b"<< /Length %d /Filter /FlateDecode >>\nstream\n" % len(small) + small + b"\nendstream"
        if cover_links is not None and body.startswith(b"<< /Type /Page "):
            refs = re.search(rb"/Annots \[([^\]]*)\]", body)
            keep = re.findall(rb"\d+ 0 R", refs[1])[:cover_links]
            body, cover_links = body[:refs.start(1)] + b" ".join(keep) + body[refs.end(1):], None
        offsets.append(len(out))
        if int(number) != len(offsets):
            raise ValueError("PDF objects out of order")
        out += number + b" 0 obj\n" + body + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(offsets) + 1}\n0000000000 65535 f \n".encode()
    out += b"".join(b"%010d 00000 n \n" % offset for offset in offsets)
    out += b"trailer\n<< " + trailer + b" >>\nstartxref\n%d\n%%%%EOF\n" % xref
    with open(path, "wb") as handle:
        handle.write(bytes(out))
    return len(out)


# ---- the year ---------------------------------------------------------------------------------------------------
class Year:
    """Everything one planner needs: its dates, its edition and the page list."""

    def __init__(self, edition, size="A4", first_weekday=0, look=None, days=True, year=2027, start_month=1, only_month=None):
        from planner_2027_editions import EDITIONS
        self.ed = EDITIONS[edition] if isinstance(edition, str) else edition
        self.size, self.fw, self.days = size, first_weekday, days
        self.look = look or self.ed.get("look", "calm")
        self.months = month_list(year, start_month)
        self.first, self.last = span(year, start_month)
        self.weeks = weeks(self.first, self.last, first_weekday)
        self.year_name = str(year) if start_month == 1 else f"{year}-{str(year + 1)[2:]}"
        self.only = only_month                 # a free sample shows this month (1-12, place in the planner)
        if only_month:
            self.first = date(*self.months[only_month - 1], 1)
            self.last = date(*self.months[only_month - 1], calendar.monthrange(*self.months[only_month - 1])[1])
            self.weeks = weeks(self.first, self.last, first_weekday)
        if self.year_name != "2027":
            from planner_2027_undated import replace
            self.ed = replace(self.ed, "2027", self.year_name)
        self.name = self.ed["name"]
        if only_month:
            self.name += " Sample"
        self.items = self.plan(year, start_month)
        self.keys = [item.key for item in self.items]
        self.at = {key: n + 1 for n, key in enumerate(self.keys)}

    # ---- keys -----------------------------------------------------------------------------------------------
    def week_of(self, day):
        return day - timedelta((day.weekday() - self.fw) % 7)

    def inside(self, day):
        return self.first <= day <= self.last

    def day_key(self, day):
        """The page of a day; without day pages its week."""
        here = self.days and not (self.only and day > self.first)      # the free sample has one day page
        return f"d{day}" if here else f"w{self.week_of(day)}"

    def has(self, year, month):
        return self.inside(date(year, month, 1))

    # ---- page list --------------------------------------------------------------------------------------------
    def plan(self, year=2027, start_month=1):
        ed, out = self.ed, []

        def add(key, title, group, tab, draw, *args, cal=False):
            out.append(Item(key, title, group, tab, (draw, args), cal))

        add("cover", "Cover", "Start", None, self.draw_cover)
        add("start", "Start here", "Start", "index", self.draw_start)
        add("index", "Contents", "Start", "index", self.draw_index)
        if not self.only:
            add("year", f"{self.year_name} on one page", "The year", "year", self.draw_year, cal=True)
            add("yearplan", f"{self.year_name} in twelve boxes", "The year", "year", self.draw_yearplan, cal=True)
            for number, (title, node, sub) in enumerate(self.common_front(), 1):
                add(f"front{number}", title, "The year", "year", self.draw_node, title, node, sub, "year")
            if year == 2027:                      # the lists end with December 2027; later dates are not checked yet
                later = "" if start_month == 1 else " until December"
                for number, codes in enumerate((("us", "ca"), ("uk", "au"), ("in",)), 1):
                    names = " and ".join(holidays_2027.COUNTRIES[c] for c in codes)
                    add(f"holidays{number}", f"Holidays{later}: {names}" if len(codes) == 1 else f"Holidays{later}: {' / '.join({'us': 'US', 'ca': 'Canada', 'uk': 'UK', 'au': 'Australia'}[c] for c in codes)}",
                        "The year", "year", self.draw_holidays, codes, cal=True)
        for number, (title, node, sub) in enumerate(self.examples(), 1):
            add(f"example{number}", title, "Filled examples", "index", self.draw_example, title, node, sub, cal=True)
        own = ed["pages"] if not self.only else ed["pages"][:self.sample_own()]
        for number, (group, title, node, sub) in enumerate(own, 1):
            add(f"own{number}", title, group, "index", self.draw_node, title, node, sub, "index", group)
        weeks_left, day = list(self.weeks), self.first
        for y, m in self.months:
            if not self.has(y, m):
                continue
            tab, name = f"m{y}-{m}", f"{MONTHS[m - 1]} {y}"
            add(tab, name, "Months", tab, self.draw_month, y, m, cal=True)
            add(f"p{y}-{m}", f"{name}: plan", "", tab, self.draw_monthplan, y, m, cal=True)
            if not self.only:
                add(f"b{y}-{m}", f"{name}: money", "", tab, self.draw_budget, y, m, cal=True)
            end = min(self.last, date(y, m, calendar.monthrange(y, m)[1]))
            while day <= end:
                if weeks_left and max(weeks_left[0], self.first) == day:
                    start = weeks_left.pop(0)
                    add(f"w{start}", f"Week of {label(start)}", "", tab, self.draw_week, start, tab, cal=True)
                if self.days and not (self.only and day > self.first):
                    add(f"d{day}", label(day), "", tab, self.draw_day, day, tab, cal=True)
                day += timedelta(1)
        if not self.only:
            for number, (title, node, sub) in enumerate(self.common_back(), 1):
                add(f"back{number}", title, "Lists and notes", "index", self.draw_node, title, node, sub, "index", "Lists and notes")
        return out

    def sample_own(self):
        return 2

    def common_front(self):
        four = ["January to March", "April to June", "July to September", "October to December"]
        firsts = [self.months[n][1] - 1 for n in (0, 3, 6, 9)]
        four = [f"{MONTHS[n]} to {MONTHS[(n + 2) % 12]}" for n in firsts]
        return [
            ("Goals for the year", R((2, K(L("Work and learning"), L("Home and people"))), (2, K(L("Health and rest", "What feels good to you"), L("Fun and new things"))),
                                     (1.5, T("The three that count most", ["Goal", "Why it matters to me", "First step"], [1.6, 2, 2], [], 22, ["1", "2", "3"]))), "Write freely first, then choose three."),
            ("From goal to steps", R(*[(1, R((.55, K((2, L(f"Goal {n}")), (1, L("Ready by")))), (1.25, T("", ["Step", "When", "Done"], [4, 1.2, .7], [], 20)))) for n in (1, 2, 3)]), "Small steps that fit into one week."),
            ("Four looks back", R(*[(1, T(words, ["What worked", "What I change"], None, [], 20)) for words in four]), "Ten minutes at the end of each quarter."),
            ("Habits over the year", G("", [], 12, "Habit", None, 16, [MONTHS[m - 1][0] if self.size in SMALL else SHORT[m - 1] for _y, m in self.months]), "Write how many days you did it in each month."),
        ]

    def common_back(self):
        names = [MONTHS[m - 1] for _y, m in self.months]
        half = lambda part: R(*[(1, K(*[T(n, ["Day", "Name", "Idea"], [.6, 1.6, 1.4], [], 19) for n in part[i:i + 2]])) for i in (0, 2, 4)])
        import planner_ideas
        own = {title for _group, title, _node, _sub in self.ed["pages"]}
        solvers = [page for page in (planner_ideas.PAGES[key] for key in planner_ideas.SETS["year"]) if page[0] not in own]
        return solvers + [("Birthdays, first half", half(names[:6]), "Copy them into the month pages once."), ("Birthdays, second half", half(names[6:]), ""),
                ("Contacts", T("", ["Name", "Phone or e-mail", "Remember"], [1.6, 2, 1.6], [], 24), "The people you call when something happens."),
                ("Contacts for home and work", T("", ["Who or what", "Name", "Phone or e-mail"], [1.6, 1.6, 2], [], 24, ["Doctor", "Dentist", "School", "Landlord", "Electrician", "Plumber", "Insurance", "Bank"]), "No passwords here, please."),
                ("Waiting for", T("", ["What", "From whom", "Since", "Here"], [2.8, 1.5, .9, .6], [], 22), "Answers, parcels and papers that others owe you."),
                ("Read, watch, visit", K(C("To read"), C("To watch"), C("To visit")), ""),
                ("Notes 1", ("lines", ""), ""), ("Notes 2", ("lines", ""), ""), ("Notes 3", ("dots", ""), "Dots, 6 mm apart: for lists, tables and drawings."), ("Notes 4", ("dots", ""), "")]

    def examples(self):
        """A filled month, its plan and a filled week, all marked EXAMPLE."""
        ex = self.ed["example"]
        y, m = next((ym for ym in self.months if calendar.monthrange(*ym) == (0, 31)), self.months[2])      # the 1st is a Monday, so a school test is never on a Sunday
        name = f"{MONTHS[m - 1]} {y}"
        months = [(f"EXAMPLE: {name}", ("dated", y, m, ex["marks"]), f"{ex['who']} The empty {MONTHS[m - 1]} is yours.")]
        months.append((f"EXAMPLE: {name}, plan", self.monthplan_node(ex), ex["who"]))
        names = [DAY_NAMES[(self.fw + n) % 7] for n in range(7)]
        months.append(("EXAMPLE: a week", R((1.45, K(L("Three main things", "", *ex["week"]["Main"]), L(self.ed["week"], "", *ex["week"]["Box"]))),
                                            (5, ("week", self.fw, ex["week"], names))), ex["who"]))
        return months if not self.only else months[:1]

    # ---- drawing ------------------------------------------------------------------------------------------------
    def build(self, path):
        book = self.book = YearBook(self.size, self.name, self.ed["theme"], self.look, self.tab_list())
        for item in self.items:
            draw, args = item.draw
            before = len(book.pdf.pages)
            draw(*args)
            if len(book.pdf.pages) != before + 1:
                raise ValueError(f"{item.key} must be one page")
        outline = [(i.title, i.key) for i in self.items if i.group or i.key[0] in "w"]
        size = book.save_year(path, 1, self.keys, outline, f"{self.year_name} planner")
        if size > MAX_BYTES:
            raise ValueError(f"{path}: {size} bytes is more than the limit")
        return {"pages": len(self.items), "bytes": size, "links": len(book.links), "own": len([i for i in self.items if i.key.startswith("own")])}

    def tab_list(self):
        tabs = [("All", "index"), (self.year_name if len(self.year_name) == 4 else "Year", "year" if not self.only else "index")]
        for y, m in self.months:
            tabs.append((SHORT[m - 1], f"m{y}-{m}" if self.has(y, m) else "index"))
        return tabs

    def draw_node(self, title, node, sub, tab, group=""):
        self.book.sheet(title, [("Contents", "index")], sub, tab)
        self.book.put(node)

    def draw_example(self, title, node, sub):
        self.book.sheet(title, [("Contents", "index")], sub, "index")
        if node[0] == "dated":
            self.grid(node[1], node[2], self.book.y, BOTTOM, node[3], links=False)
        else:
            self.book.put(node)

    def draw_cover(self):
        """The year as 365 dots: twelve rows, one dot for each day, weekends in the light colour."""
        book, pdf, st = self.book, self.book.pdf, self.book.st
        pdf.new_page()
        w, h, small = book.w, book.h, book.small
        kind = st["kind"]
        low = h * .30
        if kind == "bold":
            pdf.fill(0, low, w, h - low, st["accent"])
        elif kind == "calm":
            pdf.fill(0, low, w, h - low, st["soft"])
        else:
            pdf.round_rect(HOLE, low, w - 2 * HOLE, h - low - HOLE, 8, stroke=st["ink"], width=1.4)
        pad = HOLE + (16 if kind == "ink" else 4)
        room = w - 2 * pad
        big, soft = (st["on_accent"], st["on_accent_soft"]) if kind == "bold" else (st["accent"], st["muted"])
        title = self.name.replace(self.year_name, "").strip()
        size = (92 if small else 132) if len(self.year_name) == 4 else (62 if small else 92)
        y = h - HOLE - 14 - size * .78
        pdf.text(pad - size * .05, y, self.year_name, size, True, big)
        book.tap((pad, y - 6, w - pad, y + size * .8), "index" if self.only else "year")
        lines, small_size = fit_text(title, 22 if small else 32, room, True, max_lines=2, min_size=16)
        y -= 14
        for line in lines:
            y -= small_size * 1.2
            pdf.text(pad, y, line, small_size, True, big if kind == "bold" else st["ink"])
        book.tap((pad, y - 4, w - pad, y + small_size * 1.2 * len(lines)), "index")
        y -= 8
        for line in wrap_text(self.ed["tag"], 9.5 if small else 12, room):
            y -= 13 if small else 16
            pdf.text(pad, y, line, 9.5 if small else 12, False, soft)
        top, bottom = y - 22, low + 20
        row, col = (top - bottom) / 12, (room - 26) / 31
        radius = min(row, col) * .33
        for n, (yy, m) in enumerate(self.months):
            cy = top - (n + .5) * row
            pdf.text(pad, cy - 2.5, SHORT[m - 1], 7, True, soft)
            book.tap((pad, cy - row / 2, w - pad, cy + row / 2), f"m{yy}-{m}" if self.has(yy, m) else "index")
            for d in range(1, calendar.monthrange(yy, m)[1] + 1):
                free = date(yy, m, d).weekday() > 4
                cx = pad + 26 + (d - .5) * col
                if kind == "ink":
                    pdf.circle(cx, cy, radius, fill=None if free else st["cell"], stroke=st["cell"], width=.6)
                elif free:
                    pdf.circle(cx, cy, radius * .9, stroke=big, width=.8)
                else:
                    pdf.circle(cx, cy, radius, fill=big)
        first, last = self.months[0], self.months[-1]
        week = f"Weeks start on {DAY_NAMES[self.fw]}"
        pdf.text(pad, low - 26, f"{MONTHS[self.only - 1]} {first[0]}" if self.only else f"{MONTHS[first[1] - 1]} {first[0]} to {MONTHS[last[1] - 1]} {last[0]}", 11, True, st["ink"])
        pdf.text(pad, low - 42, f"{week}. {len(self.items)} pages. " + ("A free sample of one month." if self.only else "Every day has its page." if self.days else "The edition without day pages."), 9, False, st["muted"])
        pdf.text(pad, 104, "THIS PLANNER BELONGS TO", 8, True, st["accent"], 1)
        pdf.line(pad, 74, w - pad, 74, color=st["muted"], width=.8)

    def draw_start(self):
        book = self.book
        who = self.ed["who"]
        book.sheet("Start here", [("Contents", "index")], f"Made for {who}.", "index")
        steps = [f"Go to Contents (the tab All) and look at the pages made for {self.ed['short_who']}.", "Write fixed dates into the month pages: birthdays, trips, last days.",
                 self.ed["first_step"], "On the day before a new week, write three main things on the week page." ,
                 "Leave pages empty without guilt. A planner is a tool, not a test."]
        if self.only:
            steps[1] = "This is a free sample with one month. Write in it, print it, see if it suits you."
        size = 8.6 if book.small else 10
        book.h2("Five small steps", 30)
        book.steps(steps, size)
        book.h2("On paper", 30)
        book.bullets([f"This file is made for {SIZES[self.size]} paper. Print at 100 % or actual size.", "The empty strip on both sides is wide enough for a punch hole, also when you print on two sides.",
                      "Print one month at a time; the pages of a month stand together."], size)
        if not self.only:
            rows = []
            for n, (y, m) in enumerate(self.months):
                a = self.at[f"m{y}-{m}"]
                b = self.at[f"m{self.months[n + 1][0]}-{self.months[n + 1][1]}"] - 1 if n < 11 else self.at["back1"] - 1
                rows.append((f"{SHORT[m - 1]}", f"{a} to {b}", f"m{y}-{m}"))
            cols = 4 if not book.small else 3
            wide = book.width / cols
            book.y -= 2
            high = 13 if book.small else 15
            for n, (short, pages, key) in enumerate(rows):
                line, c = divmod(n, cols)
                x, y = book.left + c * wide, book.y - (line + 1) * high
                book.pdf.text(x + 4, y, short, size, True, book.st["accent"])
                book.pdf.text(x + 28, y, pages, size, False, book.st["ink"])
                book.tap((x, y - 3, x + wide - 6, y + high - 4), key)
            book.y -= high * -(-len(rows) // cols) + 6
        book.h2("On a tablet", 30)
        book.bullets(["Open the PDF in an app that can write on PDF files.", "Tabs, dates and week numbers are links. In reading mode a tap opens the page; in pen mode the same tap draws a dot.",
                      "The words above each title lead back: day, week, month, year."], size)
        if book.y - BOTTOM > 60:
            book.draw(("lines", "The first thing I want from this year" if not self.only else "What I like, what is missing"), book.left, book.y - 2, book.width, BOTTOM)

    def draw_index(self):
        book, pdf, st = self.book, self.book.pdf, self.book.st
        book.sheet("Contents", [], "Tap a line. The tab All brings you back here from every page.", "index")
        rows, last = [], None
        for item in self.items:
            if not item.group or item.group == "Start":
                continue
            if item.group != last:
                rows.append((item.group, None))
                last = item.group
            rows.append((item.title, item.key))
        if self.only:                       # the sample says honestly what it does not have
            rows += [("Weeks and days", None), ("Week pages of this month", f"w{self.weeks[0]}"), ("A day page", f"d{self.first}")]
            full = Year(self.ed, self.size, self.fw)
            rows.append((f"Only in the full planner, {len(full.items)} pages", None))
            rows += [("Eleven more months, a page for every day", ""), ("The year on one page, holidays, goals, money", "")]
            rows += [(title, "") for _group, title, *_ in self.ed["pages"][self.sample_own():]]
        cols = 2
        per = pdf_book.split_rows(rows, lambda row: row[1] is None, lambda: ("", None))
        step = min(17.0, (book.y - BOTTOM - 4) / per)
        if step < 9.5:
            raise ValueError("too many lines in the contents")
        wide = (book.width - 14) / 2
        size = min(9.0, step - 2.2)
        for n, (words, key) in enumerate(rows):
            c, r = divmod(n, per)
            x, y = book.left + c * (wide + 14), book.y - (r + 1) * step + 4
            if key == "":
                text, fit = fit_text(words, size, wide - 6, max_lines=1, min_size=7)
                pdf.text(x + 3, y, text[0], fit, False, st["muted"])
                continue
            if not key:
                if words:
                    pdf.text(x, y, words.upper(), max(7, size - .8), True, st["accent"], .5)
                    pdf.line(x, y - 3, x + wide, y - 3, color=st["accent"], width=.6)
                continue
            number = str(self.at[key])
            text, fit = fit_text(words, size, wide - 28, max_lines=1, min_size=7)
            pdf.text(x + 3, y, text[0] if len(text) == 1 else words[:40], fit, False, st["ink"])
            pdf.text_right(x + wide, y, number, size, False, st["muted"])
            book.tap((x, y - 3, x + wide, y + step - 3), key)

    def draw_year(self):
        book, pdf, st = self.book, self.book.pdf, self.book.st
        _x, top, _w, _b = book.sheet(f"{self.year_name} on one page", [("Contents", "index")], "Tap a month name or a date.", "year")
        gap = 9 if book.small else 14
        cw, ch = (book.width - 2 * gap) / 3, (top - BOTTOM - 3 * gap) / 4
        names = [DAY_NAMES[(self.fw + n) % 7][0] for n in range(7)]
        for n, (y, m) in enumerate(self.months):
            r, c = divmod(n, 3)
            x0, y0 = book.left + c * (cw + gap), top - r * (ch + gap)
            if st.get("soft"):
                pdf.fill(x0, y0 - 17, cw, 17, st["soft"])
            pdf.rect(x0, y0 - ch, cw, ch, color=st["cell"], width=.7)
            pdf.text(x0 + 5, y0 - 12.5, MONTHS[m - 1] + (f" {y}" if len(self.year_name) > 4 and not book.small else ""), 9.5, True, st["accent"])
            book.tap((x0, y0 - 17, x0 + cw, y0), f"m{y}-{m}")
            col, row = (cw - 6) / 7, (ch - 30) / 6
            for i, name in enumerate(names):
                pdf.text_center(x0 + 3 + col * (i + .5), y0 - 26, name, 7, True, st["muted"])
            for wr, week in enumerate(calendar.Calendar(self.fw).monthdatescalendar(y, m)):
                for wc, day in enumerate(week):
                    if day.month != m:
                        continue
                    cx, cy = x0 + 3 + col * wc, y0 - 29 - (wr + 1) * row
                    if st.get("weekend") and day.weekday() > 4:
                        pdf.fill(cx + .5, cy + .5, col - 1, row - 1, st["weekend"])
                    pdf.text_center(cx + col / 2, cy + row / 2 - 2.6, str(day.day), 7 if book.small else 8, day.weekday() > 4 and st["kind"] == "ink", st["ink"])
                    book.tap((cx, cy, cx + col, cy + row), self.day_key(day))

    def draw_yearplan(self):
        book = self.book
        _x, top, _w, _b = book.sheet(f"{self.year_name} in twelve boxes", [("Contents", "index")], "Trips, birthdays, big dates: the whole year in one look.", "year")
        gap = pdf_book.GAP
        cw, ch = (book.width - 2 * gap) / 3, (top - BOTTOM - 3 * gap) / 4
        for n, (y, m) in enumerate(self.months):
            r, c = divmod(n, 3)
            x0, y0 = book.left + c * (cw + gap), top - r * (ch + gap)
            book.draw(("lines", MONTHS[m - 1]), x0, y0, cw, y0 - ch)
            book.tap((x0, y0 - 22, x0 + cw, y0), f"m{y}-{m}")

    def draw_holidays(self, codes):
        book, pdf, st = self.book, self.book.pdf, self.book.st
        title = next(i.title for i in self.items if i.draw == (self.draw_holidays, (codes,)))
        _x, top, _w, _b = book.sheet(title, [("Contents", "index")], f"From the official lists, read on {holidays_2027.READ_ON}. Check your own state or employer.", "year")
        lists = [(code, [h for h in holidays_2027.holidays(code) if self.inside(h.day)]) for code in codes]
        count = sum(len(rows) + 3 for _code, rows in lists)
        step = min(20.0, (top - BOTTOM - 6) / count)
        size = min(9.5, step - 3.5)
        y = top - 2
        for code, rows in lists:
            y -= step
            pdf.text(book.left, y + 2, holidays_2027.COUNTRIES[code], 11, True, st["accent"])
            pdf.line(book.left, y - 3, book.right, y - 3, color=st["accent"], width=.8)
            for h in rows:
                y -= step
                pdf.text(book.left + 2, y, f"{DAY_NAMES[h.day.weekday()][:3]} {h.day.day} {SHORT[h.day.month - 1]}", size, True, st["ink"])
                extra = (" (day off)" if h.kind == "off" else "") + (f", {h.where}" if h.where else "")
                words, fit = fit_text(h.name + extra, size, book.width - 66, max_lines=1, min_size=7)
                pdf.text(book.left + 64, y, words[0], fit, False, st["ink"])
                pdf.line(book.left, y - 4, book.right, y - 4, color=st["cell"], width=.4)
                book.tap((book.left, y - 3, book.right, y + step - 4), self.day_key(h.day))
            y -= step
            for n, line in enumerate(wrap_text(holidays_2027.NOTES[code], 8, book.width)):
                pdf.text(book.left, y - 9 * n, line, 8, False, st["muted"])
            y -= step
        if y - BOTTOM > 70:
            book.draw(T("My own free days", ["From", "To", "What", "Asked", "Agreed"], [1, 1, 2.4, .8, .8], [], 20), book.left, y + 8, book.width, BOTTOM)

    # ---- months ---------------------------------------------------------------------------------------------------
    def around(self, y, m):
        n = self.months.index((y, m))
        out = []
        for words, k in (("< " + SHORT[(m - 2) % 12], n - 1), (SHORT[m % 12] + " >", n + 1)):
            if 0 <= k < 12 and self.has(*self.months[k]):
                out.append((words, "m%d-%d" % self.months[k]))
        return out

    def grid(self, y, m, top, bottom, marks=None, links=True):
        """The month: week numbers on the left, one box for each day, light numbers for the days of other months."""
        book, pdf, st = self.book, self.book.pdf, self.book.st
        side, head = 17, 16
        rows = calendar.Calendar(self.fw).monthdatescalendar(y, m)
        col, row = (book.width - side) / 7, (top - bottom - head) / len(rows)
        x0 = book.left + side
        if st.get("soft"):
            pdf.fill(book.left, top - head, book.width, head, st["soft"])
        for i in range(7):
            pdf.text_center(x0 + col * (i + .5), top - 11.5, DAY_NAMES[(self.fw + i) % 7][:3], 8.5, True, st["accent"])
        for r, week in enumerate(rows):
            low = top - head - (r + 1) * row
            pdf.rect(book.left, low, side, row, color=st["cell"], width=.6)
            pdf.text_center(book.left + side / 2, low + row / 2 - 3, str(week_number(week[0], self.fw, span(self.months[0][0], self.months[0][1])[0])), 8, True, st["muted"])
            if links:
                book.tap((book.left, low, x0, low + row), f"w{week[0]}")
            for c, day in enumerate(week):
                x = x0 + c * col
                if st.get("weekend") and day.weekday() > 4 and day.month == m:
                    pdf.fill(x, low, col, row, st["weekend"])
                pdf.rect(x, low, col, row, color=st["cell"], width=.7)
                here = day.month == m
                pdf.text(x + 4, low + row - (11 if book.small else 13), str(day.day), 9 if here else 7.5, here, st["ink"] if here else st["faded"])
                if links and here:
                    book.tap((x, low, x + col, low + row), self.day_key(day))
                size = 7 if book.small else 8
                words = (marks or {}).get(day.day, "") if here else ""
                for n, line in enumerate(wrap_text(words, size, col - 7) if words else []):
                    pdf.text(x + 4, low + row - (21 if book.small else 25) - (size + 1.5) * n, line, size, False, st["accent"])
                    if row - (21 if book.small else 25) - (size + 1.5) * n < 2:
                        raise ValueError(f"month note too long: {words}")

    def draw_month(self, y, m):
        book = self.book
        _x, top, _w, _b = book.sheet(f"{MONTHS[m - 1]} {y}", [(self.year_name, "year" if not self.only else "index")], "", f"m{y}-{m}",
                                     [("Plan", f"p{y}-{m}")] + ([] if self.only else [("Money", f"b{y}-{m}")]) + self.around(y, m))
        strip = 62 if book.small else 104
        self.grid(y, m, top, BOTTOM + strip + 10)
        book.draw(K(L("Do not forget"), L("Next month")), book.left, BOTTOM + strip, book.width, BOTTOM)

    def monthplan_node(self, ex=None):
        box = self.ed["month"]
        ex = ex or {}
        rows = ex.get("plan", {})
        return R((1.2, K(L("Main goal of the month", "", *rows.get("goal", ())), L("Dates that count", "", *rows.get("dates", ())))),
                 (2, K(C("To do", *rows.get("todo", ()), done=rows.get("done", ())), L(box, "", *rows.get("box", ())))),
                 (3.1 if self.size in SMALL else 1.7, G("Tick the days", rows.get("habits", ()), 31, "Habit", rows.get("marks"), 3 if self.size in SMALL else 5)),
                 (1, K(L("What was good", "", *rows.get("good", ())), L("What I change", "", *rows.get("change", ())))))

    def draw_monthplan(self, y, m):
        self.book.sheet(f"{MONTHS[m - 1]}: plan", [(self.year_name, "year" if not self.only else "index"), (MONTHS[m - 1], f"m{y}-{m}")], "", f"m{y}-{m}", self.around(y, m))
        self.book.put(self.monthplan_node())

    def draw_budget(self, y, m):
        self.book.sheet(f"{MONTHS[m - 1]}: money", [(self.year_name, "year"), (MONTHS[m - 1], f"m{y}-{m}")], "Write what you planned and what it really was. For your own records.", f"m{y}-{m}", self.around(y, m))
        lines = self.ed.get("money", ["Income", "Home", "Food", "Travel to work", "Bills", "Family", "Clothes", "Free time", "Savings", "Other"])
        self.book.put(R((3.2, T("Month in numbers", ["What", "Planned", "Real", "Difference"], [1.8, 1, 1, 1], [], 20, lines + ["Total"])),
                        (2, K((1.3, T("Bills", ["Bill", "Due", "Paid"], [2.4, .9, .8], [], 20)), (1, T("Bigger costs", ["What", "Amount"], [2, 1], [], 20))))))

    # ---- weeks and days ----------------------------------------------------------------------------------------------
    def draw_week(self, start, tab):
        book = self.book
        y, m = map(int, tab[1:].split("-"))
        number = week_number(start, self.fw, span(self.months[0][0], self.months[0][1])[0])
        side = [(words, f"w{start + timedelta(n)}") for words, n in (("< Week before", -7), ("Week after >", 7)) if start + timedelta(n) in self.weeks]
        book.sheet(f"Week of {label(start)}", [(self.year_name, "year" if not self.only else "index"), (MONTHS[m - 1], tab)], f"Week {number}", tab, side)
        days = [start + timedelta(n) for n in range(7)]
        top, gap, small = book.y, 8, book.small
        head = 78 if small else 96
        book.draw(K(L("Three main things"), L(self.ed["week"])), book.left, top, book.width, top - head)
        top -= head + gap
        cw, ch = (book.width - gap) / 2, (top - BOTTOM - 3 * gap) / 4
        for n in range(8):
            c, r = divmod(n, 4)
            x, y0 = book.left + c * (cw + gap), top - r * (ch + gap)
            words = f"{DAY_NAMES[days[n].weekday()]} {label(days[n])}" if n < 7 else "Notes and next week"
            book.draw(("lines", words), x, y0, cw, y0 - ch)
            if n < 7 and self.inside(days[n]) and self.days and self.day_key(days[n]) in self.at:
                book.tap((x, y0 - 22, x + cw, y0), self.day_key(days[n]))

    def draw_day(self, day, tab):
        book = self.book
        start = self.week_of(day)
        number = week_number(start, self.fw, span(self.months[0][0], self.months[0][1])[0])
        side = [(words, f"d{day + timedelta(n)}") for words, n in (("< " + DAY_NAMES[(day - timedelta(1)).weekday()][:3], -1), (DAY_NAMES[(day + timedelta(1)).weekday()][:3] + " >", 1))
                if f"d{day + timedelta(n)}" in self.at]
        done = (day - self.first).days + 1
        total = (self.last - self.first).days + 1
        if self.only:                       # the free sample: one page without a date, to copy
            book.sheet("My day", [(self.year_name, "index"), (MONTHS[day.month - 1], tab)], "Date: ______________    Copy this page for every full day. In the full planner each day has its own.", tab, [])
            return book.put(self.ed["day"](day))
        book.sheet(label(day), [(self.year_name, "year"), (MONTHS[day.month - 1], tab), (f"Week {number}", f"w{start}")],
                   f"{DAY_NAMES[day.weekday()]}, day {done} of {total}", tab, side)
        book.put(self.ed["day"](day))


def build(path, edition="everyday", size="A4", first_weekday=0, look=None, days=True, year=2027, start_month=1, only_month=None):
    return Year(edition, size, first_weekday, look, days, year, start_month, only_month).build(path)
