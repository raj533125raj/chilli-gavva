"""60 small free spreadsheets for the public site (job V2): plain files that work, never a cut-off paid file.

A sheet is described by blocks (fields, key numbers, tables) in free_sheets_money/work/school/home/events.py. This module writes
the .xlsx: the first tab is empty and ready to use, the tab "Example" is the same tab filled with made-up rows. There are no
locks, no macros, no links to other files and no currency signs. Each tab prints on one page, on A4 and on US Letter.

In a formula:  [Hours]  this row's cell of the column      {Hours}  the whole column      {Hours^}  from the first row to this row
               {log.Hours}  a column of another table      @Rate@   a field or key number  {#}  the number of this row
               {Hours-}  from the first row to the row above      [Hours^]  the cell above
"""
import datetime as dt
import io
import re
import zipfile
from xml.sax.saxutils import escape

INK, SOFT, GRID = '1D2B2A', '5B6770', 'C9D3CF'
FORMATS = {'text': 0, 'int': 3, 'num': 170, 'money': 4, 'pct': 9, 'pct1': 171, 'date': 172, 'time': 173, 'mark': 0, 'gen': 0, 'month': 174, 'plain': 1, 'day': 175}
CODES = {170: '#,##0.##', 171: '0.0%', 172: 'yyyy\\-mm\\-dd', 173: 'hh:mm', 174: 'mmm yyyy', 175: 'ddd'}
CODES[170] = '#,##0.0'
LEFT = ('text',)
LOOKS = {'stop': ('9C1C1C', 'FBE0DC'), 'soon': ('7A4B00', 'FFF0C9'), 'good': ('1E5B34', 'DFF2E4'), 'quiet': ('8A949E', 'F3F5F4'), 'bar': ('2A6F97', '2A6F97')}
GROUPS = {'money': ('Money', '175749'), 'work': ('Work and shop', '2A4379'), 'school': ('School', '59397C'), 'home': ('Home', '8A3A26'),
          'events': ('Events and clubs', '1B6272')}


def col_name(n):
    out = ''
    n += 1
    while n:
        n, rest = divmod(n - 1, 26)
        out = chr(65 + rest) + out
    return out


def C(name, width=14, kind='text', f=None, opts=None, fix=None, wrap=False, first=None):
    """One column. f = formula (first = another one for the first row), opts = drop-down words, fix = words that stand in the empty sheet too."""
    return dict(name=name, width=width, kind=kind, f=f, opts=opts, fix=fix, wrap=wrap, first=first)


def F(*fields):
    """Fields above the table: (label, kind, example value or '=formula'[, options])."""
    return dict(type='fields', fields=[f if len(f) > 3 else tuple(f) + (None,) for f in fields])


def K(*tiles):
    """Key numbers: (label, formula, kind)."""
    return dict(type='tiles', tiles=tiles)


def T(name, rows, columns, sample=(), total=None, right=False, rules=(), title='', height=None):
    """A table. sample = rows of values for the columns without a formula. rules = (condition, look[, column[, last column]])."""
    return dict(type='table', name=name, rows=rows, columns=columns, sample=sample, total=total or {}, right=right, rules=rules, title=title, height=height)


def H(title, categories, *series, bars=False, rows=14):
    """A chart below the right-hand table: series = (name, '{table.Column}')."""
    return dict(type='chart', title=title, categories=categories, series=series, bars=bars, rows=rows)


def N(text):
    return dict(type='note', text=text)


SHEETS = []


def S(slug, title, group, phrase, hint, blocks, page, want=(), words=(), topic='', tab='Sheet', wide=None, long=False, tags=()):
    """Register one sheet. page = the texts of its web page; want = (label, python function) that checks a result a second way."""
    SHEETS.append(dict(slug=slug, title=title, group=group, phrase=phrase, hint=hint, blocks=blocks, page=page, want=dict(want), words=words, topic=topic,
                       tab=tab, wide=wide, long=long, tags=tags))


def P(line, intro, fill, how, mistakes, faq):
    """Texts of the web page. how = (what the formula does, name of the column or key number whose real formula is shown)."""
    return dict(line=line, intro=intro, fill=fill, how=how, mistakes=mistakes, faq=faq)


