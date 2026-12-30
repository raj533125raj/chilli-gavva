"""Read-only XLSX truth checks, using a bounded stdlib formula interpreter.

Never trusts cached results and never opens a workbook with macros enabled.
Unsupported syntax is a reported problem, never a fabricated calculation.
All mutation probes run in memory; no buyer file or private database is written.
"""
from __future__ import annotations

import calendar
import datetime as dt
import fnmatch
import functools
import json
import math
import operator
from pathlib import Path
import posixpath
import re
import sqlite3
import xml.etree.ElementTree as ET
import zipfile

NS = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
REL = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
EPOCH = dt.date(1899, 12, 30)
ERRORS = {'#REF!', '#DIV/0!', '#NAME?', '#VALUE!', '#NUM!', '#N/A', '#SPILL!', '#CALC!'}
ROOT = Path(__file__).resolve().parent


class FormulaError(ValueError):
    pass


class Unsupported(FormulaError):
    pass


def number(value):
    if value is None or value == '':
        return 0
    if isinstance(value, (int, float)):
        return value
    try:
        return float(value)
    except (TypeError, ValueError):
        raise FormulaError('#VALUE!') from None


def flatten(values):
    for value in values:
        if isinstance(value, list):
            yield from flatten(value)
        else:
            yield value


def vector(fn, *args):
    arrays = [a for a in args if isinstance(a, list)]
    if not arrays:
        return fn(*args)
    size = len(arrays[0])
    if any(len(a) != size for a in arrays):
        raise FormulaError('#VALUE! range lengths differ')
    return [vector(fn, *(a[i] if isinstance(a, list) else a for a in args)) for i in range(size)]


COMPARE = {'=': operator.eq, '<>': operator.ne, '<': operator.lt, '>': operator.gt, '<=': operator.le, '>=': operator.ge}
CONDITION = re.compile(r'^(<=|>=|<>|=|<|>)(.*)$')


def compare(a, b, op):
    # Excel treats a reference to an empty cell as zero or an empty string.
    if a is None:
        a = '' if isinstance(b, str) else 0
    if b is None:
        b = '' if isinstance(a, str) else 0
    if isinstance(a, str) and isinstance(b, str):
        a, b = a.casefold(), b.casefold()
    elif isinstance(a, str) != isinstance(b, str):
        if op in ('=', '<>'):
            return op == '<>'
        a, b = (1, 0) if isinstance(a, str) else (0, 1)
    return COMPARE[op](a, b)


def criterion(value, target):
    if isinstance(target, str):
        match = CONDITION.match(target)
        if match:
            op, target = match.groups()
            try:
                target = float(target)
                if op in ('<', '>', '<=', '>=') and (isinstance(value, bool) or not isinstance(value, (int, float))):
                    return False                     # Excel and Google Sheets skip text and empty cells here
                value = number(value)
            except (ValueError, FormulaError):
                if isinstance(target, float):
                    return op == '<>'
            return compare(value, target, op)
        if '*' in target or '?' in target:
            return fnmatch.fnmatchcase(str(value or '').casefold(), target.casefold())
    return compare(value, target, '=')


# Tokenization is anchored at each character: unknown syntax cannot be skipped.
TOKEN = re.compile(r'\s*(?:("(?:[^"]|"")*")|'
                   r"((?:'(?:[^']|'')+'|[A-Za-z_][A-Za-z0-9_. ]*)!)?"
                   r'(\$?[A-Za-z]{1,3}\$?[1-9][0-9]*(?::\$?[A-Za-z]{1,3}\$?[1-9][0-9]*)?)(?![A-Za-z0-9_(])|'
                   r'(\d+(?:\.\d*)?(?:[Ee][+-]?\d+)?)|([A-Za-z_][A-Za-z0-9_.]*)|'
                   r'(#[A-Z0-9/]+[!?]?)|(<=|>=|<>|[+*/^&=<>(),:%-]))')


