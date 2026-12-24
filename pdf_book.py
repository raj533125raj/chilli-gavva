"""pdf_book.py — the page engine of the deeper PDF packs (T2): resume help guide, planners, workspace guide.

A Book draws on pdf_design.Pdf (embedded fonts, page numbers, print contract) and adds what a paid pack needs:
a cover, a contents page with links, bookmarks, a "Contents" link on every page, text pages that flow, and page
layouts written as plain data:

    ("rows", [(2, ("lines", "Top 3")), (1, ("cols", [(1, ("checks", "Tasks")), (1, ("lines", "Notes"))]))])

Rules kept here for every page: margins of at least 10 mm, writing lines at least 6 mm apart, text of at least 8 pt.
"""
import calendar

import pdf_design
import pdf_themes
from pdf_design import BOTTOM, MARGIN, fit_text, text_width, wrap_text

LINE = 20.0          # pt between writing lines (7 mm)
MIN_LINE = 17.01     # 6 mm
GAP = 12.0
TEXT = 10.0
INK_SAVER = {"name": "Ink Saver", "page": None, "accent": "#3a3f44", "bar": None, "line": "#a8adb2", "weekend": None,
             "ink": "#1c1f22", "muted": "#565b60", "faded": "#8b9095", "on_accent": "#1c1f22", "on_accent_soft": "#565b60",
             "round": False, "boxes": None, "cell": "#a8adb2", "soft": None, "saver": True}


def look(theme_slug):
    """A theme as a book style: white paper (a tinted page only costs the buyer ink), soft headings."""
    pdf_themes.register_themes_in_pdf_design()
    style = dict(pdf_design.STYLES[theme_slug])
    style.update(page=None, soft=style.get("bar") or "#eef2f4", saver=False)
    red, green, blue = (int(style["line"][i:i + 2], 16) for i in (1, 3, 5))
    if (red + green + blue) / 3 < 170:                   # some themes have heavy lines: writing lines stay in the background
        style["line"] = "#%02x%02x%02x" % tuple(int(c + (255 - c) * .5) for c in (red, green, blue))
    return style