# ---- values ---------------------------------------------------------------------------------------------
def real(value, kind):
    """A sample value as Python knows it: '01-04' is 4 January 2027 in a date column, '08:30' a time."""
    if value is None or isinstance(value, str) and not value.strip():
        return None
    if kind in ('date', 'month', 'day') and isinstance(value, str):
        return dt.date.fromisoformat(value if len(value) == 10 else '2027-' + value)
    return value


def stored(value, kind):
    value = real(value, kind)
    if isinstance(value, dt.date):
        return (value - dt.date(1899, 12, 30)).days
    if kind == 'time' and isinstance(value, str):
        h, m = value.split(':')
        return (int(h) * 60 + int(m)) / 1440
    return value


# ---- layout: blocks -> cells ------------------------------------------------------------------------------
class Layout:
    """One tab: cells {(row, column): (value, formula, style)}, merges, menus and colour rules."""

    def __init__(self, sheet, filled):
        self.sheet, self.filled = sheet, filled
        self.cells, self.merges, self.menus, self.rules, self.heights, self.charts = {}, [], [], [], {}, []
        self.names, self.tables, self.pending = {}, {}, []
        self.accent = GROUPS[sheet['group']][1]
        self.widths = []
        self.freeze = None
        self.build()

    def style(self, kind='text', size=11, bold=False, italic=False, ink=INK, fill=None, border=True, align=None, wrap=False, valign='center'):
        if align is None:
            align = 'left' if kind == 'text' else 'center' if kind in ('mark', 'date', 'time', 'month', 'day') else 'right'
        return (FORMATS[kind], size, bold, italic, ink, fill, border, align, valign, wrap)

    def put(self, r, c, value=None, formula=None, style=None):
        self.cells[r, c] = (value, formula, style or self.style())

    def span(self, r, c1, c2, value=None, formula=None, style=None, r2=None):
        for row in range(r, (r2 or r) + 1):
            for c in range(c1, c2 + 1):
                self.put(row, c, style=style)
        self.put(r, c1, value, formula, style)
        if c2 > c1 or (r2 or r) > r:
            self.merges.append(f'{col_name(c1)}{r}:{col_name(c2)}{r2 or r}')

    def cut(self, parts, first=0, last=None):
        """Split the columns first..last into pieces near the wanted shares: [(from, to)]."""
        last = len(self.widths) - 1 if last is None else last
        widths = self.widths[first:last + 1]
        total, goal, out, at = sum(widths), 0, [], first
        for n, share in enumerate(parts):
            goal += total * share / sum(parts)
            end, room = at, last - (len(parts) - n - 1)
            if n == len(parts) - 1:
                end = last
            else:
                while end < room and abs(sum(self.widths[first:end + 2]) - goal) < abs(sum(self.widths[first:end + 1]) - goal):
                    end += 1
            out.append((at, end))
            at = end + 1
        return out

    def build(self):
        blocks = self.sheet['blocks']
        mains = [b for b in blocks if b['type'] == 'table' and not b['right']]
        rights = [b for b in blocks if b['type'] == 'table' and b['right']]
        cols = max(len(b['columns']) for b in mains)
        self.widths = [max((b['columns'][i]['width'] for b in mains if i < len(b['columns'])), default=10) for i in range(cols)]
        for i in range(cols):          # a table of its own sets the width; stacked ones share the wider one
            self.widths[i] = max(self.widths[i], 4)
        self.main_cols = cols
        if rights:
            self.widths += [2.5] + [max(b['columns'][i]['width'] for b in rights if i < len(b['columns'])) for i in range(max(len(b['columns']) for b in rights))]
        full = len(self.widths) - 1
        self.span(1, 0, full, self.sheet['title'] + ((' - ejemplo' if self.sheet.get('lang') == 'es' else ' - example') if self.filled else ''),
                  style=self.style(size=16, bold=True, ink='FFFFFF', fill=self.accent, border=False))
        self.heights[1] = 30
        self.span(2, 0, full, self.sheet['hint'], style=self.style(size=10, italic=True, ink=SOFT, border=False, wrap=True))
        need = len(self.sheet['hint']) * 0.86
        self.heights[2] = 18 if need <= sum(self.widths) else 32
        row, right_row, main_top = 4, None, None
        for block in blocks:
            if block['type'] == 'fields':
                row = self.fields(block, row) + 1
            elif block['type'] == 'tiles':
                row = self.tiles(block, row) + 1
            elif block['type'] == 'note':
                self.span(row, 0, self.main_cols - 1, block['text'], style=self.style(size=10, ink=SOFT, border=False, wrap=True, valign='top'))
                self.heights[row] = 15 * max(1, -(-len(block['text']) // int(sum(self.widths[:self.main_cols]) * 1.05)))
                row += 2
            elif block['type'] == 'table' and not block['right']:
                main_top = main_top or row
                row = self.table(block, row, 0) + 1
            elif block['type'] == 'table':
                right_row = self.table(block, right_row or main_top or row, self.main_cols + 1) + 1
            elif block['type'] == 'chart':
                self.pending_chart = (block, right_row or row)
                start = right_row or row
                left = self.main_cols + 1 if rights else 0
                self.charts.append((block, start, left, len(self.widths) if rights else self.main_cols))
                if rights:
                    right_row = start + block['rows'] + 1
                else:
                    row = start + block['rows'] + 1
        self.last_row = max(max(r for r, _c in self.cells), max((c[1] + c[0]['rows'] for c in self.charts), default=0))
        first = next(b for b in blocks if b['type'] == 'table' and not b['right'])
        top = self.tables[first['name']]['top']
        if top <= 13 and first['rows'] > 14:
            self.freeze = top
        for (r, c), n, table, formula, style in self.pending:
            self.put(r, c, None, self.resolve(formula, r, n, table), style)
        for area, condition, look, r, table, whole in self.rules_raw:       # a rule for the whole line looks at a fixed column
            self.rules.append((area, self.resolve(re.sub(r'\[([^\[\]]+)\]', r'$[\1]', condition) if whole else condition, r, 1, table), look))

    rules_raw = ()

    def fields(self, block, row):
        rows = block['fields']
        pairs, spots = 2, None
        if len(rows) > 1 and self.main_cols >= 4 and sum(self.widths[:self.main_cols]) > 56:
            words = lambda f: 0 if str(f[2]).startswith('=') else len(str(f[2])) * 1.12 + 1
            spots = self.field_spots([max(len(f[0]) for f in rows[k::2]) for k in (0, 1)], [max(words(f) for f in rows[k::2]) for k in (0, 1)])
        if not spots:
            pairs, spots = 1, self.field_spots([max(len(f[0]) for f in rows)], [0])
        label = self.style(size=10, bold=True, ink=SOFT, border=False)
        for n, (name, kind, sample, options) in enumerate(rows):
            r, at = row + n // pairs, (n % pairs) * 2
            (a, b), (c, d) = spots[at], spots[at + 1]
            self.span(r, a, b, name, style=label)
            own = isinstance(sample, str) and sample.startswith('=')
            style = self.style('gen' if kind == 'num' and not own else kind, bold=True, fill='F0F3F1' if own else None, align='left')
            self.span(r, c, d, None if own or not self.filled else stored(sample, kind), style=style)
            if own:
                self.pending.append(((r, c), 1, None, sample, style))
            if options:
                self.menus.append((f'{col_name(c)}{r}', options))
            self.names[name] = f'${col_name(c)}${r}'
        return row + -(-len(rows) // pairs)

    def field_spots(self, lengths, needs):
        """Columns for label, value(, label, value): every label fits and every value has at least 11 characters. None = no room."""
        out = []
        halves = self.cut([1] * len(lengths), 0, self.main_cols - 1)
        for (first, last), length, need in zip(halves, lengths, needs):
            at = first
            while sum(self.widths[first:at + 1]) < length * 0.98 + 1.5 and at < last:
                at += 1
            if at == last or sum(self.widths[first:at + 1]) < length * 0.98 or sum(self.widths[at + 1:last + 1]) < max(11, need) and len(lengths) > 1:
                return None
            out += [(first, at), (at + 1, last)]
        return out

    def tiles(self, block, row):
        tiles = block['tiles']
        for spots, part in [(self.cut([1] * len(tiles), 0, self.main_cols - 1), tiles)] if len(tiles) <= self.main_cols else [
                (self.cut([1] * self.main_cols, 0, self.main_cols - 1), tiles[:self.main_cols])]:
            for (a, b), (name, formula, kind) in zip(spots, part):
                self.span(row, a, b, name, style=self.style(size=9, ink=SOFT, fill='EEF3F0', border=False, align='center', wrap=True))
                style = self.style(kind, size=14, bold=True, ink=self.accent, fill='EEF3F0', border=False, align='center')
                self.span(row + 1, a, b, style=style)
                self.pending.append(((row + 1, a), 1, None, formula, style))
                self.names[name] = f'${col_name(a)}${row + 1}'
                if len(name) * 0.95 > sum(self.widths[a:b + 1]):
                    self.heights[row] = 26
        self.heights[row + 1] = 24
        return row + 2

    def table(self, block, row, left):
        columns = block['columns']
        if block['title']:
            self.span(row, left, left + len(columns) - 1, block['title'], style=self.style(size=12, bold=True, ink=self.accent, border=False))
            row += 1
        top = row + 1
        self.tables[block['name']] = dict(left=left, top=top, rows=block['rows'], columns=[c['name'] for c in columns])
        tall = 1
        for i, c in enumerate(columns):
            self.put(row, left + i, c['name'], style=self.style(size=10, bold=True, ink='FFFFFF', fill=self.accent, align='left' if c['kind'] == 'text' else 'center', wrap=True))
            tall = max(tall, self._lines(c['name'], self.widths[left + i]))
        self.heights[row] = max(self.heights.get(row, 0), 6 + 13.5 * tall)      # a second table may begin in the same row
        typed = [i for i, c in enumerate(columns) if not c['f'] and c['fix'] is None]
        for n in range(block['rows']):
            r = top + n
            if block['height']:
                self.heights[r] = block['height']
            given = dict(zip(typed, block['sample'][n])) if self.filled and n < len(block['sample']) else {}
            for i, c in enumerate(columns):
                style = self.style('gen' if c['kind'] == 'num' and not c['f'] else c['kind'], fill='F0F3F1' if c['f'] else 'F7F9F8' if c['fix'] is not None else None, wrap=c['wrap'], bold=c['fix'] is not None and i == 0)
                if c['f']:
                    self.pending.append(((r, left + i), n + 1, block['name'], c['first'] if c['first'] and n == 0 else c['f'], style))
                    self.put(r, left + i, style=style)
                else:
                    value = c['fix'][n] if c['fix'] is not None and n < len(c['fix']) else given.get(i)
                    self.put(r, left + i, stored(value, c['kind']), style=style)
        end = top + block['rows'] - 1
        for i, c in enumerate(columns):
            if c['opts']:
                self.menus.append((f'{col_name(left + i)}{top}:{col_name(left + i)}{end}', c['opts']))
        self.rules_raw = list(self.rules_raw)
        for condition, look, *where in block['rules']:
            names = self.tables[block['name']]['columns']
            a, b = (left, left + len(columns) - 1) if not where else (left + names.index(where[0]), left + names.index(where[-1]))
            self.rules_raw.append((f'{col_name(a)}{top}:{col_name(b)}{end}', condition, look, top, block['name'], not where))
        if block['total']:
            r = end + 1
            for i, c in enumerate(columns):
                formula = block['total'].get(c['name'])
                kind = c['kind'] if formula and formula.startswith('=') else 'text'
                style = self.style(kind, bold=True, fill='E3EBE7')
                if formula and formula.startswith('='):
                    self.pending.append(((r, left + i), 1, block['name'], formula, style))
                    self.names.setdefault('Total ' + c['name'], f'${col_name(left + i)}${r}')
                self.put(r, left + i, formula if formula and not formula.startswith('=') else None, style=style)
            end = r
        return end + 1

    @staticmethod
    def _lines(name, width):
        lines, room = 1, width * 1.02 - 0.5
        used = 0
        for word in name.split():
            if used and used + 1 + len(word) > room:
                lines, used = lines + 1, len(word)
            else:
                used += len(word) + bool(used)
        return lines

    def _column(self, name, table):
        owner = None
        if '.' in name and name.split('.')[0] in self.tables:
            owner, name = name.split('.', 1)
        owners = [owner] if owner else [table] * (table is not None) + list(self.tables)
        for t in owners:
            if name in self.tables[t]['columns']:
                spot = self.tables[t]
                return col_name(spot['left'] + spot['columns'].index(name)), spot
        raise KeyError(f"{self.sheet['slug']}: no column {name}")

    def resolve(self, formula, row, n, table):
        def area(m):
            name = m[1]
            if name == '#':
                return str(n)
            grow = name.endswith('^')
            letter, spot = self._column(name.rstrip('^-'), table)
            if name.endswith('-'):                                   # from the first row to the row above this one
                return f'${letter}${spot["top"]}:{letter}{max(spot["top"], row - 1)}'
            if spot['rows'] == 1:
                return f'${letter}${spot["top"]}'
            return f'${letter}${spot["top"]}:{letter}{row}' if grow else f'${letter}${spot["top"]}:${letter}${spot["top"] + spot["rows"] - 1}'

        def field(m):
            if m[1] not in self.names:
                raise KeyError(f"{self.sheet['slug']}: no field {m[1]}")
            return self.names[m[1]]

        def cell(m):
            name = m[1]
            shift = -1 if name.endswith('^') else 0
            return self._column(name.rstrip('^'), table)[0] + str(row + shift)
        out = re.sub(r'\{([^{}]+)\}', area, formula)
        out = re.sub(r'@([^@]+)@', field, out)
        return re.sub(r'\[([^\[\]]+)\]', cell, out)


# ---- the file --------------------------------------------------------------------------------------------------
class Styles:
    def __init__(self):
        self.fonts, self.fills, self.xfs = ['<font><sz val="11"/><color rgb="FF%s"/><name val="Calibri"/></font>' % INK], [
            '<fill><patternFill patternType="none"/></fill>', '<fill><patternFill patternType="gray125"/></fill>'], [
            '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>']
        self.known = {}

    @staticmethod
    def _at(rows, xml):
        if xml not in rows:
            rows.append(xml)
        return rows.index(xml)

    def get(self, style):
        if style not in self.known:
            number, size, bold, italic, ink, fill, border, align, valign, wrap = style
            font = self._at(self.fonts, '<font>' + '<b/>' * bold + '<i/>' * italic + f'<sz val="{size}"/><color rgb="FF{ink}"/><name val="Calibri"/></font>')
            paint = self._at(self.fills, f'<fill><patternFill patternType="solid"><fgColor rgb="FF{fill}"/><bgColor indexed="64"/></patternFill></fill>') if fill else 0
            self.known[style] = self._at(self.xfs, f'<xf numFmtId="{number}" fontId="{font}" fillId="{paint}" borderId="{int(border)}" xfId="0" applyNumberFormat="1" '
                                         f'applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="{align}" vertical="{valign}"'
                                         + (' wrapText="1"' if wrap else '') + '/></xf>')
        return self.known[style]

    def xml(self):
        side = lambda tag: f'<{tag} style="thin"><color rgb="FF{GRID}"/></{tag}>'
        wrap = lambda tag, rows: f'<{tag} count="{len(rows)}">' + ''.join(rows) + f'</{tag}>'
        looks = [f'<dxf><font><b/><color rgb="FF{ink}"/></font><fill><patternFill patternType="solid"><fgColor rgb="FF{paper}"/><bgColor rgb="FF{paper}"/></patternFill></fill></dxf>'
                 for ink, paper in LOOKS.values()]
        return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                + wrap('numFmts', [f'<numFmt numFmtId="{k}" formatCode="{escape(v)}"/>' for k, v in CODES.items()]) + wrap('fonts', self.fonts) + wrap('fills', self.fills)
                + wrap('borders', ['<border><left/><right/><top/><bottom/><diagonal/></border>',
                                   '<border>' + ''.join(map(side, ('left', 'right', 'top', 'bottom'))) + '<diagonal/></border>'])
                + '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>' + wrap('cellXfs', self.xfs)
                + '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>' + wrap('dxfs', looks) + '</styleSheet>')


def _sheet_xml(tab, styles, values, accent, long, wide, number, has_drawing):
    out = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
           'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
           f'<sheetPr><tabColor rgb="FF{"D98E32" if tab.filled else accent}"/><pageSetUpPr fitToPage="1"/></sheetPr>'
           f'<sheetViews><sheetView showGridLines="0" workbookViewId="0"' + (' tabSelected="1"' if number == 0 else '') + '>']
    if tab.freeze:
        out.append(f'<pane ySplit="{tab.freeze - 1}" topLeftCell="A{tab.freeze}" activePane="bottomLeft" state="frozen"/><selection pane="bottomLeft" activeCell="A{tab.freeze}" sqref="A{tab.freeze}"/>')
    out.append('</sheetView></sheetViews><sheetFormatPr defaultRowHeight="18" customHeight="1"/><cols>'
               + ''.join(f'<col min="{i + 1}" max="{i + 1}" width="{w}" customWidth="1"/>' for i, w in enumerate(tab.widths)) + '</cols><sheetData>')
    rows = {}
    for (r, c), cell in tab.cells.items():
        rows.setdefault(r, []).append((c, cell))
    for r in sorted(rows):
        out.append(f'<row r="{r}" ht="{tab.heights.get(r, 18)}" customHeight="1">')
        for c, (value, formula, style) in sorted(rows[r], key=lambda x: x[0]):
            ref, s = f'{col_name(c)}{r}', styles.get(style)
            if formula:
                saved = values.get(ref)
                kind = ' t="str"' if isinstance(saved, str) else ' t="b"' if isinstance(saved, bool) else ''
                shown = '' if saved is None else '<v>' + escape(str(int(saved)) if isinstance(saved, bool) else f'{saved:.12g}' if isinstance(saved, float) else str(saved)) + '</v>'
                out.append(f'<c r="{ref}" s="{s}"{kind}><f>{escape(formula.lstrip("="))}</f>{shown}</c>')
            elif isinstance(value, bool):
                out.append(f'<c r="{ref}" s="{s}" t="b"><v>{int(value)}</v></c>')
            elif isinstance(value, (int, float)):
                out.append(f'<c r="{ref}" s="{s}"><v>{value:.12g}</v></c>')
            elif value:
                out.append(f'<c r="{ref}" s="{s}" t="inlineStr"><is><t xml:space="preserve">{escape(str(value))}</t></is></c>')
            else:
                out.append(f'<c r="{ref}" s="{s}"/>')
        out.append('</row>')
    out.append('</sheetData>')
    if tab.merges:
        out.append(f'<mergeCells count="{len(tab.merges)}">' + ''.join(f'<mergeCell ref="{m}"/>' for m in tab.merges) + '</mergeCells>')
    for n, (area, condition, look) in enumerate(tab.rules, 1):
        out.append(f'<conditionalFormatting sqref="{area}"><cfRule type="expression" dxfId="{list(LOOKS).index(look)}" priority="{n}"><formula>{escape(condition)}</formula></cfRule></conditionalFormatting>')
    if tab.menus:
        out.append(f'<dataValidations count="{len(tab.menus)}">' + ''.join(
            f'<dataValidation type="list" allowBlank="1" showErrorMessage="1" errorStyle="warning" sqref="{area}"><formula1>{escape(chr(34) + ",".join(words) + chr(34))}</formula1></dataValidation>'
            for area, words in tab.menus) + '</dataValidations>')
    out.append('<printOptions horizontalCentered="1"/><pageMargins left="0.4" right="0.4" top="0.5" bottom="0.6" header="0.3" footer="0.3"/>'
               f'<pageSetup paperSize="9" orientation="{"landscape" if wide else "portrait"}" fitToWidth="1" fitToHeight="{0 if long else 1}"/>'
               '<headerFooter><oddFooter>&amp;L&amp;8Free sheet from Chilli Gavva, for personal use&amp;R&amp;8Page &amp;P of &amp;N</oddFooter></headerFooter>')
    if has_drawing:
        out.append('<drawing r:id="rIdChart"/>')
    return ''.join(out) + '</worksheet>'


def is_wide(sheet):
    if sheet['wide'] is not None:
        return sheet['wide']
    tab = Layout(sheet, False)
    height = sum(tab.heights.get(r, 18) for r in range(1, tab.last_row + 1))
    return sum(tab.widths) * 5.6 > height * 0.95


def layouts(sheet):
    return [(sheet['tab'], Layout(sheet, False)), ('Ejemplo' if sheet.get('lang') == 'es' else 'Example', Layout(sheet, True))]


def write(sheet, target, today=dt.date(2027, 1, 20)):
    """Write the .xlsx. Every formula's own result is stored too, so that a phone preview shows numbers."""
    import free_sheets_calc
    tabs, wide = layouts(sheet), is_wide(sheet)
    first = io.BytesIO()
    _pack(sheet, tabs, first, {}, wide)
    book = free_sheets_calc.Calc(first, today)
    results, problems = book.calculate()
    if problems:
        raise ValueError(sheet['slug'] + ': ' + '; '.join(problems[:3]))
    values = {}
    for (name, ref), value in results.items():
        if 'TODAY(' not in book.cells[name, ref]['formula']:
            values.setdefault(name, {})[ref] = value
    _pack(sheet, tabs, target, values, wide)


def _pack(sheet, tabs, target, values, wide):
    styles, accent = Styles(), GROUPS[sheet['group']][1]
    main = 'application/vnd.openxmlformats-officedocument.'
    head = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    files, extra, number = {}, '', 0
    for i, (name, tab) in enumerate(tabs):
        files[f'xl/worksheets/sheet{i + 1}.xml'] = _sheet_xml(tab, styles, values.get(name, {}), accent, sheet['long'], wide, i, bool(tab.charts))
        if sheet.get('lang') == 'es':
            files[f'xl/worksheets/sheet{i + 1}.xml'] = files[f'xl/worksheets/sheet{i + 1}.xml'].replace(
                'Free sheet from Chilli Gavva, for personal use', 'Hoja gratis de Chilli Gavva, para uso personal').replace('Page &amp;P of', 'Página &amp;P de')
        if tab.charts:
            import sheet_polish as look
            anchors, links = [], []
            for block, row, left, to in tab.charts:
                number += 1
                place = lambda f: f"'{name}'!" + tab.resolve(f, row, 1, None)
                chart = dict(title=block['title'], categories=place(block['categories']), series=[(n, place(f)) for n, f in block['series']], bars=block['bars'],
                             col=left, row=row - 1, to_col=to, to_row=row - 1 + block['rows'])
                files[f'xl/charts/chart{number}.xml'] = head + look._chart_xml(chart, '#' + accent)
                anchors.append(look._anchor(chart, len(anchors) + 1))
                links.append((f'rId{len(anchors)}', 'chart', f'../charts/chart{number}.xml'))
                extra += f'<Override PartName="/xl/charts/chart{number}.xml" ContentType="{main}drawingml.chart+xml"/>'
            files[f'xl/drawings/drawing{i + 1}.xml'] = (head + '<xdr:wsDr xmlns:xdr="http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing" '
                                                        'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" '
                                                        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">' + ''.join(anchors) + '</xdr:wsDr>')
            files[f'xl/drawings/_rels/drawing{i + 1}.xml.rels'] = head + look._relationships(links)
            files[f'xl/worksheets/_rels/sheet{i + 1}.xml.rels'] = head + look._relationships([('rIdChart', 'drawing', f'../drawings/drawing{i + 1}.xml')])
            extra += f'<Override PartName="/xl/drawings/drawing{i + 1}.xml" ContentType="{main}drawing+xml"/>'
    rel = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
    package = 'http://schemas.openxmlformats.org/package/2006/'
    files['xl/styles.xml'] = styles.xml()
    areas = ''.join(f"<definedName name=\"_xlnm.Print_Area\" localSheetId=\"{i}\">'{escape(n)}'!$A$1:${col_name(len(t.widths) - 1)}${t.last_row}</definedName>" for i, (n, t) in enumerate(tabs))
    files['xl/workbook.xml'] = (head + f'<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="{rel}"><sheets>'
                                + ''.join(f'<sheet name="{escape(n)}" sheetId="{i + 1}" r:id="rId{i + 1}"/>' for i, (n, _t) in enumerate(tabs))
                                + f'</sheets><definedNames>{areas}</definedNames><calcPr calcId="191029" fullCalcOnLoad="1"/></workbook>')
    files['xl/_rels/workbook.xml.rels'] = (head + f'<Relationships xmlns="{package}relationships">'
                                           + ''.join(f'<Relationship Id="rId{i + 1}" Type="{rel}/worksheet" Target="worksheets/sheet{i + 1}.xml"/>' for i in range(len(tabs)))
                                           + f'<Relationship Id="rId{len(tabs) + 1}" Type="{rel}/styles" Target="styles.xml"/></Relationships>')
    files['_rels/.rels'] = (head + f'<Relationships xmlns="{package}relationships"><Relationship Id="rId1" Type="{rel}/officeDocument" Target="xl/workbook.xml"/>'
                            f'<Relationship Id="rId2" Type="{package}relationships/metadata/core-properties" Target="docProps/core.xml"/></Relationships>')
    files['docProps/core.xml'] = (head + f'<cp:coreProperties xmlns:cp="{package}metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/">'
                                  f'<dc:title>{escape(sheet["title"])}</dc:title><dc:creator>Chilli Gavva</dc:creator></cp:coreProperties>')
    files['[Content_Types].xml'] = (head + f'<Types xmlns="{package}content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                                    f'<Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="{main}spreadsheetml.sheet.main+xml"/>'
                                    f'<Override PartName="/xl/styles.xml" ContentType="{main}spreadsheetml.styles+xml"/><Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
                                    + ''.join(f'<Override PartName="/xl/worksheets/sheet{i + 1}.xml" ContentType="{main}spreadsheetml.worksheet+xml"/>' for i in range(len(tabs))) + extra + '</Types>')
    order = ['[Content_Types].xml'] + sorted(n for n in files if n != '[Content_Types].xml')
    with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as z:
        for name in order:
            info = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))
            info.compress_type, info.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
            z.writestr(info, files[name])