class Parser:
    """Pratt parser producing an AST so IF and IFERROR are actually lazy."""
    PRIORITY = {'=': 1, '<>': 1, '<': 1, '>': 1, '<=': 1, '>=': 1,
                '&': 2, '+': 3, '-': 3, '*': 4, '/': 4, '^': 5}

    def __init__(self, formula):
        self.tokens, self.pos = [], 0
        formula = formula.removeprefix('=').strip()
        offset = 0
        while offset < len(formula):
            match = TOKEN.match(formula, offset)
            if not match:
                raise Unsupported('Unsupported syntax: ' + formula[offset:offset + 30])
            string, sheet, ref, num, name, error, op = match.groups()
            if string is not None:
                token = ('literal', string[1:-1].replace('""', '"'))
            elif ref:
                token = ('ref', ((sheet[:-1].strip("'").replace("''", "'") if sheet else None), ref.replace('$', '').upper()))
            elif num:
                token = ('literal', float(num))
            elif error:
                token = ('error', error)
            else:
                token = (op or name.upper(), None)
            self.tokens.append(token)
            offset = match.end()
        self.tokens.append(('end', None))

    def take(self, expected=None):
        token = self.tokens[self.pos]
        if expected and token[0] != expected:
            raise FormulaError('#VALUE! expected ' + expected)
        self.pos += 1
        return token

    def parse(self):
        node = self.expression()
        self.take('end')
        return node

    def expression(self, minimum=0):
        kind, value = self.take()
        if kind in ('literal', 'ref', 'error'):
            node = (kind, value)
        elif kind in ('+', '-'):
            node = ('unary', kind, self.expression(5))
        elif kind == '(':
            node = self.expression()
            self.take(')')
        elif kind in ('TRUE', 'FALSE'):
            node = ('boolean', kind == 'TRUE')
            if self.tokens[self.pos][0] == '(':
                self.take('('); self.take(')')
        elif self.tokens[self.pos][0] == '(':
            self.take('(')
            args = []
            if self.tokens[self.pos][0] != ')':
                while True:
                    args.append(self.expression())
                    if self.tokens[self.pos][0] != ',':
                        break
                    self.take(',')
            self.take(')')
            node = ('call', kind, tuple(args))
        else:
            node = ('name', kind)
        while True:
            op = self.tokens[self.pos][0]
            if op == '%':
                self.take('%'); node = ('binary', '/', node, ('literal', 100))
                continue
            priority = self.PRIORITY.get(op, -1)
            if priority < minimum:
                return node
            self.take()
            node = ('binary', op, node, self.expression(priority + (op != '^')))


@functools.lru_cache(maxsize=20000)
def parsed(formula):
    """The tree of a formula; the same formula in another workbook is not read again (a tree never changes)."""
    return Parser(formula).parse()


def split_ref(ref):
    match = re.fullmatch(r'([A-Z]+)(\d+)', ref)
    if not match:
        raise FormulaError('#REF!')
    col = 0
    for char in match[1]:
        col = col * 26 + ord(char) - 64
    return col, int(match[2])


def column(index):
    result = ''
    while index:
        index, rem = divmod(index - 1, 26)
        result = chr(65 + rem) + result
    return result


def addresses(ref):
    ends = ref.split(':')
    c1, r1 = split_ref(ends[0]); c2, r2 = split_ref(ends[-1])
    if r2 < r1 or c2 < c1 or (r2 - r1 + 1) * (c2 - c1 + 1) > 100000:
        raise Unsupported('Range exceeds audit bound')
    return [column(c) + str(r) for r in range(r1, r2 + 1) for c in range(c1, c2 + 1)]


def references(node):
    if node[0] == 'ref':
        yield node[1]
    elif node[0] in ('binary', 'unary'):
        for child in node[2:]:
            yield from references(child)
    elif node[0] == 'call':
        for child in node[2]:
            yield from references(child)


