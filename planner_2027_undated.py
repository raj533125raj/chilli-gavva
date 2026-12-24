"""planner_2027_undated.py — the year planner that never gets old (V1-F): dates without weekdays, 366 day pages, 53 free weeks.

Same editions, papers, looks and links as planner_2027.Year. The buyer writes the year once and circles the weekday.
"""
from planner_2027 import BOTTOM, DAY_NAMES, MONTHS, SHORT, SMALL, HOLE, Year, YearBook, fit_text
from planner_pages import K, L

DAYS = (31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)


class Undated(Year):
    def __init__(self, edition, size="A4", first_weekday=0, look=None, days=True):
        super().__init__(edition, size, first_weekday, look, days, year=2028)      # 2028 only lends its 366 days
        self.year_name = "The year"
        self.ed = replace(replace(self.ed, "2027", "the year"), " on real dates", "")
        self.name = "Undated " + self.name.replace("2028", "").strip()
        self.items = self.pages()
        self.keys = [item.key for item in self.items]
        self.at = {key: n + 1 for n, key in enumerate(self.keys)}

    def pages(self):
        from planner_2027 import Item
        out = []

        def add(key, title, group, tab, draw, *args, cal=False):
            out.append(Item(key, title, group, tab, (draw, args), cal))

        add("cover", "Cover", "Start", None, self.draw_cover)
        add("start", "Start here", "Start", "index", self.draw_start)
        add("index", "Contents", "Start", "index", self.draw_index)
        add("year", "All days of a year", "The year", "year", self.draw_year, cal=True)
        add("yearplan", "The year in twelve boxes", "The year", "year", self.draw_yearplan, cal=True)
        for number, (title, node, sub) in enumerate(self.common_front(), 1):
            add(f"front{number}", title, "The year", "year", self.draw_node, title, node, sub, "year")
        for number, (title, node, sub) in enumerate(self.examples(), 1):
            add(f"example{number}", title, "Filled examples", "index", self.draw_example, title, node, sub, cal=True)
        for number, (group, title, node, sub) in enumerate(self.ed["pages"], 1):
            add(f"own{number}", title, group, "index", self.draw_node, title, node, sub, "index", group)
        for y, m in self.months:
            tab, name = f"m{y}-{m}", MONTHS[m - 1]
            add(tab, name, "Months", tab, self.draw_month, y, m, cal=True)
            add(f"p{y}-{m}", f"{name}: plan", "", tab, self.draw_monthplan, y, m, cal=True)
            add(f"b{y}-{m}", f"{name}: money", "", tab, self.draw_budget, y, m, cal=True)
            if self.days:
                for d in range(1, DAYS[m - 1] + 1):
                    add(f"d{m}-{d}", f"{d} {name}", "", tab, self.draw_day, (m, d), tab, cal=True)
        for n in range(1, 54):
            add(f"w{n}", f"Week {n}", "Weeks" if n == 1 else "", "w1", self.draw_week, n, "w1", cal=True)
        for number, (title, node, sub) in enumerate(self.common_back(), 1):
            add(f"back{number}", title, "Lists and notes", "index", self.draw_node, title, node, sub, "index", "Lists and notes")
        return out

    def examples(self):
        (first, *rest) = super().examples()
        ex = self.ed["example"]
        return [("EXAMPLE: a filled month", ("undated", ex["marks"]), f"{ex['who']} In this year March began on a {DAY_NAMES[0]}.")] + \
            [(title.replace(" 2028", ""), node, sub) for title, node, sub in rest]

    def tab_list(self):
        return [("All", "index"), ("Year", "year"), ("Wk", "w1")] + [(SHORT[m - 1], f"m{y}-{m}") for y, m in self.months]

    def outline(self):
        return [(i.title, i.key) for i in self.items if i.group or i.key[0] == "w"]

    # ---- pages of its own ------------------------------------------------------------------------------------------
    def draw_cover(self):
        book, pdf, st = self.book, self.book.pdf, self.book.st
        pdf.new_page()
        w, h, small, kind = book.w, book.h, book.small, st["kind"]
        low = h * .30
        if kind == "ink":
            pdf.round_rect(HOLE, low, w - 2 * HOLE, h - low - HOLE, 8, stroke=st["ink"], width=1.4)
        else:
            pdf.fill(0, low, w, h - low, st["accent"] if kind == "bold" else st["soft"])
        pad = HOLE + (16 if kind == "ink" else 4)
        room = w - 2 * pad
        big, soft = (st["on_accent"], st["on_accent_soft"]) if kind == "bold" else (st["accent"], st["muted"])
        size = 54 if small else 84
        y = h - HOLE - 22 - size * .78
        pdf.text(pad - 2, y, "Any year", size, True, big)
        book.tap((pad, y - 6, w - pad, y + size * .8), "year")
        lines, title = fit_text(self.name, 21 if small else 30, room, True, max_lines=2, min_size=16)
        y -= 14
        for line in lines:
            y -= title * 1.2
            pdf.text(pad, y, line, title, True, big if kind == "bold" else st["ink"])
        y -= 8
        for line in fit_text(self.ed["tag"], 9.5 if small else 12, room, max_lines=2, min_size=8)[0]:
            y -= 13 if small else 16
            pdf.text(pad, y, line, 9.5 if small else 12, False, soft)
        top, bottom = y - 22, low + 20
        row, col = (top - bottom) / 12, (room - 26) / 31
        for n, (yy, m) in enumerate(self.months):
            cy = top - (n + .5) * row
            pdf.text(pad, cy - 2.5, SHORT[m - 1], 7, True, soft)
            book.tap((pad, cy - row / 2, w - pad, cy + row / 2), f"m{yy}-{m}")
            for d in range(DAYS[m - 1]):
                pdf.circle(pad + 26 + (d + .5) * col, cy, min(row, col) * .3, stroke=st["cell"] if kind == "ink" else big, width=.8)
        pdf.text(pad, low - 26, "Start on any day, in any year", 11, True, st["ink"])
        pdf.text(pad, low - 42, f"{len(self.items)} pages. " + ("Every date has its page; you circle the weekday." if self.days else "The edition without day pages."), 9, False, st["muted"])
        pdf.text(pad, 104, "THIS PLANNER BELONGS TO", 8, True, st["accent"], 1)
        pdf.line(pad, 74, w - pad, 74, color=st["muted"], width=.8)

    def draw_start(self):
        book = self.book
        book.sheet("Start here", [("Contents", "index")], f"Made for {self.ed['who']}.", "index")
        size = 8.6 if book.small else 10
        book.h2("Five small steps", 30)
        book.steps(["Open the page of the month you are in; you do not have to wait for January.",
                    "Look at any calendar: on which weekday does the month begin? Write the numbers into the boxes.",
                    self.ed["first_step"], "Take the next free week page and write its first and last day at the top.",
                    "On a day page, circle the weekday. The date is printed already."], size)
        book.h2("On paper", 30)
        book.bullets([f"This file is made for {'Half Letter' if self.size == 'HalfLetter' else 'US Letter' if self.size == 'Letter' else self.size} paper. Print at 100 % or actual size.",
                      "The empty strip on both sides is wide enough for a punch hole.", "Print it again next year: nothing in it gets old."], size)
        book.h2("On a tablet", 30)
        book.bullets(["Open the PDF in an app that can write on PDF files.", "Keep the empty file, and make one copy for each year.",
                      "Tabs and day numbers are links. In reading mode a tap opens the page."], size)
        if book.y - BOTTOM > 60:
            book.draw(("lines", "The first thing I want from this year"), book.left, book.y - 2, book.width, BOTTOM)

    def draw_year(self):
        """Every date of a year in one table, months across: a number is a link to its day (or month)."""
        book, pdf, st = self.book, self.book.pdf, self.book.st
        _x, top, _w, _b = book.sheet("All days of a year", [("Contents", "index")], "Tap a number. On paper, mark birthdays and free days.", "year")
        col, row = book.width / 12, (top - BOTTOM - 18) / 31
        if st.get("soft"):
            pdf.fill(book.left, top - 18, book.width, 18, st["soft"])
        for n, (y, m) in enumerate(self.months):
            x = book.left + n * col
            pdf.text_center(x + col / 2, top - 12.5, SHORT[m - 1], 8.5 if not book.small else 7.5, True, st["accent"])
            book.tap((x, top - 18, x + col, top), f"m{y}-{m}")
            for d in range(1, DAYS[m - 1] + 1):
                low = top - 18 - d * row
                pdf.rect(x, low, col, row, color=st["cell"], width=.5)
                pdf.text(x + 3, low + row / 2 - 2.7, str(d), 7.5, True, st["ink"])
                book.tap((x, low, x + col, low + row), f"d{m}-{d}" if self.days else f"m{y}-{m}")

    def boxes(self, top, bottom, marks=None):
        """An empty month of six weeks; with marks it is the filled example (a month that begins on the first box)."""
        book, pdf, st = self.book, self.book.pdf, self.book.st
        col, head, rows = book.width / 7, 16, 5 if marks else 6
        row = (top - bottom - head) / rows
        if st.get("soft"):
            pdf.fill(book.left, top - head, book.width, head, st["soft"])
        from planner_2027 import wrap_text
        for i in range(7):
            pdf.text_center(book.left + col * (i + .5), top - 11.5, DAY_NAMES[(self.fw + i) % 7][:3], 8.5, True, st["accent"])
        for n in range(7 * rows):
            r, c = divmod(n, 7)
            x, low = book.left + c * col, top - head - (r + 1) * row
            if st.get("weekend") and (self.fw + c) % 7 > 4:
                pdf.fill(x, low, col, row, st["weekend"])
            pdf.rect(x, low, col, row, color=st["cell"], width=.7)
            pdf.rect(x, low + row - 14, 16, 14, color=st["cell"], width=.5)
            day = n + 1 - (-self.fw) % 7                     # Monday is the 1st in the example
            if marks and 1 <= day <= 31:
                pdf.text(x + 3, low + row - 11, str(day), 8.5, True, st["accent"])
                size = 7 if book.small else 8
                for k, line in enumerate(wrap_text(marks[day], size, col - 7) if day in marks else []):
                    pdf.text(x + 4, low + row - 24 - (size + 1.5) * k, line, size, False, st["accent"])

    def draw_example(self, title, node, sub):
        self.book.sheet(title, [("Contents", "index")], sub, "index")
        if node[0] == "undated":
            self.boxes(self.book.y, BOTTOM, node[1])
        else:
            self.book.put(node)

    def draw_month(self, y, m):
        book, pdf, st = self.book, self.book.pdf, self.book.st
        _x, top, _w, _b = book.sheet(MONTHS[m - 1], [("Year", "year")], "", f"m{y}-{m}",
                                     [("Plan", f"p{y}-{m}"), ("Money", f"b{y}-{m}")] + self.around(y, m))
        low = BOTTOM
        if self.days:                                    # one row of numbers: the links to the day pages
            step, high = book.width / DAYS[m - 1], 20
            pdf.text(book.left, BOTTOM + high + 4, "Day pages", 8, True, st["muted"])
            for d in range(1, DAYS[m - 1] + 1):
                x = book.left + (d - 1) * step
                pdf.rect(x, BOTTOM, step, high, color=st["cell"], width=.5)
                pdf.text_center(x + step / 2, BOTTOM + 7, str(d), 7, True, st["accent"])
                book.tap((x, BOTTOM, x + step, BOTTOM + high + 2), f"d{m}-{d}")
            low += high + 18
        strip = 56 if book.small else 90
        self.boxes(top, low + strip + 10)
        book.draw(K(L("Do not forget"), L("Next month")), book.left, low + strip, book.width, low)

    def draw_monthplan(self, y, m):
        self.book.sheet(f"{MONTHS[m - 1]}: plan", [("Year", "year"), (MONTHS[m - 1], f"m{y}-{m}")], "", f"m{y}-{m}", self.around(y, m))
        self.book.put(self.monthplan_node())

    def draw_week(self, n, tab):
        book, pdf, st = self.book, self.book.pdf, self.book.st
        side = [(words, f"w{k}") for words, k in (("< Week before", n - 1), ("Week after >", n + 1)) if 1 <= k <= 53]
        book.sheet(f"Week {n}", [("Year", "year"), ("Contents", "index")], "First and last day:", tab, side)
        x, y = book.left + (9 if st["kind"] == "bold" else 0) + 88, book.y + 18
        for words, start in (("from", 0), ("to", 95)):
            colour = st["on_accent_soft"] if st["kind"] == "bold" else st["muted"]
            pdf.text(x + start, y + 1, words, 8.5, False, colour)
            pdf.line(x + start + 24, y, x + start + 84, y, color=colour, width=.7)
        top, gap = book.y, 8
        head = 78 if book.small else 96
        book.draw(K(L("Three main things"), L(self.ed["week"])), book.left, top, book.width, top - head)
        top -= head + gap
        cw, ch = (book.width - gap) / 2, (top - BOTTOM - 3 * gap) / 4
        for k in range(8):
            c, r = divmod(k, 4)
            left, y0 = book.left + c * (cw + gap), top - r * (ch + gap)
            book.draw(("lines", DAY_NAMES[(self.fw + k) % 7] if k < 7 else "Notes and next week"), left, y0, cw, y0 - ch)

    def draw_day(self, day, tab):
        from datetime import date
        book, pdf, st = self.book, self.book.pdf, self.book.st
        m, d = day
        order = [f"d{mm}-{dd}" for mm in range(1, 13) for dd in range(1, DAYS[mm - 1] + 1)]
        here = order.index(f"d{m}-{d}")
        side = [(words, order[k]) for words, k in (("< Day before", here - 1), ("Day after >", here + 1)) if 0 <= k < len(order)]
        book.sheet(f"{d} {MONTHS[m - 1]}", [("Year", "year"), (MONTHS[m - 1], tab), ("Weeks", "w1")], "Circle the weekday:", tab, side)
        bold = st["kind"] == "bold"
        x, y = book.left + (9 if bold else 0) + 100, book.y + 18
        step = min(30, (book.right - x - 10) / 7)
        for k in range(7):
            pdf.text_center(x + step * (k + .5), y, DAY_NAMES[(self.fw + k) % 7][:3 if not book.small else 2], 9, True, st["on_accent"] if bold else st["ink"])
        book.put(self.ed["day"](date(2028, m, d)))


def replace(value, old, new):
    """The same words with another year, through every list and layout of an edition."""
    if isinstance(value, str):
        return value.replace(old, new)
    if isinstance(value, dict):
        return {key: replace(item, old, new) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return type(value)(replace(item, old, new) for item in value)
    return value


def build(path, edition="everyday", size="A4", first_weekday=0, look=None, days=True):
    return Undated(edition, size, first_weekday, look, days).build(path)
