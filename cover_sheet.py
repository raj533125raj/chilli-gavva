"""T3: a real workbook tab drawn like a spreadsheet app shows it (cover_shop uses this for pictures).

Everything comes from the .xlsx itself: tab names, column widths, colours, bold text, charts. filled=True types made-up
example rows into the EMPTY entry cells (in memory only) and the workbook's own formulas are really calculated by
sheet_check.Book; such a picture is always marked as an example by the caller. A result that cannot be calculated stays
empty; "(formula)" is never shown. No currency signs. Same file = same picture (fixed example dates).
"""
from __future__ import annotations

import datetime as dt
import posixpath
import re
import xml.etree.ElementTree as ET
import zipfile

import mockups
import sheet_check as sc

C = "{http://schemas.openxmlformats.org/drawingml/2006/chart}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
X = "{http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing}"
GUIDE = re.compile(r"(?i)^(start here|instructions?|how to.*|read ?me|example.*|lists?|settings|licen[cs]e.*|about|help)$")
ROW_H, CHAR = 20, 7.2            # a normal row / one character at zoom 1, in pixels
MONTHS = 12

_WORDS = [   # (words in the column title, example entries); the first match counts
    (r"debt name", ["Card A", "Car loan", "Card B", "Store card"]),
    (r"fund name", ["Holiday", "Car repair", "Gifts", "New laptop"]),
    (r"^name$", ["Holiday", "Car repair", "Gifts", "New laptop"]),
    (r"company|supplier|vendor", ["Company A", "Company B", "Company C", "Company D", "Company E"]),
    (r"client|customer", ["Client A", "Client B", "Client C", "Client D"]),
    (r"role|position", ["Designer", "Editor", "Planner", "Assistant"]),
    (r"project", ["Website", "Logo", "Photos", "Menu"]),
    (r"payee", ["Print shop", "Phone company", "Train", "Office store"]),
    (r"item|product", ["Candle", "Mug", "Tote bag", "Card set"]),
    (r"source", ["Salary", "Side work", "Refund", "Salary"]),
    (r"category|type", ["Food", "Transport", "Phone", "Home"]),
    (r"status", ["Open", "Done", "Open", "Waiting"]),
    (r"email", ["name@example.com"]),
    (r"next step", ["Send thank-you note", "Prepare questions", "Wait for reply"]),
    (r"description|details|task", ["Groceries", "Bus pass", "Phone bill", "Books", "Water bill"]),
    (r"note", ["Ask on Friday", "", "Checked", ""]),
]
_NUMBERS = [
    (r"due day", [5, 12, 20, 28]),
    (r"interest|rate|%", [18, 6, 22, 12]),
    (r"minimum", [80, 110, 45, 50]),
    (r"starting balance|goal|target$|goal amount", [2400, 900, 1200, 600]),
    (r"quantity|qty|added|used|stock", [12, 8, 15, 6]),
    (r"cost", [14, 22, 9, 31]),
    (r"sales|income|received", [420, 365, 510, 480]),
    (r"taken out", [0, 0, 20, 0]),
    (r"budget|planned", [120, 60, 85, 240]),
    (r"amount|actual|spent|paid|payment|price|total", [96, 58, 84, 215, 132]),
]


def _strip(text):
    return re.sub(r"\s+", " ", mockups.no_brands(str(text))).strip()