class Book:
    def __init__(self, path, today=None):
        self.cells, self.sheets, self.styles = {}, {}, []
        self.today = today or dt.date.today()
        self.cache, self.active, self.overrides, self.trees, self.expression_cache = {}, set(), {}, {}, {}
        with zipfile.ZipFile(path) as archive:
            if sum(i.file_size for i in archive.infolist()) > 64 * 1024 * 1024:
                raise ValueError('Workbook exceeds audit size limit')
            workbook = ET.fromstring(archive.read('xl/workbook.xml'))
            self.names = {n.get('name').upper(): n.text for n in workbook.findall(NS + 'definedNames/' + NS + 'definedName')
                          if n.get('localSheetId') is None}
            self.epoch = dt.date(1904, 1, 1) if workbook.find(NS + 'workbookPr') is not None and workbook.find(NS + 'workbookPr').get('date1904') in ('1', 'true') else EPOCH
            rels = {r.get('Id'): r.get('Target') for r in ET.fromstring(archive.read('xl/_rels/workbook.xml.rels'))}
            strings = []
            if 'xl/sharedStrings.xml' in archive.namelist():
                strings = [''.join(n.itertext()) for n in ET.fromstring(archive.read('xl/sharedStrings.xml'))]
            if 'xl/styles.xml' in archive.namelist():
                styles = ET.fromstring(archive.read('xl/styles.xml'))
                self.styles = list(styles.find(NS + 'cellXfs'))
                self.formats = {int(n.get('numFmtId')): n.get('formatCode', '') for n in styles.findall(NS + 'numFmts/' + NS + 'numFmt')}
            else:
                self.formats = {}
            for sheet in workbook.findall(NS + 'sheets/' + NS + 'sheet'):
                name = sheet.get('name')
                target = rels[sheet.get(REL + 'id')]
                target = posixpath.normpath(target.lstrip('/') if target.startswith('/') else 'xl/' + target)
                xml = ET.fromstring(archive.read(target))
                self.sheets[name] = xml
                for cell in xml.iter(NS + 'c'):
                    ref = cell.get('r')
                    raw, formula = cell.find(NS + 'v'), cell.find(NS + 'f')
                    value = raw.text if raw is not None else None
                    kind = cell.get('t')
                    if kind == 'inlineStr':
                        value = ''.join(n.text or '' for n in cell.iter(NS + 't'))
                    elif kind == 's':
                        value = strings[int(value)]
                    elif kind == 'b':
                        value = value == '1'
                    elif kind not in ('str', 'e', 'd') and value is not None:
                        value = float(value)
                    self.cells[name, ref] = {'value': value, 'formula': formula.text if formula is not None else None,
                                             'style': int(cell.get('s', 0)), 'type': kind}
                    if formula is not None and (not formula.text or formula.get('t') in ('shared', 'array', 'dataTable')):
                        self.cells[name, ref]['formula'] = '__UNSUPPORTED_SHARED_ARRAY__'

    def reset(self, overrides=None):
        self.cache, self.active, self.overrides, self.expression_cache = {}, set(), overrides or {}, {}

    def cell(self, sheet, ref):
        key = sheet, ref
        if sheet not in self.sheets:
            raise FormulaError('#REF! unknown sheet ' + sheet)
        if key in self.overrides:
            return self.overrides[key]
        if key in self.cache:
            return self.cache[key]
        if key in self.active:
            raise FormulaError('#REF! circular reference')
        data = self.cells.get(key, {})
        formula = data.get('formula')
        if not formula:
            value = data.get('value')
            if data.get('type') == 'e' or isinstance(value, str) and value in ERRORS:
                raise FormulaError(value)
            return value
        self.active.add(key)
        try:
            if formula not in self.trees:
                self.trees[formula] = parsed(formula)
            result = self.evaluate(self.trees[formula], sheet)
            if isinstance(result, float) and not math.isfinite(result):
                raise FormulaError('#NUM!')
            self.cache[key] = result
            return result
        finally:
            self.active.remove(key)

    def evaluate(self, node, sheet):
        key = sheet, node
        if key not in self.expression_cache:
            self.expression_cache[key] = self._evaluate(node, sheet)
        return self.expression_cache[key]

    def _evaluate(self, node, sheet):
        kind = node[0]
        if kind in ('literal', 'boolean'):
            return node[1]
        if kind == 'name':
            if node[1] not in self.names:
                raise Unsupported('Unknown name: ' + node[1])
            return self.evaluate(parsed(self.names[node[1]]), sheet)
        if kind == 'error':
            raise FormulaError(node[1])
        if kind == 'ref':
            owner, ref = node[1]
            values = [self.cell(owner or sheet, address) for address in addresses(ref)]
            return values if ':' in ref else values[0]
        if kind == 'unary':
            return vector(lambda x: number(x) * (-1 if node[1] == '-' else 1), self.evaluate(node[2], sheet))
        if kind == 'binary':
            op = node[1]
            a, b = self.evaluate(node[2], sheet), self.evaluate(node[3], sheet)
            def calc(a, b):
                if op in ('=', '<>', '<', '>', '<=', '>='):
                    return compare(a, b, op)
                if op == '&':
                    return ('' if a is None else str(int(a)) if isinstance(a, float) and a.is_integer() else str(a)) + ('' if b is None else str(int(b)) if isinstance(b, float) and b.is_integer() else str(b))
                a, b = number(a), number(b)
                if op == '+': return a + b
                if op == '-': return a - b
                if op == '*': return a * b
                if op == '/':
                    if b == 0: raise FormulaError('#DIV/0!')
                    return a / b
                if op == '^': return a ** b
                raise Unsupported(op)
            return vector(calc, a, b)
        name, nodes = node[1], node[2]
        if name == 'IF':
            condition = self.evaluate(nodes[0], sheet)
            if isinstance(condition, list):
                raise Unsupported('Array IF')
            return self.evaluate(nodes[1] if condition else nodes[2], sheet) if condition or len(nodes) > 2 else False
        if name == 'IFERROR':
            try:
                return self.evaluate(nodes[0], sheet)
            except Unsupported:
                raise
            except (FormulaError, ZeroDivisionError, OverflowError, ValueError):
                return self.evaluate(nodes[1], sheet)
        args = [self.evaluate(n, sheet) for n in nodes]
        flat = list(flatten(args))
        nums = [n for n in flat if isinstance(n, (int, float)) and not isinstance(n, bool)]
        if name == 'N':                          # like Excel and Google Sheets: of a range, only its first cell
            while isinstance(args[0], list):
                args[0] = args[0][0]
            return vector(lambda x: int(x) if isinstance(x, bool) else x if isinstance(x, (int, float)) else 0, args[0])
        if name == 'ISNUMBER': return vector(lambda x: isinstance(x, (int, float)) and not isinstance(x, bool), args[0])
        if name == 'SUM': return sum(nums)
        if name == 'COUNT': return len(nums)
        if name == 'COUNTA': return sum(x is not None and x != '' for x in flat)
        if name == 'LEN': return len(str(args[0] or ''))
        if name == 'MAX': return max(nums, default=0)
        if name == 'MIN': return min(nums, default=0)
        if name == 'AND': return all(flat)
        if name == 'OR': return any(flat)
        if name == 'NOT': return not args[0]
        if name == 'ABS': return vector(lambda x: abs(number(x)), args[0])
        if name in ('ROUND', 'ROUNDUP', 'ROUNDDOWN'):
            scale = 10 ** int(args[1])
            def rounding(x):
                x = number(x)
                value = abs(x) * scale
                out = math.floor(value + .5) if name == 'ROUND' else math.ceil(value) if name == 'ROUNDUP' else math.floor(value)
                return math.copysign(out / scale, x)
            return vector(rounding, args[0])
        if name == 'INT': return math.floor(number(args[0]))
        if name == 'REPT': return str(args[0]) * min(10000, max(0, int(number(args[1]))))
        if name in ('SMALL', 'LARGE'):
            k = int(args[1])
            found = sorted((x for x in flatten([args[0]]) if isinstance(x, (int, float)) and not isinstance(x, bool)),
                           reverse=name == 'LARGE')     # text and empty cells are skipped, as in Excel and Google Sheets
            if k < 1 or k > len(found): raise FormulaError('#NUM!')
            return found[k - 1]
        if name == 'SUMPRODUCT':
            lists = [x if isinstance(x, list) else [x] for x in args]
            if len({len(x) for x in lists}) != 1: raise FormulaError('#VALUE!')
            return sum(math.prod(number(v) if not isinstance(v, str) else 0 for v in group) for group in zip(*lists))
        if name in ('SUMIF', 'COUNTIF', 'AVERAGEIF', 'SUMIFS', 'COUNTIFS'):
            if name in ('SUMIF', 'COUNTIF', 'AVERAGEIF'):
                ranges, targets = [args[0]], [args[1]]
                values = args[2] if len(args) > 2 else args[0]
            else:
                rest = args if name == 'COUNTIFS' else args[1:]
                ranges, targets = rest[::2], rest[1::2]
                values = ranges[0] if name == 'COUNTIFS' else args[0]
            if len({len(v) for v in [values] + ranges}) != 1: raise FormulaError('#VALUE!')
            matches = [i for i in range(len(values)) if all(criterion(r[i], t) for r, t in zip(ranges, targets))]
            if name.startswith('COUNT'): return len(matches)
            selected = [values[i] for i in matches if isinstance(values[i], (int, float))]
            if name == 'AVERAGEIF':
                if not selected: raise FormulaError('#DIV/0!')
                return sum(selected) / len(selected)
            return sum(selected)
        if name == 'INDEX':
            index = int(args[1])
            if index < 1 or index > len(args[0]): raise FormulaError('#REF!')
            return args[0][index - 1]
        if name == 'MATCH':
            if len(args) < 3 or args[2] != 0: raise Unsupported('Approximate MATCH')
            for i, v in enumerate(args[1], 1):
                if compare(v, args[0], '='): return i
            raise FormulaError('#N/A')
        if name == 'NPER':
            rate, pay, present = map(number, args[:3])
            future = number(args[3]) if len(args) > 3 else 0
            due = number(args[4]) if len(args) > 4 else 0
            if rate == 0:
                if not pay: raise FormulaError('#DIV/0!')
                return -(present + future) / pay
            p = pay * (1 + rate * due)
            try: return math.log((p - future * rate) / (present * rate + p)) / math.log(1 + rate)
            except (ValueError, ZeroDivisionError): raise FormulaError('#NUM!') from None
        if name == 'DATE':
            year, month, day = map(lambda x: int(number(x)), args)
            if 0 <= year < 1900: year += 1900
            year, month = year + (month - 1) // 12, (month - 1) % 12 + 1
            return (dt.date(year, month, 1) + dt.timedelta(days=day - 1) - self.epoch).days
        if name == 'TODAY': return (self.today - self.epoch).days
        if name in ('YEAR', 'MONTH', 'DAY'):
            day = self.epoch + dt.timedelta(days=int(number(args[0])))
            return getattr(day, name.lower())
        if name == 'WEEKDAY':
            day = self.epoch + dt.timedelta(days=int(number(args[0])))
            mode = int(args[1]) if len(args) > 1 else 1
            if mode == 2: return day.isoweekday()
            if mode == 1: return day.isoweekday() % 7 + 1
            raise Unsupported('WEEKDAY return type')
        if name == 'EDATE':
            day = self.epoch + dt.timedelta(days=int(number(args[0])))
            m = day.year * 12 + day.month - 1 + int(number(args[1]))
            year, month = m // 12, m % 12 + 1
            return (dt.date(year, month, min(day.day, calendar.monthrange(year, month)[1])) - self.epoch).days
        if name == 'TEXT':
            fmt = str(args[1]).lower()
            if re.fullmatch(r'0(?:\.0+)?', fmt):
                places = len(fmt.split('.')[1]) if '.' in fmt else 0
                return f'{number(args[0]):.{places}f}'
            if fmt in ('mmmm', 'mmm', 'yyyy', 'yyyy-mm-dd'):
                day = self.epoch + dt.timedelta(days=int(number(args[0])))
                return day.strftime({'mmmm': '%B', 'mmm': '%b', 'yyyy': '%Y', 'yyyy-mm-dd': '%Y-%m-%d'}[fmt])
            raise Unsupported('TEXT format ' + fmt)
        raise Unsupported('Function ' + name)

    def calculate(self):
        values, problems = {}, []
        for key, data in self.cells.items():
            if data['formula'] or data['type'] == 'e' or isinstance(data['value'], str) and data['value'] in ERRORS:
                try:
                    values[key] = self.cell(*key)
                except (FormulaError, ArithmeticError, ValueError, TypeError, IndexError, RecursionError) as exc:
                    problems.append(f'{key[0]}!{key[1]}: {exc}')
        return values, problems

    def is_input(self, data):
        """A cell the buyer types in: the shared blue styles 18-26, or any later style that is not locked."""
        style = data['style']
        if style < 27:
            return style >= 18
        xf = self.styles[style] if style < len(self.styles) else None
        protection = xf.find(NS + 'protection') if xf is not None else None
        return protection is not None and protection.get('locked') == '0'

    def is_date(self, data):
        style = self.styles[data['style']] if data['style'] < len(self.styles) else None
        fmt = int(style.get('numFmtId', 0)) if style is not None else 0
        code = re.sub(r'"[^"]*"|\[[^]]*\]', '', self.formats.get(fmt, '')).lower()
        return fmt in set(range(14, 23)) | set(range(45, 48)) or bool(re.search(r'[yd]', code))


