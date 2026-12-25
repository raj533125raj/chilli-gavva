"""The second calculator for the free sheets and the spreadsheet answers (job V2).

sheet_check.Book already recalculates a workbook without Excel. Calc adds the functions that the free sheets and the
"how to" answers use on top, with the shape of a range (rows x columns) kept for the lookup functions. It is only a check:
nothing in a buyer's or visitor's file is changed. An unknown function is an error, never a guess.
"""
import calendar
import datetime as dt
import math
import re

import sheet_check as sc
from sheet_check import FormulaError, number

DAY0 = sc.EPOCH


def serial(day):
    return (day - DAY0).days


def day_of(value):
    return DAY0 + dt.timedelta(days=int(number(value)))


def text(value):
    if value is None:
        return ''
    if isinstance(value, bool):
        return str(value).upper()
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return f'{value:.10g}' if isinstance(value, float) else str(value)


def month_add(day, months):
    m = day.year * 12 + day.month - 1 + months
    year, month = m // 12, m % 12 + 1
    return dt.date(year, month, min(day.day, calendar.monthrange(year, month)[1]))


def format_text(value, code):
    """TEXT(value, code) for the codes that we use."""
    low = code.lower()
    if isinstance(value, str) and value:
        return value
    if re.search(r'[ymd]', low) and 'h' not in low:
        day = day_of(value)
        table = (('dddd', f'{day:%A}'), ('ddd', f'{day:%a}'), ('dd', f'{day:%d}'), ('d', str(day.day)), ('mmmm', f'{day:%B}'), ('mmm', f'{day:%b}'),
                 ('mm', f'{day:%m}'), ('m', str(day.month)), ('yyyy', str(day.year)), ('yy', f'{day:%y}'))
        return re.sub(r'd+|m+|y+', lambda m: next(v for k, v in table if k == m[0]), low)
    if 'h' in low:
        minutes = round(number(value) * 1440)
        hours = minutes // 60 if '[h' in low else minutes // 60 % 24
        return (f'{hours:02d}' if 'hh' in low else str(hours)) + f':{minutes % 60:02d}'
    percent = low.endswith('%')
    body = low.rstrip('%')
    if not re.fullmatch(r'(#,##)?0+(\.0+)?', body):
        raise sc.Unsupported('TEXT format ' + code)
    places = len(body.split('.')[1]) if '.' in body else 0
    value = number(value) * (100 if percent else 1)
    value = math.floor(abs(value) * 10 ** places + .5 + 1e-9) / 10 ** places * (-1 if value < 0 else 1)
    zeros = len(body.replace('#,##', '').split('.')[0])
    out = f'{value:,.{places}f}' if ',' in body else f'{value:.{places}f}'.zfill(zeros + (places + 1 if places else 0))
    return out + ('%' if percent else '')


def sort_key(v):
    return (0, v) if isinstance(v, (int, float)) and not isinstance(v, bool) else (1, str(v).casefold())