# ---- facts and checks ---------------------------------------------------------------------------------------------
def load():
    """All sheets, in the order of the files."""
    if not SHEETS:
        import importlib
        for part in ('money', 'work', 'office', 'school', 'home', 'events', 'next'):
            try:
                importlib.import_module('free_sheets_' + part)
            except ModuleNotFoundError as exc:
                if exc.name != 'free_sheets_' + part:
                    raise
    return SHEETS


def get(slug):
    return next(s for s in load() if s['slug'] == slug)


def sample_rows(sheet, name=None):
    """The example rows of a table as dictionaries of Python values (typed columns only)."""
    for block in sheet['blocks']:
        if block['type'] == 'table' and (name is None or block['name'] == name):
            typed = [c for c in block['columns'] if not c['f'] and c['fix'] is None]
            fixed = [c for c in block['columns'] if c['fix'] is not None]
            rows = []
            for n in range(max(len(block['sample']), max((len(c['fix']) for c in fixed), default=0))):
                row = {c['name']: real(c['fix'][n], c['kind']) if n < len(c['fix']) else None for c in fixed}
                given = block['sample'][n] if n < len(block['sample']) else ()
                row.update({c['name']: real(given[i], c['kind']) if i < len(given) else None for i, c in enumerate(typed)})
                rows.append(row)
            return rows
    raise KeyError(name)


def sample_fields(sheet):
    return {f[0]: real(f[2], f[1]) for b in sheet['blocks'] if b['type'] == 'fields' for f in b['fields'] if not (isinstance(f[2], str) and f[2].startswith('='))}


def facts(sheet):
    """Counted from the finished layout: tabs, rows to fill, formulas, menus, charts."""
    tab = Layout(sheet, False)
    main = next(b for b in sheet['blocks'] if b['type'] == 'table' and not b['right'])
    return dict(tabs=2, rows=main['rows'], formulas=sum(1 for c in tab.cells.values() if c[1]), menus=len(tab.menus), charts=len(tab.charts), rules=len(tab.rules))


def shown_formula(sheet, name):
    """The real formula of a key number, total or column (its first row), from the Example tab: (cell, formula)."""
    tab = Layout(sheet, True)
    if name in tab.names:
        ref = tab.names[name].replace('$', '')
    else:
        letter, spot = tab._column(name, None)
        ref = f'{letter}{spot["top"]}'
    letters = re.match(r'[A-Z]+', ref)[0]
    column = 0
    for ch in letters:
        column = column * 26 + ord(ch) - 64
    return ref, tab.cells[int(ref[len(letters):]), column - 1][1]