def check_workbook(path, today=None):
    """Score recalculation, typed totals, date storage, dropdowns and 3 input probes."""
    problems, probes = [], []
    try:
        book = Book(path, today)
        baseline, issues = book.calculate()
        problems.extend('Empty/sample data: ' + issue for issue in issues)
        seed = {}
        numeric_inputs = []
        for sheet, xml in book.sheets.items():
            for validation in xml.iter(NS + 'dataValidation'):
                formula = validation.findtext(NS + 'formula1', '')
                if validation.get('type') == 'list':
                    options = formula.strip('"').split(',') if formula.startswith('"') else None
                    for group in validation.get('sqref', '').split():
                        refs = addresses(group.replace('$', ''))
                        if not options:
                            try:
                                node = Parser(formula).parse()
                                options = list(flatten([book.evaluate(node, sheet)]))
                            except (FormulaError, TypeError, ValueError):
                                problems.append(f'{sheet}!{group}: invalid dropdown source')
                                continue
                        if not any(o is not None and o != '' for o in options):
                            # A blank dynamic debt-name list is valid before the buyer enters debts.
                            if not formula or formula.startswith('"'):
                                problems.append(f'{sheet}!{group}: empty dropdown')
                        for ref in refs:
                            value = book.cell(sheet, ref)
                            if value not in (None, '') and not any(compare(value, option, '=') for option in options):
                                problems.append(f'{sheet}!{ref}: value outside dropdown')
                            if options and (sheet, ref) not in seed:
                                seed[sheet, ref] = next((o for o in options if o not in (None, '')), None)
            guide = any(word in sheet.lower() for word in ('start here', 'instructions', 'example', 'lists'))
            for (owner, ref), data in book.cells.items():
                if owner != sheet or data['formula']:
                    continue
                c, row = split_ref(ref)
                value = data['value']
                left = book.cells.get((sheet, column(max(1, c - 1)) + str(row)), {}).get('value')
                header = book.cells.get((sheet, column(c) + '1'), {}).get('value', '')
                date = book.is_date(data) or re.search(r'\bdate\b', str(header), re.I)
                if row > 1 and date and value not in (None, '') and not isinstance(value, (int, float)):
                    problems.append(f'{sheet}!{ref}: date is text, not a real Excel date')
                if isinstance(value, (int, float)) and re.search(r'\b(total|balance left|net|subtotal)\b', str(left), re.I):
                    problems.append(f'{sheet}!{ref}: hard-coded total needs a formula')
                if guide or row < 2:
                    continue
                named = data['style'] >= 27           # a heading, key number or note of the newer layouts
                if named and not book.is_input(data):
                    continue
                header_cell = book.cells.get((sheet, column(c) + '1'), {})
                if book.is_input(data) and header_cell.get('style') == 1 and row > 4:
                    seed[sheet, ref] = None
                    continue
                if c == 2 and book.is_input(data) and re.fullmatch(r'year', str(left), re.I):
                    seed[sheet, ref] = 2027
                elif date:
                    seed[sheet, ref] = (dt.date(2027, 1, 8) - book.epoch).days
                elif (isinstance(value, (int, float)) or not named and data['style'] % 9 in (2, 7, 8)
                      or data['style'] >= 18 and re.search(r'amount|balance|payment|rate|income|budget|spent|cost|saved|goal|added|taken|target|due day', str(header), re.I)):
                    seed[sheet, ref] = 11
                    numeric_inputs.append((sheet, ref))
                elif data['style'] % 9 not in (1, 5, 6) and len(str(value or '')) < 80:
                    seed.setdefault((sheet, ref), 'Sample')
        # The shared writer omits empty cells. Reconstruct the first three entry
        # rows from the real header and existing formula rows, never the whole grid.
        extents = {}
        for (sheet, _), data in book.cells.items():
            if not data['formula']:
                continue
            try:
                for owner, address in references(Parser(data['formula']).parse()):
                    owner = owner or sheet
                    extents[owner] = max(extents.get(owner, 1), split_ref(address.split(':')[-1])[1])
            except FormulaError:
                continue
        for sheet in book.sheets:
            headers = [(ref, data) for (s, ref), data in book.cells.items()
                       if s == sheet and split_ref(ref)[1] == 1 and data['style'] == 1]
            if not headers:
                continue
            last = max(extents.get(sheet, 1), max((split_ref(ref)[1] for s, ref in book.cells if s == sheet), default=1))
            for ref, data in headers:
                c, _ = split_ref(ref)
                text = str(data['value'] or '')
                for row in range(2, min(last, 4) + 1):
                    key = sheet, column(c) + str(row)
                    if book.cells.get(key, {}).get('formula'):
                        continue
                    if re.search(r'\bdate\b', text, re.I):
                        seed[key] = (dt.date(2027, 1, 8) - book.epoch).days
                    elif re.search(r'amount|balance|payment|rate|income|budget|spent|cost|saved|goal|added|taken|target', text, re.I):
                        seed[key] = 11
                        numeric_inputs.append(key)
                    else:
                        seed.setdefault(key, 'Sample')
        # Discover cross-sheet blank scalar dependencies from the AST so a
        # referenced input belongs to the correct sheet, even with quoted names.
        for (sheet, ref), data in book.cells.items():
            if not data['formula']:
                continue
            try:
                tree = Parser(data['formula']).parse()
            except FormulaError:
                continue
            for owner, address in references(tree):
                if ':' in address:
                    continue
                key = owner or sheet, address
                if key not in book.cells and key not in seed:
                    col, row = split_ref(address)
                    left = book.cells.get((key[0], column(max(1, col - 1)) + str(row)), {})
                    if col == 2 and left.get('style') == 6:
                        seed[key] = 11
                        if key not in numeric_inputs:
                            numeric_inputs.append(key)
        # Exercise the empty input case independently of the workbook's stored
        # sample values. Constants, headings and formulas remain unchanged.
        book.reset({key: None for key in seed})
        _, empty_issues = book.calculate()
        problems.extend('Empty inputs: ' + issue for issue in empty_issues)
        # All blank input columns represented by styles are seeded together so
        # IF(name="",...) and date/category filters exercise their nonblank path.
        book.reset(seed)
        sample_values, issues = book.calculate()
        problems.extend('Probe sample: ' + issue for issue in issues)
        # Probe one cell per numeric input column, bounded to 40 columns.
        groups = {}
        for key in numeric_inputs:
            groups.setdefault((key[0], split_ref(key[1])[0]), key)
        for key in list(groups.values())[:40]:
            results = []
            changed = False
            for value in (7, 19, 43):
                overrides = dict(seed); overrides[key] = value
                book.reset(overrides)
                evaluated, issues = book.calculate()
                results.append(evaluated)
                problems.extend('Input probe: ' + issue for issue in issues)
            if results:
                changed = any(any(results[0].get(ref) != result.get(ref) for ref in results[0]) for result in results[1:])
            probes.append({'sheet': key[0], 'cell': key[1], 'values': [7, 19, 43], 'changed': changed})
        if numeric_inputs and baseline and not any(p['changed'] for p in probes):
            problems.append('Totals did not change for any of the three-value input probes')
        if not baseline and numeric_inputs:
            problems.append('Numeric inputs have no calculated totals')
        problems = list(dict.fromkeys(problems))
        return {'file': Path(path).name, 'score': max(0, 100 - 20 * len(problems)), 'problems': problems[:3],
                'problem_count': len(problems), 'formula_count': len(baseline), 'probes': probes,
                'engine': 'stdlib formula parser', 'verified': not problems,
                'sample_formula_count': len(sample_values)}
    except (OSError, ValueError, KeyError, ET.ParseError, zipfile.BadZipFile) as exc:
        return {'file': Path(path).name, 'score': 0, 'problems': ['Unreadable workbook: ' + str(exc)],
                'problem_count': 1, 'formula_count': 0, 'probes': [], 'verified': False,
                'engine': 'stdlib formula parser'}


