"""book_formula.py - runs the formulas that our books print, so that "What you see" is really what the reader sees (V3-J).

Grid is a small spreadsheet in memory on top of sheet_check's formula interpreter. It adds what the books use and the packs do
not: whole columns (E:E), XLOOKUP, EOMONTH, MOD, AVERAGE, the text functions, AVERAGEIFS and named cells.
Unknown functions raise sheet_check.Unsupported; nothing is guessed.

  grid = Grid(today=date(2027, 3, 29)); grid.put("Stock", "K2", "=D2*E2"); grid.get("Stock", "K2")
"""
import calendar
import datetime as dt
import re

import sheet_check as sc

DEEP = 60                       # a whole column is read down to this row
_COLUMN = re.compile(r'(?<![A-Za-z0-9$:])\$?([A-Z]{1,2}):\$?([A-Z]{1,2})(?![A-Za-z0-9(])')
_DAY = re.compile(r"(\d{1,2}) (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* (\d{4})(?:, as a date)?")
_MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def serial(day):
    return float((day - sc.EPOCH).days)


def typed(text):
    """What a spreadsheet makes of a typed text: number, date, yes/no, or words."""
    text = str(text).strip()
    if text in ("", "-", "(empty)"):
        return None
    if re.fullmatch(r"-?\d+(?:\.\d+)?", text):
        return float(text)
    if re.fullmatch(r"-?\d+(?:\.\d+)?%", text):
        return float(text[:-1]) / 100
    day = _DAY.fullmatch(text)
    if day:
        return serial(dt.date(int(day[3]), _MONTHS.index(day[2]) + 1, int(day[1])))
    return text


def whole_columns(formula):
    """E:E becomes E1:E60, but never inside quotation marks."""
    parts = re.split(r'("(?:[^"]|"")*")', formula)
    return "".join(p if i % 2 else _COLUMN.sub(lambda m: f"{m[1]}1:{m[2]}{DEEP}", p) for i, p in enumerate(parts))


def shift(formula, down, right=0):
    """The formula after pulling the small square: addresses without a $ move along."""
    def move(m):
        if m[0].endswith("("):
            return m[0]
        fixed_c, col, fixed_r, row = m.groups()
        c = col if fixed_c else sc.column(sc.split_ref(col + "1")[0] + right)
        return f"{fixed_c}{c}{fixed_r}{row if fixed_r else int(row) + down}"
    parts = re.split(r'("(?:[^"]|"")*")', formula)
    return "".join(p if i % 2 else re.sub(r"(?<![A-Za-z0-9$])(\$?)([A-Z]{1,2})(\$?)(\d+)(?![\d(A-Za-z])", move, p) for i, p in enumerate(parts))


class Grid(sc.Book):
    def __init__(self, today=None):                                     # no file: the cells are typed in
        self.cells, self.sheets, self.styles, self.formats, self.names = {}, {}, [], {}, {}
        self.today, self.epoch = today or dt.date(2027, 1, 1), sc.EPOCH
        self.cache, self.active, self.overrides, self.trees, self.expression_cache = {}, set(), {}, {}, {}

    def put(self, sheet, ref, value):
        self.sheets.setdefault(sheet, True)
        formula = whole_columns(value) if isinstance(value, str) and value.startswith("=") else None
        self.cells[sheet, ref] = {"value": None if formula else typed(value) if isinstance(value, str) else value, "formula": formula, "raw": value, "style": 0, "type": None}
        self.reset()

    def fill(self, sheet, ref, rows):
        """A table typed in from its top left cell."""
        col, row = sc.split_ref(ref)
        for r, line in enumerate(rows):
            for c, value in enumerate(line):
                self.put(sheet, f"{sc.column(col + c)}{row + r}", value)

    def pull(self, sheet, ref, last_row):
        """The formula of a cell pulled down to last_row."""
        col, row = re.fullmatch(r"([A-Z]+)(\d+)", ref).groups()
        for n in range(int(row) + 1, last_row + 1):
            self.put(sheet, f"{col}{n}", shift(self.cells[sheet, ref]["raw"], n - int(row)))

    def name(self, word, sheet, ref):
        self.names[word.upper()] = f"{sheet}!{ref}"

    def get(self, sheet, ref):
        return self.cell(sheet, ref)

    def _evaluate(self, node, sheet):
        if node[0] != "call" or node[1] not in MORE:
            return super()._evaluate(node, sheet)
        if node[1] == "IFS":
            for test, answer in zip(node[2][::2], node[2][1::2]):
                if self.evaluate(test, sheet):
                    return self.evaluate(answer, sheet)
            raise sc.FormulaError("#N/A")
        if node[1] == "XLOOKUP" and len(node[2]) not in (3, 4):
            raise sc.Unsupported("XLOOKUP with a search mode")
        return MORE[node[1]](self, *[self.evaluate(n, sheet) for n in node[2]])