class Workbook:
    def __init__(self, path):
        self.path = str(path)
        with zipfile.ZipFile(path) as z:
            text = z.read("xl/workbook.xml").decode("utf-8", "ignore")
            styles = ET.fromstring(z.read("xl/styles.xml")) if "xl/styles.xml" in z.namelist() else None
            self._charts = self._read_charts(z)
        years = re.findall(r"\b(20[2-4]\d)\b", text)
        self.year = int(years[0]) if years else 2027
        self.book = sc.Book(path, dt.date(self.year, 6, 15))
        years = [int(m) for (_, _), d in self.book.cells.items() if isinstance(d["value"], str)
                 for m in re.findall(r"\((20[2-4]\d)\)", d["value"])]
        if years:
            self.year = years[0]
            self.book.today = dt.date(self.year, 6, 15)
        self.tabs = list(self.book.sheets)
        self.formulas = sum(bool(d["formula"]) for d in self.book.cells.values())
        self.fonts, self.fills = [], []
        if styles is not None:
            for f in styles.findall(sc.NS + "fonts/" + sc.NS + "font"):
                color, size = f.find(sc.NS + "color"), f.find(sc.NS + "sz")
                self.fonts.append((f.find(sc.NS + "b") is not None, _rgb(color), float(size.get("val")) if size is not None else 11))
            for f in styles.findall(sc.NS + "fills/" + sc.NS + "fill"):
                pattern = f.find(sc.NS + "patternFill")
                solid = pattern is not None and pattern.get("patternType") == "solid"
                self.fills.append(_rgb(pattern.find(sc.NS + "fgColor")) if solid else None)
        import india_shots                                     # V4: an Indian workbook brings its own example rows
        self.seed = india_shots.example(self.book) or self._examples()

    # ---- charts
    def _read_charts(self, z):
        """{sheet number file: [chart]}: place, kind, title and the cells it reads."""
        out, names = {}, set(z.namelist())

        def rels(member):
            place = posixpath.join(posixpath.dirname(member), "_rels", posixpath.basename(member) + ".rels")
            if place not in names:
                return {}
            return {r.get("Id"): posixpath.normpath(posixpath.join(posixpath.dirname(member), r.get("Target")))
                    if not r.get("Target").startswith("/") else r.get("Target")[1:] for r in ET.fromstring(z.read(place))}
        books = rels("xl/workbook.xml")
        for sheet in ET.fromstring(z.read("xl/workbook.xml")).findall(sc.NS + "sheets/" + sc.NS + "sheet"):
            member = books.get(sheet.get(sc.REL + "id"), "")
            for drawing in [d for d in rels(member).values() if "/drawings/" in d and d in names]:
                linked = rels(drawing)
                for anchor in ET.fromstring(z.read(drawing)):
                    ref, start, end = anchor.find(".//" + C + "chart"), anchor.find(X + "from"), anchor.find(X + "to")
                    if ref is None or start is None or end is None:
                        continue
                    member2 = linked.get(ref.get(sc.REL + "id"))
                    if member2 not in names:
                        continue
                    chart = ET.fromstring(z.read(member2))
                    kind = next((k for k in ("barChart", "lineChart", "areaChart", "pieChart", "doughnutChart")
                                 if chart.find(".//" + C + k) is not None), None)
                    series = []
                    for ser in chart.iter(C + "ser"):
                        color = ser.find(".//" + A + "srgbClr")
                        series.append({"cat": ser.findtext(f"{C}cat//{C}f"), "val": ser.findtext(f"{C}val//{C}f"),
                                       "color": _hex(color.get("val")) if color is not None else None})
                    pos = [int(n.findtext(X + k)) for n in (start, end) for k in ("col", "row")]
                    title = " ".join(t.text or "" for t in chart.findall(f"{C}chart/{C}title//{A}t")).strip()
                    if kind and series:
                        out.setdefault(sheet.get("name"), []).append(
                            {"kind": kind, "title": title, "series": series, "box": pos})
        return out

    def charts(self, tab):
        return self._charts.get(tab, [])

    # ---- example entries
    def _options(self, tab):
        """{cell: [allowed entries]} of the tab's drop-down lists written as text."""
        out = {}
        for rule in self.book.sheets[tab].iter(sc.NS + "dataValidation"):
            formula = rule.findtext(sc.NS + "formula1", "")
            if rule.get("type") == "list" and formula.startswith('"'):
                options = [o for o in formula.strip('"').split(",") if o]
                for group in rule.get("sqref", "").replace("$", "").split():
                    for ref in sc.addresses(group)[:400]:
                        out[ref] = options
        return out

    def header_row(self, tab):
        """(row number, {column: title}) of the tab's table; (0, {}) when it has none."""
        rows = {}
        for (sheet, ref), d in self.book.cells.items():
            if sheet == tab and isinstance(d["value"], str) and self._look(d["style"])[1]:
                col, row = sc.split_ref(ref)
                rows.setdefault(row, {})[col] = d["value"]
        for row in sorted(rows):
            if len(rows[row]) >= 3:
                return row, rows[row]
        return 0, {}

    def _examples(self):
        epoch = self.book.epoch
        out, known = {}, {}
        for tab in self.tabs:
            options = self._options(tab)
            cells = {ref: d for (s, ref), d in self.book.cells.items() if s == tab}
            if tab.lower().startswith(("start", "instruction", "example", "list", "read", "how")):
                continue
            row0, titles = self.header_row(tab)
            fresh = {}
            last = max([sc.split_ref(r)[1] for r in cells] + [1])
            if row0 == 1:
                typed = [c for c in titles if f"{sc.column(c)}2" not in cells or not cells[f"{sc.column(c)}2"]["formula"]]
                if any(cells.get(f"{sc.column(c)}2", {}).get("value") not in (None, "") for c in typed):
                    continue                                   # the file brings its own example rows
                count = 4 if last <= 30 or re.search(r"(?i)inventory|customers", tab) else MONTHS
                for i in range(count):
                    for c in typed:
                        ref, title = f"{sc.column(c)}{i + 2}", titles[c]
                        if cells.get(ref, {}).get("formula"):
                            continue
                        low = title.lower().strip()
                        if "override" in low or "link" in low or "phone" == low:
                            continue
                        if options.get(ref):
                            value = options[ref][i % min(len(options[ref]), 7)]
                        elif re.search(r"\bdate\b|^applied$|follow-up$", low):
                            day = dt.date(self.year + (1 if "target" in low else 0), i % 12 + 1, 3 + (i * 7) % 24)
                            if re.search(r"(?i)applic|interview", tab):       # a job search runs over weeks
                                day = self.book.today - dt.timedelta(days=6 * (count - i))
                            value = (day - epoch).days
                        elif low in known:
                            value = known[low][i % len(known[low])]
                        else:
                            value = _sample(low, tab, i, c)
                        if value not in (None, ""):
                            out[tab, ref] = value
                            if re.search(r"name|company|client|customer|item", low):
                                fresh.setdefault(low, []).append(value)
                for low, values in fresh.items():
                    known.setdefault(low, list(dict.fromkeys(values))[:5])
            else:
                for ref, d in cells.items():
                    col, row = sc.split_ref(ref)
                    if d["formula"] or d["value"] not in (None, "") or col < 2:
                        continue
                    label = str(cells.get(f"{sc.column(col - 1)}{row}", {}).get("value") or "").lower()
                    if options.get(ref):
                        out[tab, ref] = "June" if "June" in options[ref] else options[ref][-1]
                    elif label.startswith("year"):
                        out[tab, ref] = self.year
                    elif "optional" in label or not label:
                        continue
                    elif "date" in label:
                        out[tab, ref] = (dt.date(self.year, 1, 1) - epoch).days
                    elif "%" in label or "percent" in label:
                        out[tab, ref] = 20
                    elif re.search(r"payment|amount|goal|balance|extra|target", label):
                        out[tab, ref] = 100
        return out

    # ---- drawing
    def _look(self, style):
        """(fill, bold, ink, size, number format) of a cell style."""
        node = self.book.styles[style] if style < len(self.book.styles) else None
        if node is None:
            return None, False, (32, 38, 46), 11, ""
        font = self.fonts[int(node.get("fontId", 0))] if int(node.get("fontId", 0)) < len(self.fonts) else (False, None, 11)
        fill = self.fills[int(node.get("fillId", 0))] if int(node.get("fillId", 0)) < len(self.fills) else None
        number = int(node.get("numFmtId", 0))
        return fill, font[0], font[1] or (32, 38, 46), font[2], self.book.formats.get(number, {2: "0.00", 9: "0%", 10: "0.00%"}.get(number, ""))

    def _text(self, tab, ref, data):
        try:
            value = self.book.cell(tab, ref)
        except (sc.FormulaError, ArithmeticError, ValueError, TypeError, IndexError, RecursionError):
            return "", False
        if value is None or value == "" or value is False:
            return "", False
        if isinstance(value, str):
            if re.fullmatch("[█░]+", value):
                return value, False                        # a text progress bar: drawn as a bar
            return _strip(value) if len(value) > 1 else value, False
        if value is True:
            return "Yes", False
        if self.book.is_date(data) or 44000 < value < 50000 and re.search(r"(?i)date|due|follow", str(self.titles.get(sc.split_ref(ref)[0], ""))):
            return (self.book.epoch + dt.timedelta(days=int(value))).isoformat(), True
        code = self._look(data["style"])[4]
        if "%" in code:
            return f"{value * 100:.0f}%", True
        if "0.00" in code:
            return f"{value:,.2f}", True
        return (f"{value:,.0f}" if float(value).is_integer() and abs(value) >= 10000 else f"{value:g}" if float(value).is_integer()
                else f"{value:,.2f}"), True

    def widths(self, tab):
        out = {}
        for col in self.book.sheets[tab].iter(sc.NS + "col"):
            for i in range(int(col.get("min")), min(int(col.get("max")), 60) + 1):
                out[i] = float(col.get("width", 8.43))
        return out

    def shape(self, tab):
        """(columns, last row) really used."""
        refs = [sc.split_ref(r) for s, r in self.book.cells if s == tab] or [(1, 1)]
        boxes = [c["box"] for c in self.charts(tab)]
        return (max([c for c, _ in refs] + [b[2] for b in boxes]), max([r for _, r in refs] + [b[3] for b in boxes]))

    def picture(self, tab, size, filled=False, tabs=True, zoom=None):
        """The tab in a window of size (w, h). Returns (image, [(column title, x, y)]) for the call-outs."""
        from PIL import Image, ImageDraw
        w, h = size
        self.book.reset(self.seed if filled else {})
        header, self.titles = self.header_row(tab)
        widths, (cols, last) = self.widths(tab), self.shape(tab)
        cols = min(cols, 9)
        charts = self.charts(tab)
        first = 1
        if charts and charts[0]["box"][1] > 8:       # a chart below the table: scroll there, as a buyer would
            box = charts[0]["box"]
            first = max(1, box[1] - 2)
            cols = max(2, box[2])
        px = lambda c: widths.get(c, 9.5) * CHAR + 5  # noqa: E731
        gutter, strip = 34, 34
        total = sum(px(c) for c in range(1, cols + 1))
        rows_seen = (charts[0]["box"][3] - first + 2) if first > 1 else None
        if zoom is None:
            zoom = (w - 4) / (total + gutter)
            if rows_seen:
                zoom = min(zoom, (h - 4) / (rows_seen * ROW_H + 2 * strip))
            low = w / 880 if w > 620 else 1.25 if w > 330 else 0.3 if rows_seen else w / 420       # fewer columns, never tiny letters
            zoom = max(min(zoom, w / 560), low)
        g, s = int(gutter * zoom), int(strip * zoom * 0.8)
        im = Image.new("RGB", size, (255, 255, 255))
        d = ImageDraw.Draw(im)
        line, head = (222, 226, 230), (243, 245, 247)
        foot = s if tabs else 0
        xs, x = {}, g
        c = 1
        while x < w:
            xs[c] = (x, x + px(c) * zoom)
            x, c = x + px(c) * zoom, c + 1
        f0 = mockups.font("regular", max(9, int(11.5 * zoom)))
        d.rectangle([0, 0, w, s], fill=head)
        for c, (x0, x1) in xs.items():
            label = sc.column(c)
            d.text(((x0 + x1) / 2 - f0.getlength(label) / 2, (s - f0.size * 1.2) / 2), label, font=f0, fill=(110, 118, 126))
            d.line([x1, 0, x1, h - foot], fill=line)
        y, row, marks, tops = s, first, [], {}
        cells = {ref: data for (sheet, ref), data in self.book.cells.items() if sheet == tab}
        if filled:
            for (sheet, ref) in self.seed:
                if sheet == tab:
                    cells.setdefault(ref, {"value": None, "formula": None, "style": 0, "type": None})
        while y < h - foot:
            rh = ROW_H * zoom
            texts = []
            for c, (x0, x1) in xs.items():
                data = cells.get(f"{sc.column(c)}{row}")
                if data is None:
                    continue
                fill, bold, ink, size_, _ = self._look(data["style"])
                text, number = self._text(tab, f"{sc.column(c)}{row}", data)
                font = mockups.font("bold" if bold else "regular", max(9, int(min(size_, 14) * 1.12 * zoom)))
                room = x1 - x0 - 8 * zoom
                title = row == header
                if title and font.getlength(text) > room:
                    lines = mockups.wrap(text, font, room)
                    if len(lines) > 1:
                        rh = max(rh, (len(lines) * font.size * 1.2) + 5 * zoom)
                else:
                    lines = [text]
                texts.append((c, x0, x1, fill, ink, font, lines, number, title))
            for c, x0, x1, fill, ink, font, lines, number, title in texts:
                if fill and fill != (217, 217, 217):
                    d.rectangle([x0, y, x1, y + rh], fill=fill)
            d.line([0, y + rh, w, y + rh], fill=line)
            taken = {t[0] for t in texts if t[6] != [""]}
            for c, x0, x1, fill, ink, font, lines, number, title in texts:
                if lines == [""]:
                    continue
                if lines[0][0] in "█░":
                    x2, part = x1 - 6 * zoom, lines[0].count("█") / len(lines[0])
                    d.rectangle([x0 + 6 * zoom, y + rh * 0.3, x2, y + rh * 0.7], fill=(226, 231, 236))
                    d.rectangle([x0 + 6 * zoom, y + rh * 0.3, x0 + 6 * zoom + (x2 - x0 - 6 * zoom) * part, y + rh * 0.7], fill=(64, 140, 100))
                    continue
                right, n = x1, c + 1                                   # long text runs over empty neighbours, like in the app
                while not number and n in xs and n not in taken:
                    right, n = xs[n][1], n + 1
                right = min(right, w)
                yy = y + (rh - len(lines) * font.size * 1.2) / 2
                for part in lines:
                    if number:
                        if x1 > w:
                            break
                        if font.getlength(part) > x1 - x0 - 4:
                            part = ""
                        d.text((x1 - 5 * zoom - font.getlength(part), yy), part, font=font, fill=ink)
                    else:
                        words = part.split()
                        while words and font.getlength(" ".join(words)) > right - x0 - 8 * zoom:
                            words.pop()
                        d.text((x0 + 5 * zoom, yy), " ".join(words), font=font, fill=ink)
                    yy += font.size * 1.2
                if title and x1 < w:
                    marks.append((" ".join(lines), (x0 + x1) / 2, y + rh))
            d.rectangle([0, y, g, y + rh], fill=head)
            label = str(row)
            d.text((g / 2 - f0.getlength(label) / 2, y + (ROW_H * zoom - f0.size * 1.2) / 2), label, font=f0, fill=(110, 118, 126))
            tops[row] = y
            y, row = y + rh, row + 1
        for chart in charts:
            c0, r0, c1, r1 = chart["box"]
            if r0 + 1 in tops and c0 + 1 in xs:
                top = tops[r0 + 1]
                bottom = tops.get(r1 + 1, top + (r1 - r0) * ROW_H * zoom)
                right = xs[min(max(c1, 1), max(xs))][1]
                self._chart(im, chart, tab, (int(xs[c0 + 1][0]) + 3, int(top) + 3, int(min(right, w - 4)), int(min(bottom, h - foot - 6))), zoom)
        if tabs:
            self._tabs(d, tab, w, h, s)
        return im, marks

    def _tabs(self, d, tab, w, h, s):
        d.rectangle([0, h - s, w, h], fill=(232, 236, 239))
        font = mockups.font("semibold", max(9, int(s * 0.5)))
        order = self.tabs[max(0, self.tabs.index(tab) - 2):]
        x = 8
        for name in order:
            label = _strip(name)
            wide = font.getlength(label) + s * 0.9
            if x + wide > w - 6:
                break
            if name == tab:
                d.rectangle([x, h - s, x + wide, h - 3], fill=(255, 255, 255))
                d.rectangle([x, h - 4, x + wide, h], fill=(38, 120, 84))
            d.text((x + s * 0.45, h - s + (s - font.size * 1.2) / 2), label, font=font, fill=(30, 36, 42) if name == tab else (84, 92, 100))
            x += wide

    def _numbers(self, ref, tab):
        out = []
        for part in re.split(r",(?![^']*'!)", str(ref or "")):
            sheet, _, cells = part.rpartition("!")
            sheet = sheet.strip("'") or tab
            for cell in sc.addresses(cells.replace("$", ""))[:60]:
                try:
                    out.append(self.book.cell(sheet, cell))
                except (sc.FormulaError, ArithmeticError, ValueError, TypeError, IndexError, RecursionError):
                    out.append(None)
        return out

    def _chart(self, im, chart, tab, box, zoom):
        from PIL import ImageDraw
        d = ImageDraw.Draw(im)
        x0, y0, x1, y1 = box
        if x1 - x0 < 60 or y1 - y0 < 30:
            return
        d.rectangle(box, fill=(255, 255, 255), outline=(205, 211, 217))
        title = mockups.font("semibold", max(10, int(14 * zoom)))
        small = mockups.font("regular", max(9, int(10.5 * zoom)))
        name = _strip(chart["title"])
        if name and title.getlength(name) < x1 - x0 - 10:
            d.text(((x0 + x1) / 2 - title.getlength(name) / 2, y0 + 6 * zoom), name, font=title, fill=(40, 46, 54))
        series = []
        for s in chart["series"]:
            values = [v if isinstance(v, (int, float)) and not isinstance(v, bool) else 0 for v in self._numbers(s["val"], tab)]
            labels = ["" if v is None else _strip(v) for v in self._numbers(s["cat"], tab)] if s["cat"] else []
            series.append((values, labels, s["color"]))
        values, labels, color = series[0]
        palette = [color or (64, 116, 160), (226, 145, 60), (96, 160, 110), (170, 100, 160), (210, 90, 90), (110, 130, 200)]
        top, bottom, left = y0 + 34 * zoom, y1 - 24 * zoom, x0 + 16 * zoom
        if bottom - top < 12:
            return
        peak = max([v for vs, _, _ in series for v in vs] + [0])
        if chart["kind"] in ("pieChart", "doughnutChart"):
            total = sum(v for v in values if v > 0)
            r = min((bottom + 14 * zoom - top) / 2, (x1 - x0) / 5)
            cx, cy, angle = x0 + (x1 - x0) * 0.3, (top + bottom + 14 * zoom) / 2, -90
            if total:
                yy = cy - min(len(values), 6) * small.size * 0.8
                for i, v in enumerate(values[:6]):
                    end = angle + 360 * max(v, 0) / total
                    d.pieslice([cx - r, cy - r, cx + r, cy + r], angle, end, fill=palette[i % 6])
                    d.rectangle([cx + r * 1.4, yy + 3, cx + r * 1.4 + small.size * 0.8, yy + 3 + small.size * 0.8], fill=palette[i % 6])
                    d.text((cx + r * 1.4 + small.size * 1.2, yy), (labels + [""] * 9)[i][:24], font=small, fill=(60, 66, 74))
                    angle, yy = end, yy + small.size * 1.6
            return
        for i in range(5):
            y = bottom - (bottom - top) * i / 4
            d.line([left, y, x1 - 10 * zoom, y], fill=(228, 232, 236))
        n = max(len(values), 1)
        step = (x1 - 10 * zoom - left) / n
        for k, (vs, _, col) in enumerate(series[:3]):
            points = []
            for i, v in enumerate(vs):
                high = (bottom - top) * max(v, 0) / peak if peak else 0
                if chart["kind"] == "barChart":
                    bar = step * 0.62 / min(len(series), 3)
                    x = left + step * i + step * 0.19 + bar * k
                    if high:
                        d.rectangle([x, bottom - high, x + bar, bottom], fill=col or palette[k])
                else:
                    points.append((left + step * (i + 0.5), bottom - high))
            if points and peak:
                d.line(points, fill=col or palette[k], width=max(2, int(2.5 * zoom)), joint="curve")
        for i, label in enumerate(labels[:n]):
            label = label if small.getlength(label) < step - 2 else label[:3] if label[:3].isalpha() else ""
            if small.getlength(label) < step:
                d.text((left + step * (i + 0.5) - small.getlength(label) / 2, bottom + 4 * zoom), label, font=small, fill=(90, 98, 106))
        d.line([left, bottom, x1 - 10 * zoom, bottom], fill=(150, 158, 166))