def check_pack(folder):
    files = [check_workbook(path) for path in sorted(Path(folder).rglob('*.xlsx')) if not path.is_symlink()]
    import sheet_compatibility
    for file, path in zip(files, [p for p in sorted(Path(folder).rglob('*.xlsx')) if not p.is_symlink()]):
        try:
            risks = sheet_compatibility.check(path)
        except (ValueError, KeyError, ET.ParseError, zipfile.BadZipFile, OSError):
            risks = [{'feature': 'unreadable', 'apps': ['Google Sheets', 'Numbers'], 'detail': 'Import safety could not be checked'}]
        file['compatibility'] = risks
        if risks:
            file['score'] = max(0, file['score'] - 10 * len(risks))
            file['problems'] = (file['problems'] + ['Import safety: ' + r['feature'] + ' (' + ', '.join(r['apps']) + ')' for r in risks])[:3]
            file['verified'] = False
    problems = [f"{f['file']}: {p}" for f in files for p in f['problems']]
    return {'score': min((f['score'] for f in files), default=None), 'problems': problems[:3], 'files': files}


def audit_packs(packs):
    """Explicit ready/live records: id, status, folder. Never scans private live state implicitly."""
    return [dict(id=p['id'], status=p['status'], **check_pack(p['folder']))
            for p in packs if p.get('status') in ('ready', 'live', 'listed')]