def split_rows(rows, is_heading, space):
    """Rows of the first of two columns; a heading never ends that column (a space may be put before it)."""
    per = -(-len(rows) // 2)
    if is_heading(rows[per - 1]):
        if len(rows) % 2:                                 # room is left in the second column
            rows.insert(per - 1, space())
        else:                                              # one more row on both sides: the heading gets its first page
            per += 1
    return per


class Book:
    def __init__(self, size, name, theme="ocean", saver=False, footer=None):
        self.size, self.name = size, name
        self.st = dict(INK_SAVER) if saver else look(theme)
        self.theme = theme
        self.footer = footer or f"{name[:58]} \u00b7 {size} \u00b7 for personal use"
        self.pdf = pdf_design.Pdf(size, self.footer)
        self.pdf.style = self.st
        self.pdf.style_key = None if saver else theme
        self.pdf.auto_notes = False
        self.w, self.h = self.pdf.w, self.pdf.h
        self.left, self.right = MARGIN, self.w - MARGIN
        self.width = self.right - self.left
        self.entries = []            # (title, group, content page index)
        self.jumps = []              # (content page index, rect, page name)
        self.y = 0
        self._head = None

    # ---- pages ------------------------------------------------------------------------------------------
    def page(self, title, subtitle="", eyebrow="", toc=True, group=""):
        """A new page with its heading. Returns the free area (x, top, width, bottom)."""
        pdf, st = self.pdf, self.st
        pdf.new_page()
        index = len(pdf.pages) - 1
        if toc:
            self.entries.append((title, group, index))
        y = above = self.h - 46
        lines, size = fit_text(title, 22, self.width, True, max_lines=2, min_size=16)
        y -= size + 6
        for line in lines:
            pdf.text(self.left, y, line, size, True, st["ink"])
            y -= size * 1.2
        if eyebrow:                                      # the title is the first text of a page: other tools read it there
            pdf.text(self.left, above, eyebrow.upper(), 8, True, st["accent"], 1.2)
        label = "Contents"
        x = self.right - text_width(label, 8, True)
        pdf.text(x, above, label, 8, True, st["muted"])
        self.jumps.append((index, (x - 8, above - 6, self.right + 4, above + 12), "contents"))
        y += size * 1.2 - 15
        for line in wrap_text(subtitle, 10, self.width) if subtitle else []:
            pdf.text(self.left, y, line, 10, False, st["muted"])
            y -= 13
        y += 4 if subtitle else 6
        pdf.fill(self.left, y, 46, 2.4, st["accent"])
        pdf.line(self.left + 46, y + 0.4, self.right, y + 0.4, color=st["cell"], width=0.6)
        self.y = y - 16
        self._head = (title, eyebrow)
        return self.left, self.y, self.width, BOTTOM

    def layout(self, title, node, subtitle="", eyebrow="", toc=True, group=""):
        self.draw(node, *self.page(title, subtitle, eyebrow, toc, group))

    # ---- layout trees -------------------------------------------------------------------------------------
    def draw(self, node, x, top, width, bottom):
        kind = node[0]
        if kind in ("rows", "cols"):
            parts = [part for part in node[1] if part]
            total = sum(weight for weight, _child in parts)
            room = ((top - bottom) if kind == "rows" else width) - GAP * (len(parts) - 1)
            for weight, child in parts:
                share = room * weight / total
                if kind == "rows":
                    self.draw(child, x, top, width, top - share)
                    top -= share + GAP
                else:
                    self.draw(child, x, top, share, bottom)
                    x += share + GAP
            return
        getattr(self, "_" + kind)(x, top, width, bottom, *node[1:])

    def _frame(self, x, top, width, bottom, heading, hint=""):
        """Box with a heading strip. Returns the inner area."""
        pdf, st = self.pdf, self.st
        radius = 6 if st.get("round") else 2
        if heading:
            lines, size = fit_text(heading, 10.5, width - 18, True, max_lines=2, min_size=8)
            strip = 8 + 14 * len(lines)
            if st.get("soft"):
                pdf.round_rect(x, top - strip, width, strip, radius, fill=st["soft"])
            for i, line in enumerate(lines):
                pdf.text(x + 9, top - 15 - 14 * i, line, size, True, st["accent"])
            pdf.line(x, top - strip, x + width, top - strip, color=st["accent"], width=0.8)
            inner = top - strip
        else:
            inner = top
        pdf.round_rect(x, bottom, width, top - bottom, radius, stroke=st["cell"], width=0.7)
        if hint:
            for line in wrap_text(hint, 8, width - 18):
                inner -= 11
                pdf.text(x + 9, inner - 1, line, 8, False, st["muted"])
            inner -= 2
        return x + 9, inner, width - 18, bottom + 6

    def _step(self, room, wanted=LINE):
        """(number of rows, exact distance) that fill the room evenly and never come closer than 6 mm."""
        rows = max(1, int(room / wanted + 1e-6))
        step = room / rows
        return (rows, step) if step >= MIN_LINE else (max(1, int(room / MIN_LINE + 1e-6)), max(MIN_LINE, room / max(1, int(room / MIN_LINE + 1e-6))))

    def _lines(self, x, top, width, bottom, heading="", hint="", example=()):
        x, top, width, bottom = self._frame(x, top, width, bottom, heading, hint)
        rows, step = self._step(top - bottom)
        for i in range(rows):
            y = top - step * (i + 1) + 2
            self.pdf.line(x, y, x + width, y, color=self.st["line"], width=0.5)
            if i < len(example):
                self._written(x + 2, y + 4, example[i], width - 4)

    def _written(self, x, y, text, width, size=9.0):
        """An entry of a filled example, in the accent colour so that it reads as handwriting on the form."""
        lines, size = fit_text(text, size, width, max_lines=1, min_size=8)
        if len(lines) == 1:
            self.pdf.text(x, y, lines[0], size, False, self.st["accent"])
        else:
            raise ValueError(f"example does not fit: {text}")

    def _checks(self, x, top, width, bottom, heading="", items=(), hint="", done=()):
        """Tick boxes; `items` are printed words, the rest are empty lines to fill in."""
        x, top, width, bottom = self._frame(x, top, width, bottom, heading, hint)
        rows, step = self._step(top - bottom, max(LINE, min(30.0, (top - bottom) / max(1, len(items))) if items else LINE))
        for i in range(max(rows, len(items))):
            y = top - step * (i + 1) + 2
            if y < bottom - 3:
                raise ValueError(f"too many items in {heading!r}")
            self.pdf.box(x, y + 1, 9.5, color=self.st["muted"], width=0.8)
            if i < len(items):
                text = wrap_text(items[i], 9.5, width - 18)
                if len(text) * 11 > step + 2:
                    raise ValueError(f"item too long in {heading!r}: {items[i]}")
                for n, line in enumerate(text):
                    self.pdf.text(x + 16, y + 2 + 11 * (len(text) - 1 - n), line, 9.5, False, self.st["ink"])
                if i in done:
                    self.pdf.line(x + 2, y + 5, x + 4.4, y + 2.6, color=self.st["accent"], width=1.6)
                    self.pdf.line(x + 4.4, y + 2.6, x + 8.6, y + 9.4, color=self.st["accent"], width=1.6)
            else:
                self.pdf.line(x + 16, y, x + width, y, color=self.st["line"], width=0.5)

    def _text(self, x, top, width, bottom, heading="", lines=(), size=9.5):
        """Printed text in a box: every string is a paragraph; a leading "- " makes a point."""
        x, top, width, bottom = self._frame(x, top, width, bottom, heading)
        y = top - 4
        for item in lines:
            mark = item.startswith("- ")
            for n, line in enumerate(wrap_text(item[2:] if mark else item, size, width - (12 if mark else 0))):
                y -= size + 3.4
                if y < bottom:
                    raise ValueError(f"text does not fit in {heading!r}: {item[:40]}")
                if mark and not n:
                    self.pdf.circle(x + 3, y + 3, 1.5, fill=self.st["accent"])
                self.pdf.text(x + (12 if mark else 0), y, line, size, False, self.st["ink"])
            y -= 4

    def _table(self, x, top, width, bottom, heading="", columns=(), shares=None, rows=(), row_h=LINE, first=()):
        """A writing table that fills its box. rows = filled example rows; first = printed words of column 1."""
        pdf, st = self.pdf, self.st
        if heading:
            x0, inner, w0, low = self._frame(x, top, width, bottom, heading)
            x, top, width, bottom = x0 - 9, inner, w0 + 18, low - 6
        shares = shares or [1] * len(columns)
        cols = [width * s / sum(shares) for s in shares]
        head = max(len(wrap_text(c, 8, w - 8, True)) for c, w in zip(columns, cols)) * 10 + 8
        if st.get("soft") and not heading:
            pdf.fill(x, top - head, width, head, st["soft"])
        at = x
        for c, w in zip(columns, cols):
            for n, line in enumerate(wrap_text(c, 8, w - 8, True)):
                pdf.text(at + 4, top - 12 - 10 * n, line, 8, True, st["muted"])
            at += w
        top -= head
        count, step = self._step(top - bottom, max(row_h, (top - bottom) / len(first) if first else row_h))
        for i in range(count + 1):
            pdf.line(x, top - i * step, x + width, top - i * step, color=st["cell"], width=0.6)
        at = x
        for w in cols[:-1]:
            at += w
            pdf.line(at, top + head, at, bottom, color=st["cell"], width=0.6)
        if not heading:
            pdf.rect(x, bottom, width, top + head - bottom, color=st["cell"], width=0.7)
        if max(len(rows), len(first)) > count:
            raise ValueError(f"too many rows in table {heading or columns}")
        for i in range(max(len(rows), len(first))):
            at, y = x, top - (i + 1) * step + step / 2 - 3
            if i < len(first):
                lines, size = fit_text(first[i], 9, cols[0] - 8, max_lines=max(1, int(step / 10)), min_size=8)
                for n, line in enumerate(lines):
                    pdf.text(at + 4, y + 5 * (len(lines) - 1) - 10 * n, line, size, False, st["ink"])
            if i < len(rows):
                for value, w in zip(rows[i], cols):
                    if value:
                        lines, size = fit_text(value, 8.5, w - 8, max_lines=max(1, int(step / 10)), min_size=8)
                        if len(lines) * 10 > step + 1:
                            raise ValueError(f"cell does not fit: {value}")
                        for n, line in enumerate(lines):
                            pdf.text(at + 4, y + 5 * (len(lines) - 1) - 10 * n, line, size, False, st["accent"])
                    at += w

    def _month(self, x, top, width, bottom, first_weekday=0, year_month=None, marks=None):
        """A month grid: dated when year_month is given, else empty day boxes with room for the number."""
        pdf, st = self.pdf, self.st
        names = [calendar.day_abbr[(first_weekday + i) % 7] for i in range(7)]
        col, head = width / 7, 18
        if st.get("soft"):
            pdf.fill(x, top - head, width, head, st["soft"])
        for i, name in enumerate(names):
            pdf.text_center(x + col * (i + .5), top - 12.5, name, 9, True, st["accent"])
        weeks = calendar.Calendar(first_weekday).monthdayscalendar(*year_month) if year_month else [[0] * 7] * 6
        row = (top - head - bottom) / len(weeks)
        for r, week in enumerate(weeks):
            for c, day in enumerate(week):
                x0, y0 = x + c * col, top - head - (r + 1) * row
                if st.get("weekend") and names[c] in ("Sat", "Sun"):
                    pdf.fill(x0, y0, col, row, st["weekend"])
                pdf.rect(x0, y0, col, row, color=st["cell"], width=0.6)
                if day:
                    pdf.text(x0 + 5, y0 + row - 13, str(day), 9, True, st["ink"])
                elif not year_month:
                    pdf.rect(x0, y0 + row - 15, 17, 15, color=st["cell"], width=0.5)
                for n, line in enumerate(wrap_text((marks or {}).get(day, ""), 8, col - 8) if day else []):
                    if line:
                        pdf.text(x0 + 5, y0 + row - 26 - 10 * n, line, 8, False, st["accent"])

    def _week(self, x, top, width, bottom, first_weekday=0, example=None, labels=None):
        """Seven day boxes in two columns; the eighth box is free for the week's notes."""
        names = labels or [calendar.day_name[(first_weekday + i) % 7] for i in range(7)]
        cells = [("lines", name, "", (example or {}).get(name, ())) for name in names] + \
                [("lines", "Notes for the week", "", (example or {}).get("Notes", ()))]
        self.draw(("cols", [(1, ("rows", [(1, cell) for cell in cells[:4]])),
                            (1, ("rows", [(1, cell) for cell in cells[4:]]))]), x, top, width, bottom)

    def _grid(self, x, top, width, bottom, heading="", rows=(), columns=31, label="Habit", marks=None, row_count=None, headers=None):
        """Tick grid: names down the side, numbered boxes across."""
        pdf, st = self.pdf, self.st
        if heading:
            x0, inner, w0, low = self._frame(x, top, width, bottom, heading)
            x, top, width, bottom = x0, inner - 4, w0, low
        name_w = max(96, width * (.24 if columns > 14 else .34))
        cell = (width - name_w) / columns
        pdf.text(x + 2, top - 11, label, 8, True, st["muted"])
        for c in range(columns):
            pdf.text_center(x + name_w + cell * (c + .5), top - 11, headers[c] if headers else str(c + 1), 8, True, st["muted"])
        top -= 16
        count, step = self._step(top - bottom, max(LINE, (top - bottom) / row_count) if row_count else 22)
        for r in range(count):
            y = top - (r + 1) * step
            pdf.rect(x, y, name_w, step, color=st["cell"], width=0.6)
            for c in range(columns):
                pdf.rect(x + name_w + c * cell, y, cell, step, color=st["cell"], width=0.6)
                if marks and r < len(marks) and c in marks[r]:
                    pdf.fill(x + name_w + c * cell + 1.6, y + 1.6, cell - 3.2, step - 3.2, st["accent"] if not st.get("saver") else "#8b9095")
            if r < len(rows):
                lines, size = fit_text(rows[r], 8.5, name_w - 6, max_lines=max(1, int(step / 10)), min_size=8)
                for n, line in enumerate(lines):
                    pdf.text(x + 3, y + step / 2 - 3 + 5 * (len(lines) - 1) - 10 * n, line, size, False, st["accent"] if marks else st["ink"])

    def _scale(self, x, top, width, bottom, heading="", words=("Low", "High"), points=10, hint=""):
        """A row of numbered circles to mark one."""
        x, top, width, bottom = self._frame(x, top, width, bottom, heading, hint)
        mid, r = (top + bottom) / 2, min(10.0, (top - bottom) / 2 - 4, width / points / 2 - 2)
        for i in range(points):
            cx = x + width * (i + .5) / points
            self.pdf.circle(cx, mid + 4, r, stroke=self.st["muted"], width=0.8)
            self.pdf.text_center(cx, mid + 1, str(i + 1), 8, False, self.st["ink"])
        self.pdf.text(x, bottom - 1, words[0], 8, False, self.st["muted"])
        self.pdf.text_right(x + width, bottom - 1, words[1], 8, False, self.st["muted"])

    def _dots(self, x, top, width, bottom, heading=""):
        """Dot grid, 6 mm: also wide enough for writing on it (pdf_proof asks for that)."""
        x, top, width, bottom = self._frame(x, top, width, bottom, heading)
        step = 17.01
        for r in range(int((top - bottom) / step)):
            for c in range(int(width / step) + 1):
                self.pdf.fill(x + c * step, top - 8 - r * step, 1, 1, self.st["faded"])

    def _drawn(self, x, top, width, bottom, heading="", name="", options=None, hint=""):
        """A drawing to colour or to write into (planner_drawn.py)."""
        import planner_drawn
        x, top, width, bottom = self._frame(x, top, width, bottom, heading, hint)
        planner_drawn.paint(self.pdf, self.st, (x, top - 8, width, bottom + 4), name, options or {})

    def _links(self, x, top, width, bottom, heading="", names=()):
        """A list of pages to jump to (names = page titles)."""
        x, top, width, bottom = self._frame(x, top, width, bottom, heading)
        y, index = top - 4, len(self.pdf.pages) - 1
        for name in names:
            y -= 15
            self.pdf.text(x, y, "\u203a  " + name, 9.5, False, self.st["accent"])
            self.jumps.append((index, (x, y - 4, x + width, y + 11), name))

    # ---- flowing text --------------------------------------------------------------------------------------
    def need(self, height):
        if self.y - height < BOTTOM:
            title, eyebrow = self._head
            title = title.removesuffix(" (continued)") + " (continued)"
            self.page(title, "", eyebrow, toc=False)

    def h2(self, text, keep=60):
        self.need(keep)
        self.y -= 6
        for line in wrap_text(text, 12, self.width, True):
            self.y -= 13
            self.pdf.text(self.left, self.y, line, 12, True, self.st["accent"])
        self.y -= 6

    def para(self, text, size=TEXT, color=None, bold=False, indent=0, after=5, keep=0):
        lines = wrap_text(text, size, self.width - indent, bold)
        self.need(min(len(lines), 3) * (size + 4) + keep)
        for line in lines:
            self.need(size + 4)
            self.y -= size + 4
            self.pdf.text(self.left + indent, self.y, line, size, bold, color or self.st["ink"])
        self.y -= after

    def bullets(self, items, size=TEXT, box=False, after=3):
        for item in items:
            lines = wrap_text(item, size, self.width - 20)
            self.need(len(lines) * (size + 4))
            for n, line in enumerate(lines):
                self.y -= size + 4
                if not n and box:
                    self.pdf.box(self.left + 1, self.y - 1, 9.5, color=self.st["muted"])
                elif not n:
                    self.pdf.circle(self.left + 5, self.y + 3.2, 1.6, fill=self.st["accent"])
                self.pdf.text(self.left + 20, self.y, line, size, False, self.st["ink"])
            self.y -= after

    def steps(self, items, size=TEXT):
        for number, item in enumerate(items, 1):
            lines = wrap_text(item, size, self.width - 26)
            self.need(max(20, len(lines) * (size + 4)))
            top = self.y
            for n, line in enumerate(lines):
                self.y -= size + 4
                self.pdf.text(self.left + 26, self.y, line, size, False, self.st["ink"])
            self.pdf.text(self.left + 4, top - size - 4, f"{number}.", size, True, self.st["accent"])
            self.y -= 6

    def block(self, height, node):
        """A layout box inside flowing text."""
        self.need(height)
        self.draw(node, self.left, self.y, self.width, self.y - height)
        self.y -= height + GAP

    def fill(self, heading="My notes", hint=""):
        """Use the rest of the page as writing room (nothing when only a little is left)."""
        if self.y - BOTTOM > 70:
            self.draw(("lines", heading, hint), self.left, self.y - 4, self.width, BOTTOM)
        self.y = BOTTOM

    # ---- cover, contents, save -------------------------------------------------------------------------------
    def _cover(self, pdf, label, tagline, facts):
        st = self.st
        pdf.new_page()
        band = self.h * .44
        dark = not st.get("saver")
        if dark:
            pdf.fill(0, self.h - band, self.w, band, st["accent"])
        else:
            pdf.rect(self.left, self.h - band, self.width, band - MARGIN, color=st["accent"], width=1.4)
        pad = self.left + (0 if dark else 20)
        room = self.width - (0 if dark else 40)
        first, soft = (st["on_accent"], st["on_accent_soft"]) if dark else (st["ink"], st["muted"])
        pdf.text(pad, self.h - 84, label.upper(), 10, True, soft, 2)
        lines, size = fit_text(self.name, 36, room, True, max_lines=3, min_size=22)
        y = self.h - 104
        for line in lines:
            y -= size * 1.32
            pdf.text(pad, y + size * .2, line, size, True, first)
        y -= 14
        for line in wrap_text(tagline, 13, room)[:3]:
            y -= 17
            pdf.text(pad, y, line, 13, False, soft)
        y = self.h - band - 40
        pdf.text(self.left, y, "WHAT IS INSIDE", 9, True, st["accent"], 1.2)
        y -= 10
        for fact in facts:
            lines = wrap_text(fact, 11.5, self.width - 24)
            for n, line in enumerate(lines):
                y -= 17
                if not n:
                    pdf.circle(self.left + 4, y + 4, 2.4, fill=st["accent"])
                pdf.text(self.left + 18, y, line, 11.5, False, st["ink"])
            y -= 5
        if y < 170:
            raise ValueError("cover list is too long")
        if st.get("soft"):
            pdf.round_rect(self.left, 74, self.width, 74, 6, fill=st["soft"])
        else:
            pdf.round_rect(self.left, 74, self.width, 74, 6, stroke=st["cell"])
        pdf.text(self.left + 18, 124, "THIS COPY BELONGS TO", 9, True, st["accent"], 1)
        pdf.line(self.left + 18, 94, self.right - 18, 94, color=st["muted"], width=0.8)

    def _contents(self, pdf, offset, title="Contents"):
        """Contents page: groups with their pages; every line is a link to its page."""
        st = self.st
        pdf.new_page()
        pdf.text(self.left, self.h - 74, title, 24, True, st["ink"])
        pdf.text(self.left, self.h - 92, "Tap a line to go to that page. The word Contents on every page brings you back.", 9.5, False, st["muted"])
        rows, last = [], None
        for title, group, index in self.entries:
            if group != last and group:
                rows.append(("group", group, 0))
            last = group
            rows.append(("page", title, index + offset))
        columns = 1 if len(rows) <= 34 else 2
        per = len(rows) if columns == 1 else split_rows(rows, lambda row: row[0] == "group", lambda: ("space", "", 0))
        step = min(19.0, (self.h - 120 - BOTTOM) / per)
        width = (self.width - 22 * (columns - 1)) / columns
        links, here = [], len(pdf.pages) - 1
        for number, (kind, title, target) in enumerate(rows):
            column, row = divmod(number, per)
            x, y = self.left + column * (width + 22), self.h - 116 - row * step
            if kind == "space":
                continue
            if kind == "group":
                pdf.text(x, y, title.upper(), 8, True, st["accent"], .8)
                pdf.line(x, y - 4, x + width, y - 4, color=st["accent"], width=0.6)
                continue
            page = f"Page {target + 1}"
            room = width - text_width(page, 9) - 14
            lines, size = fit_text(title, 9.5, room, max_lines=1, min_size=8)
            words = lines[0]
            pdf.text(x + 4, y, words, size, False, st["ink"])
            pdf.text_right(x + width, y, page, 9, False, st["muted"])
            pdf.line(x + 4, y - 4.5, x + width, y - 4.5, color=st["cell"], width=0.4)
            links.append((here, (x, y - 5, x + width, y + step - 6), target))
        low = self.h - 116 - per * step
        if low - BOTTOM > 90:
            keep, self.pdf = self.pdf, pdf
            self.draw(("lines", "Pages I use most"), self.left, low, self.width, BOTTOM)
            self.pdf = keep
        return links

    def save(self, path, label, tagline, facts, subject="", keywords=()):
        """Cover + contents + the drawn pages, bookmarks and links. Returns the page count."""
        front = pdf_design.Pdf(self.size, self.footer)
        front.style = self.st
        front.style_key, front.auto_notes = self.pdf.style_key, False
        self._cover(front, label, tagline, facts)
        links = self._contents(front, 2)
        front.footer_from = 2
        front.pages += self.pdf.pages
        front._fills += self.pdf._fills
        front._authored_pages.update(self.pdf._authored_pages)
        where = {title: index + 2 for title, _group, index in reversed(self.entries)}
        where["contents"] = 1
        for index, rect, name in self.jumps:
            links.append((index + 2, rect, where[name]))
        outlines = [("Cover", 0), ("Contents", 1)] + [(title, index + 2) for title, _group, index in self.entries]
        # The factory's print check wants a page number on every page, the cover too.
        front.footer_from = 1
        front.save(path, self.name, meta={"Title": self.name, "Author": "Chilli Gavva", "Subject": subject,
                                          "Keywords": list(keywords), "Creator": "Chilli Gavva robot"},
                   outlines=outlines, page_links=links)
        return len(front.pages)

    def append_to(self, pdf):
        """Put a contents page and the drawn pages behind the pages of another Pdf. Returns (bookmarks, links)."""
        start = len(pdf.pages) + 1
        links = self._contents(pdf, start, "More pages")
        pdf.pages += self.pdf.pages
        pdf._fills += self.pdf._fills
        pdf._authored_pages.update(self.pdf._authored_pages)
        where = {title: index + start for title, _group, index in reversed(self.entries)}
        where["contents"] = start - 1
        links += [(index + start, rect, where[name]) for index, rect, name in self.jumps]
        return [("More pages", start - 1)] + [(title, index + start) for title, _group, index in self.entries], links