def _numbers(args):
    return [v for v in sc.flatten(list(args)) if isinstance(v, (int, float)) and not isinstance(v, bool)]


def _xlookup(_g, wanted, where, back, missing=None):
    if len(where) != len(back):
        raise sc.FormulaError("#VALUE!")
    for a, b in zip(where, back):
        if a is not None and sc.compare(a, wanted, "="):
            return b
    if missing is None:
        raise sc.FormulaError("#N/A")
    return missing


def _vlookup(_g, *_args):
    raise sc.Unsupported("VLOOKUP needs a table; use XLOOKUP or INDEX with MATCH")


def _eomonth(g, day, months):
    day = g.epoch + dt.timedelta(days=int(sc.number(day)))
    m = day.year * 12 + day.month - 1 + int(sc.number(months))
    return serial(dt.date(m // 12, m % 12 + 1, calendar.monthrange(m // 12, m % 12 + 1)[1]))


def _average(_g, *args):
    values = _numbers(args)
    if not values:
        raise sc.FormulaError("#DIV/0!")
    return sum(values) / len(values)


def _median(_g, *args):
    values = sorted(_numbers(args))
    if not values:
        raise sc.FormulaError("#NUM!")
    half = len(values) // 2
    return values[half] if len(values) % 2 else (values[half - 1] + values[half]) / 2


def _averageifs(_g, values, *rest):
    pairs = list(zip(rest[::2], rest[1::2]))
    return _average(None, [v for i, v in enumerate(values) if all(sc.criterion(r[i], t) for r, t in pairs)])


def _text(value):
    if value is None:
        return ""
    return str(int(value)) if isinstance(value, float) and value.is_integer() else str(value)


def _find(_g, part, text, start=1):
    at = _text(text).find(_text(part), int(start) - 1)
    if at < 0:
        raise sc.FormulaError("#VALUE!")
    return at + 1


def _networkdays(g, first, last):
    a, b = (g.epoch + dt.timedelta(days=int(sc.number(x))) for x in (first, last))
    if b < a:
        raise sc.Unsupported("NETWORKDAYS backwards")
    return sum((a + dt.timedelta(days=n)).weekday() < 5 for n in range((b - a).days + 1))


def _rank(_g, value, values):
    found = sorted(_numbers([values]), reverse=True)
    if value not in found:
        raise sc.FormulaError("#N/A")
    return found.index(value) + 1


MORE = {
    "XLOOKUP": _xlookup, "VLOOKUP": _vlookup, "EOMONTH": _eomonth, "AVERAGE": _average, "MEDIAN": _median, "AVERAGEIFS": _averageifs, "IFS": None,
    "MOD": lambda _g, a, b: sc.number(a) - sc.number(b) * __import__("math").floor(sc.number(a) / sc.number(b)),
    "LEFT": lambda _g, t, n=1: _text(t)[:int(n)], "RIGHT": lambda _g, t, n=1: _text(t)[-int(n):] if int(n) else "",
    "MID": lambda _g, t, a, n: _text(t)[int(a) - 1:int(a) - 1 + int(n)], "UPPER": lambda _g, t: _text(t).upper(), "LOWER": lambda _g, t: _text(t).lower(),
    "TRIM": lambda _g, t: " ".join(_text(t).split()), "FIND": _find, "COUNTBLANK": lambda _g, r: sum(v is None or v == "" for v in r),
    "ISBLANK": lambda _g, v: v is None, "NETWORKDAYS": _networkdays, "RANK": _rank,
}