def _sample(title, tab, i, col=0):
    for pattern, values in _NUMBERS:
        if re.search(pattern, title):
            if "income" in tab.lower() and re.search("amount", title):
                values = [2450, 2600, 2380, 2720, 2510, 2660]
            return values[(i + (0 if re.search('goal|starting|minimum|rate|day', title) else col)) % len(values)] + (i * 3 % 11 if not re.search("day|%|rate|taken|goal|starting|minimum", title) else 0)
    for pattern, values in _WORDS:
        if re.search(pattern, title):
            return values[i % len(values)]
    return ""


def _hex(text):
    text = str(text or "")[-6:]
    return tuple(int(text[i:i + 2], 16) for i in (0, 2, 4)) if re.fullmatch(r"[0-9A-Fa-f]{6}", text) else None


def _rgb(node):
    return _hex(node.get("rgb")) if node is not None and node.get("rgb") else None


def ranked(book):
    """The workbook's tabs, the most useful first: a chart, a dashboard, a real overview, then entry tables.
    Instructions, settings, lists and the like come last (never on a cover while another tab exists)."""
    def points(tab):
        low, (cols, rows) = tab.lower(), book.shape(tab)
        n = 0
        n -= 100 if GUIDE.match(tab.strip()) else 0
        n += 40 if book.charts(tab) else 0
        n += 30 if "dashboard" in low else 0
        n += 15 if re.search(r"overview|monthly|payoff plan|quarter", low) else 0
        n += 8 if "summary" in low else 0
        n += min(cols, 8) * 2 + min(rows, 12) / 4
        return n
    return sorted(book.tabs, key=lambda t: (-points(t), book.tabs.index(t)))