def check_all(db_path=None, products_dir=None, today=None):
    """Use the same ready/live discovery and safe ZIP reader as the design audit.

    Each encrypted-restored upload pack is extracted to ONE temporary folder,
    checked, then removed before the next pack. No network or publication.
    """
    import tempfile
    import design_check
    import product_builder
    import tg_pictures
    base = Path(products_dir or product_builder.PRODUCTS_DIR)
    ids, live = design_check.pack_ids(db_path, base)
    results = []
    for aid in ids:
        with tempfile.TemporaryDirectory(prefix='chilli-sheet-') as tmp:
            folder = tg_pictures.find_product(aid, {'products_dir': str(base)}, tmp)
            if folder is None:
                results.append({'id': aid, 'status': 'live' if aid in live else 'ready', 'score': 0,
                                'files': [], 'problems': ['Pack files unavailable for verification']})
                continue
            result = check_pack(folder)
            result.update(id=aid, status='live' if aid in live else 'ready')
            results.append(result)
    return results


def daily(db_path=None, products_dir=None, now=None):
    """Save a private daily audit; only live failures queue an evening-card event.

    Existing message_diet.EVENING_ONLY keeps it out of the morning card and
    /more retains the exact sheet line. No new message or transport is added.
    """
    import guardrails
    import message_diet
    now = now or dt.datetime.now(dt.timezone.utc)
    day = message_diet.day(now)
    def connect():
        conn = guardrails.connect(db_path)
        conn.execute('CREATE TABLE IF NOT EXISTS sheet_audits(day TEXT PRIMARY KEY, results TEXT NOT NULL)')
        return conn
    with connect() as conn:
        if conn.execute('SELECT 1 FROM sheet_audits WHERE day=?', (day,)).fetchone():
            return None
    results = check_all(db_path, products_dir)
    failures = [r for r in results if r['status'] == 'live' and r['score'] is not None and r['score'] < 100]
    with connect() as conn:
        conn.execute('INSERT OR IGNORE INTO sheet_audits VALUES(?,?)', (day, json.dumps(results)))
    if failures:
        ids = ', '.join('#' + str(r['id']) for r in failures[:3])
        message_diet.enqueue(f'Sheet check: {len(failures)} live Packs lo problem undi ({ids}).\nNext: /more lo details chudandi.',
                             db_path, now, group=message_diet.EVENING_ONLY)
    return results


def evening_line(db_path=None, now=None):
    """Optional renderer handoff: current-day live failures only, no new Next."""
    import guardrails
    import message_diet
    try:
        with guardrails.connect(db_path) as conn:
            row = conn.execute('SELECT results FROM sheet_audits WHERE day=?', (message_diet.day(now),)).fetchone()
        results = json.loads(row[0]) if row else []
        count = sum(r['status'] == 'live' and r['score'] is not None and r['score'] < 100 for r in results)
        return f'Sheet check: {count} live Packs lo problem undi' if count else ''
    except (sqlite3.Error, ValueError, KeyError):
        return ''


def main(argv=None):
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folders', nargs='*', type=Path)
    parser.add_argument('--db')
    parser.add_argument('--products', type=Path)
    args = parser.parse_args(argv)
    results = audit_packs([{'id': i, 'status': 'ready', 'folder': p} for i, p in enumerate(args.folders, 1)]) if args.folders else check_all(args.db, args.products)
    print(json.dumps(results, indent=2))
    return int(any(r['score'] is not None and r['score'] < 100 for r in results))


if __name__ == '__main__':
    raise SystemExit(main())