class Calc(sc.Book):
    now = 0.0                       # part of the day for NOW()

    def grid(self, node, sheet):
        """A range as rows of values."""
        if node[0] != 'ref':
            value = self.evaluate(node, sheet)
            return [[v] for v in value] if isinstance(value, list) else [[value]]
        owner, ref = node[1]
        ends = ref.split(':')
        (c1, r1), (c2, r2) = sc.split_ref(ends[0]), sc.split_ref(ends[-1])
        return [[self.cell(owner or sheet, sc.column(c) + str(r)) for c in range(c1, c2 + 1)] for r in range(r1, r2 + 1)]

    def _find(self, wanted, values, mode):
        """Position (from 0). mode 0 = exact with * and ?, 1 = last value not larger."""
        if mode == 0:
            for i, v in enumerate(values):
                if v is not None and (sc.criterion(v, wanted) if isinstance(wanted, str) and isinstance(v, str) else sc.compare(v, wanted, '=')):
                    return i
            raise FormulaError('#N/A')
        best = None
        for i, v in enumerate(values):
            if v is None or isinstance(v, str) != isinstance(wanted, str):
                continue
            if sort_key(v) <= sort_key(wanted):
                best = i
            else:
                break
        if best is None:
            raise FormulaError('#N/A')
        return best

    def _evaluate(self, node, sheet):
        if node[0] != 'call':
            return super()._evaluate(node, sheet)
        method = getattr(self, 'f_' + node[1].lower().replace('.', '_'), None)
        if method is None:
            return super()._evaluate(node, sheet)
        return method(node[2], sheet)

    # ---- helpers
    def one(self, nodes, i, sheet, default=None):
        if i >= len(nodes):
            return default
        value = self.evaluate(nodes[i], sheet)
        return value[0] if isinstance(value, list) and len(value) == 1 else value

    def flat(self, nodes, sheet):
        return list(sc.flatten([self.evaluate(n, sheet) for n in nodes]))

    def each(self, fn, nodes, sheet):
        return sc.vector(fn, *[self.evaluate(n, sheet) for n in nodes])

    def nums(self, nodes, sheet):
        return [v for v in self.flat(nodes, sheet) if isinstance(v, (int, float)) and not isinstance(v, bool)]

    # ---- looking up
    def f_vlookup(self, n, s):
        rows, col = self.grid(n[1], s), int(number(self.one(n, 2, s)))
        if col > len(rows[0]):
            raise FormulaError('#REF!')
        near = self.one(n, 3, s, True)
        return rows[self._find(self.one(n, 0, s), [r[0] for r in rows], 1 if near else 0)][col - 1]

    def f_hlookup(self, n, s):
        rows = self.grid(n[1], s)
        return rows[int(number(self.one(n, 2, s))) - 1][self._find(self.one(n, 0, s), rows[0], 1 if self.one(n, 3, s, True) else 0)]

    def f_xlookup(self, n, s):
        keys, out = self.flat([n[1]], s), self.flat([n[2]], s)
        try:
            return out[self._find(self.one(n, 0, s), keys, 0)]
        except FormulaError:
            if len(n) > 3:
                return self.one(n, 3, s)
            raise

    def f_match(self, n, s):
        mode = number(self.one(n, 2, s, 1))
        if mode < 0:
            raise sc.Unsupported('MATCH -1')
        return self._find(self.one(n, 0, s), self.flat([n[1]], s), int(mode)) + 1

    def f_index(self, n, s):
        rows = self.grid(n[0], s)
        r, c = int(number(self.one(n, 1, s, 1))), int(number(self.one(n, 2, s, 0)))
        if len(rows) == 1 and not c:
            r, c = 1, r
        if r < 1 or r > len(rows) or (c or 1) > len(rows[0]):
            raise FormulaError('#REF!')
        return rows[r - 1][(c or 1) - 1]

    def f_lookup(self, n, s):
        keys, out = self.flat([n[1]], s), self.flat([n[-1]], s)
        return out[self._find(self.one(n, 0, s), keys, 1)]

    def f_choose(self, n, s):
        return self.evaluate(n[int(number(self.one(n, 0, s)))], s)

    # ---- text
    def f_trim(self, n, s): return self.each(lambda v: ' '.join(p for p in text(v).split(' ') if p), n, s)
    def f_clean(self, n, s): return self.each(lambda v: ''.join(c for c in text(v) if ord(c) > 31), n, s)
    def f_upper(self, n, s): return self.each(lambda v: text(v).upper(), n, s)
    def f_lower(self, n, s): return self.each(lambda v: text(v).lower(), n, s)
    def f_proper(self, n, s): return self.each(lambda v: re.sub(r"[A-Za-z]+", lambda m: m[0].capitalize(), text(v)), n, s)
    def f_len(self, n, s): return self.each(lambda v: len(text(v)), n, s)
    def f_left(self, n, s): return self.each(lambda v, k=1: text(v)[:int(number(k))], n, s)
    def f_right(self, n, s): return self.each(lambda v, k=1: text(v)[-int(number(k)):] if number(k) else '', n, s)
    def f_mid(self, n, s): return self.each(lambda v, a, k: text(v)[int(number(a)) - 1:int(number(a)) - 1 + int(number(k))], n, s)
    def f_exact(self, n, s): return self.each(lambda a, b: text(a) == text(b), n, s)
    def f_char(self, n, s): return self.each(lambda v: chr(int(number(v))), n, s)
    def f_rept(self, n, s): return self.each(lambda v, k: text(v) * max(0, int(number(k))), n, s)

    def _where(self, n, s, fold):
        def find(what, inside, start=1):
            a, b = text(what), text(inside)
            if fold:
                a, b = a.lower(), b.lower()
            at = b.find(a, int(number(start)) - 1)
            if at < 0:
                raise FormulaError('#VALUE!')
            return at + 1
        return self.each(find, n, s)

    def f_find(self, n, s): return self._where(n, s, False)

    def f_search(self, n, s):                  # in a list, "not found" is only an error of that one cell
        inside = self.evaluate(n[1], s)
        if isinstance(inside, list):
            what = text(self.one(n, 0, s)).lower()
            return [text(v).lower().find(what) + 1 or None for v in inside]
        return self._where(n, s, True)

    def f_substitute(self, n, s):
        def swap(v, old, new, nth=None):
            v, old, new = text(v), text(old), text(new)
            if nth is None:
                return v.replace(old, new) if old else v
            parts = v.split(old)
            k = int(number(nth))
            return v if k >= len(parts) else old.join(parts[:k]) + new + old.join(parts[k:])
        return self.each(swap, n, s)

    def f_replace(self, n, s): return self.each(lambda v, a, k, new: text(v)[:int(a) - 1] + text(new) + text(v)[int(a) - 1 + int(k):], n, s)

    def f_value(self, n, s):
        def value(v):
            if isinstance(v, (int, float)):
                return v
            raw = text(v).strip().replace(',', '')
            part = raw.endswith('%')
            try:
                return float(raw.rstrip('%')) / (100 if part else 1)
            except ValueError:
                raise FormulaError('#VALUE!') from None
        return self.each(value, n, s)

    def f_datevalue(self, n, s):
        def value(v):
            try:
                return serial(dt.date.fromisoformat(text(v).strip()))
            except ValueError:
                raise FormulaError('#VALUE!') from None
        return self.each(value, n, s)

    def f_concatenate(self, n, s): return ''.join(text(self.evaluate(a, s)) for a in n)
    def f_concat(self, n, s): return ''.join(text(v) for v in self.flat(n, s))

    def f_textjoin(self, n, s):
        parts = [text(v) for v in self.flat(n[2:], s)]
        return text(self.one(n, 0, s)).join(p for p in parts if p or not self.one(n, 1, s))

    def f_text(self, n, s): return self.each(lambda v, c: format_text(v, text(c)), n, s)
    def f_t(self, n, s): return self.each(lambda v: v if isinstance(v, str) else '', n, s)

    # ---- counting and numbers
    def f_countblank(self, n, s): return sum(v in (None, '') for v in self.flat(n, s))

    def f_average(self, n, s):
        found = self.nums(n, s)
        if not found:
            raise FormulaError('#DIV/0!')
        return sum(found) / len(found)

    def _ifs(self, n, s, one_range=False):
        values = self.flat([n[0]], s)
        pairs = [(self.flat([n[i]], s), self.one(n, i + 1, s)) for i in range(1, len(n), 2)]
        if any(len(r) != len(values) for r, _t in pairs):
            raise FormulaError('#VALUE!')
        return [v for i, v in enumerate(values) if isinstance(v, (int, float)) and not isinstance(v, bool) and all(sc.criterion(r[i], t) for r, t in pairs)]

    def f_averageifs(self, n, s):
        found = self._ifs(n, s)
        if not found:
            raise FormulaError('#DIV/0!')
        return sum(found) / len(found)

    def f_maxifs(self, n, s): return max(self._ifs(n, s), default=0)
    def f_minifs(self, n, s): return min(self._ifs(n, s), default=0)

    def f_median(self, n, s):
        v = sorted(self.nums(n, s))
        if not v:
            raise FormulaError('#NUM!')
        return v[len(v) // 2] if len(v) % 2 else (v[len(v) // 2 - 1] + v[len(v) // 2]) / 2

    def f_rank(self, n, s):
        x, values = number(self.one(n, 0, s)), self.nums([n[1]], s)
        if x not in values:
            raise FormulaError('#N/A')
        up = number(self.one(n, 2, s, 0))
        return 1 + sum(v < x if up else v > x for v in values)

    f_rank_eq = f_rank

    def f_mod(self, n, s):
        def mod(a, b):
            if not number(b):
                raise FormulaError('#DIV/0!')
            out = number(a) - number(b) * math.floor(number(a) / number(b) + 1e-12)
            return 0 if abs(out) < 1e-12 else out
        return self.each(mod, n, s)

    def f_trunc(self, n, s): return self.each(lambda v, p=0: math.trunc(number(v) * 10 ** int(p)) / 10 ** int(p), n, s)
    def f_mround(self, n, s): return self.each(lambda v, m: math.floor(number(v) / number(m) + .5 + 1e-9) * number(m), n, s)
    def f_ceiling(self, n, s): return self.each(lambda v, m=1: math.ceil(number(v) / number(m) - 1e-9) * number(m), n, s)
    def f_floor(self, n, s): return self.each(lambda v, m=1: math.floor(number(v) / number(m) + 1e-9) * number(m), n, s)
    def f_product(self, n, s): return math.prod(self.nums(n, s))

    def f_sqrt(self, n, s):
        value = number(self.one(n, 0, s))
        if value < 0:
            raise FormulaError('#NUM!')
        return math.sqrt(value)

    def f_subtotal(self, n, s):
        kind, v = int(number(self.one(n, 0, s))) % 100, self.nums(n[1:], s)
        return {1: lambda: sum(v) / len(v), 2: lambda: len(v), 3: lambda: sum(x not in (None, '') for x in self.flat(n[1:], s)), 4: lambda: max(v), 5: lambda: min(v), 9: lambda: sum(v)}[kind]()

    def f_pmt(self, n, s):
        rate, count, present = (number(self.one(n, i, s)) for i in range(3))
        future = number(self.one(n, 3, s, 0))
        if not count:
            raise FormulaError('#NUM!')
        if not rate:
            return -(present + future) / count
        grow = (1 + rate) ** count
        return -(present * grow + future) * rate / (grow - 1)

    # ---- true, false, what is it
    def f_isblank(self, n, s): return self.each(lambda v: v is None, n, s)
    def f_istext(self, n, s): return self.each(lambda v: isinstance(v, str), n, s)

    def _bad(self, n, s, only_na=False):
        try:
            self.evaluate(n[0], s)
        except sc.Unsupported:
            raise
        except (FormulaError, ZeroDivisionError) as exc:
            return not only_na or '#N/A' in str(exc)
        return False

    def f_iserror(self, n, s): return self._bad(n, s)
    def f_isna(self, n, s): return self._bad(n, s, True)
    def f_ifna(self, n, s): return self.evaluate(n[1], s) if self._bad(n, s, True) else self.evaluate(n[0], s)

    def f_ifs(self, n, s):
        for i in range(0, len(n), 2):
            if self.evaluate(n[i], s):
                return self.evaluate(n[i + 1], s)
        raise FormulaError('#N/A')

    def f_rows(self, n, s): return len(self.grid(n[0], s))
    def f_columns(self, n, s): return len(self.grid(n[0], s)[0])

    def f_row(self, n, s):
        if not n or n[0][0] != 'ref':
            raise sc.Unsupported('ROW without a cell')
        first, last = (n[0][1][1].split(':') * 2)[:2]
        out = list(range(sc.split_ref(first)[1], sc.split_ref(last)[1] + 1))
        return out if len(out) > 1 else out[0]

    # ---- dates and times
    def f_now(self, n, s): return serial(self.today) + self.now
    def f_eomonth(self, n, s): return self.each(lambda d, m: serial(month_add(day_of(d).replace(day=1), int(number(m)) + 1)) - 1, n, s)
    def f_days(self, n, s): return self.each(lambda b, a: int(number(b)) - int(number(a)), n, s)
    def f_time(self, n, s): return (number(self.one(n, 0, s)) * 3600 + number(self.one(n, 1, s)) * 60 + number(self.one(n, 2, s))) / 86400 % 1
    def f_hour(self, n, s): return self.each(lambda v: round(number(v) % 1 * 86400) // 3600 % 24, n, s)
    def f_minute(self, n, s): return self.each(lambda v: round(number(v) % 1 * 86400) // 60 % 60, n, s)
    def f_isoweeknum(self, n, s): return self.each(lambda v: day_of(v).isocalendar()[1], n, s)

    def f_weeknum(self, n, s):
        kind = int(number(self.one(n, 1, s, 1)))
        if kind == 21:
            return self.f_isoweeknum(n[:1], s)
        day = day_of(self.one(n, 0, s))
        first = day.replace(month=1, day=1)
        lead = first.isoweekday() % 7 if kind == 1 else first.isoweekday() - 1
        return ((day - first).days + lead) // 7 + 1

    def _workdays(self, n, i, s):
        return {int(v) for v in self.nums([n[i]], s)} if len(n) > i else set()

    def f_networkdays(self, n, s):
        a, b, off = int(number(self.one(n, 0, s))), int(number(self.one(n, 1, s))), self._workdays(n, 2, s)
        sign = 1 if a <= b else -1
        return sign * sum(day_of(d).weekday() < 5 and d not in off for d in range(min(a, b), max(a, b) + 1))

    def f_workday(self, n, s):
        d, left, off = int(number(self.one(n, 0, s))), int(number(self.one(n, 1, s))), self._workdays(n, 2, s)
        step = 1 if left >= 0 else -1
        while left:
            d += step
            if day_of(d).weekday() < 5 and d not in off:
                left -= step
        return d

    def f_datedif(self, n, s):
        a, b, unit = day_of(self.one(n, 0, s)), day_of(self.one(n, 1, s)), text(self.one(n, 2, s)).upper()
        if a > b:
            raise FormulaError('#NUM!')
        months = (b.year - a.year) * 12 + b.month - a.month - (b.day < a.day)
        if unit == 'D':
            return (b - a).days
        if unit in ('M', 'Y', 'YM'):
            return {'M': months, 'Y': months // 12, 'YM': months % 12}[unit]
        if unit == 'MD':
            return (b - month_add(a, months)).days
        raise sc.Unsupported('DATEDIF ' + unit)

    # ---- the same for a whole list at once (inside SUMPRODUCT)
    def f_month(self, n, s): return self.each(lambda v: day_of(v).month, n, s)
    def f_year(self, n, s): return self.each(lambda v: day_of(v).year, n, s)

    def f_isnumber(self, n, s):
        """An error inside is no number, so the answer is FALSE and not the error."""
        try:
            return self.each(lambda v: isinstance(v, (int, float)) and not isinstance(v, bool), n[:1], s)
        except FormulaError:
            return False

    def f_weekday(self, n, s):
        kind = int(self.one(n, 1, s)) if len(n) > 1 else 1
        if kind not in (1, 2):
            raise sc.Unsupported('WEEKDAY return type')
        return self.each(lambda v: (int(number(v)) - 2) % 7 + 1 if kind == 2 else (int(number(v)) - 1) % 7 + 1, n[:1], s)

    def f_countif(self, n, s):
        values, wanted = self.flat([n[0]], s), self.evaluate(n[1], s)
        count = lambda t: sum(sc.criterion(v, t) for v in values)
        return [count(t) for t in wanted] if isinstance(wanted, list) else count(wanted)

    def f_indirect(self, n, s): return self.evaluate(sc.Parser(text(self.one(n, 0, s))).parse(), s)
