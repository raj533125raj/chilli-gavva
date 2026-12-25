"""Short answers: /spreadsheet-help/<name>/, eight topic pages and the start page (job V2, path E).

One answer = two sentences that solve it, the formula to copy, a small real table, a sample file, the usual error and where Excel,
LibreOffice and Google Sheets differ. The texts are in answer_dates/sums/lookup/lists/more.py. In a table a formula column has
('Name', kind, '=B{r}*2') and its rows hold the result that WE expect, worked out by hand; free_sheets_calc must reach the same.
A single cell with a formula is ('=SUM(B2:B4)', expected, kind). Cells start in A1, the page and the file show the same cells.
"""
import datetime as dt
import html
import io
import re
import zipfile

import template_plan as plan

MAIN, TODAY = 'spreadsheet-help', dt.date(2027, 1, 20)
TOPICS = (('dates', 'Dates and times', 'Dates and Times in Excel and Google Sheets', 'Ages, days between two dates, working hours and months: a date is only a number, and these answers show how to count with it.'),
          ('sums', 'Adding up and counting', 'Add Up, Count and Average in Excel', 'Totals by month or by group, percentages, ranks and counts: which formula to take and how to fill it in.'),
          ('lookup', 'Looking things up', 'Lookup Formulas in Excel, Explained Simply', 'Find a price, a grade or the last entry in a list, and get rid of the error when nothing is found.'),
          ('lists', 'Lists and tables', 'Lists in Excel: Sort, Filter, Drop-Downs', 'Drop-down menus, duplicates, sorting without damage, colours and locked cells for lists that others use too.'),
          ('printing', 'Printing', 'Print Excel Sheets Well: Five Short Answers', 'One readable page, the header on every page, lines and page numbers: the settings that matter before you print.'),
          ('charts', 'Charts', 'Simple Charts in Excel, Step by Step', 'A bar chart, a pie chart and a line for the average, each from a small table that you can copy.'),
          ('text', 'Words and names', 'Work With Text in Excel: Names, Spaces, Zeros', 'Join and split names, clean up spaces, and turn text into numbers and back.'),
          ('errors', 'Error messages', 'Excel Error Messages and How to Fix Them', 'What the sign in the cell means, where it comes from, and the shortest way to a sheet without it.'))
COLORS = dict(zip((t[0] for t in TOPICS), ('1B6272', '175749', '2A4379', '59397C', '6B4A1E', '8A3A26', '2F5D3A', '7A2E3A')))
SHOP = {'dates': 'planners-2027', 'sums': 'budget', 'lookup': 'small-business', 'lists': 'small-business', 'printing': 'budget', 'charts': 'budget', 'text': 'small-business', 'errors': 'budget'}
WORDS = {'dates': ('planner', 'job'), 'sums': ('budget', 'expense'), 'lookup': ('inventory', 'order'), 'lists': ('inventory', 'small business'), 'printing': ('budget', 'planner'),
         'charts': ('budget', 'expense'), 'text': ('client', 'invoice'), 'errors': ('budget', 'expense')}
# Phrases with strong pages in front of them (docs/V2-PHRASES.md): they go online last.
HARD = set('''age days-between-dates hours-worked working-days week-number percentage percentage-increase running-total sumif-two-conditions weighted-average
count-cells-with-text count-blank-cells count-unique vlookup vlookup-another-sheet index-match xlookup-or-vlookup drop-down-list dependent-drop-down highlight-duplicates
sort-by-date row-colours lock-cells freeze-rows rows-to-columns print-gridlines bar-chart combine-names split-names uppercase text-to-number value-error ref-error
name-error spill-error'''.split())
NEW_FUNCTIONS = re.compile(r'(?<![A-Z.])(XLOOKUP|IFNA|ISOWEEKNUM|DAYS|TEXTJOIN|CONCAT|MAXIFS|MINIFS|IFS)\(')
COPY = '''document.querySelectorAll("[data-copy]").forEach(function(b){b.hidden=!navigator.clipboard;b.addEventListener("click",function(){navigator.clipboard.writeText(b.getAttribute("data-copy")).then(function(){b.textContent="Copied";setTimeout(function(){b.textContent="Copy"},1500)})})})'''
ANSWERS = []


def A(slug, topic, title, first, second, copy, cols, rows, steps, error, differ, right=None, tab2=None, say='', files='', words=(), sheet='', rules=(), menus=(), names=None, chart=None, tweak='', hide=(), phrase=''):
    """copy = cells whose formulas are shown to copy: 'D2' or 'D2 E2'. say = one sentence on the formula. sheet = a free sheet that already does this."""
    ANSWERS.append(dict(slug=slug, topic=topic, title=title, first=first, second=second, copy=copy.split(), cols=cols, rows=rows, right=right, tab2=tab2, steps=steps, error=error,
                        differ=differ, say=say, words=words, sheet=sheet, rules=rules, menus=menus, names=names or {}, chart=chart, tweak=tweak, easy=slug not in HARD, hide=hide))
    if phrase:
        ANSWERS[-1]['phrase'] = phrase


def load():
    if not ANSWERS:
        import answer_dates  # noqa: F401
        import answer_sums  # noqa: F401
        import answer_lookup  # noqa: F401
        import answer_lists  # noqa: F401
        import answer_more  # noqa: F401
        import answer_next  # noqa: F401
        order = [t[0] for t in TOPICS]                       # a mixed line: one answer of each topic after the other
        turn = {}
        for a in ANSWERS:
            turn[a['slug']] = sum(b['topic'] == a['topic'] for b in ANSWERS[:ANSWERS.index(a)])
        ANSWERS.sort(key=lambda a: (turn[a['slug']], order.index(a['topic'])))
    return ANSWERS


def get(slug):
    return next(a for a in load() if a['slug'] == slug)


# ---- cells ----------------------------------------------------------------------------------------------------------------
def letter(n):
    from free_sheets import col_name
    return col_name(n)


def _block(cols, rows, left):
    out = {(1, left + i): (c[0], None, 'head', None) for i, c in enumerate(cols)}
    for n, row in enumerate(rows):
        r = n + 2
        for i, (col, value) in enumerate(zip(cols, row)):
            if isinstance(value, tuple):
                formula, expected, kind = value
                out[r, left + i] = (None, formula, kind, expected) if str(formula).startswith('=') else (formula, None, kind, None)
            elif len(col) > 2 and value is not None:
                out[r, left + i] = (None, col[2].replace('{r}', str(r)).replace('{p}', str(r - 1)), col[1], value)
            else:
                out[r, left + i] = (value, None, col[1], None)
    return out


def cells(answer):
    """{tab: {(row, column): (value, formula, kind, the result we expect)}}, the first tab is the one on the page."""
    out = _block(answer['cols'], answer['rows'], 0)
    if answer['right']:
        out.update(_block(answer['right'][0], answer['right'][1], len(answer['cols']) + 1))
    tabs = {'Answer': out}
    for name, cols, rows in answer['tab2'] if isinstance(answer['tab2'], list) else [answer['tab2']] if answer['tab2'] else []:
        tabs[name] = _block(cols, rows, 0)
    return tabs


def stored(value, kind):
    if value is None or value == '':
        return None
    if isinstance(value, str) and kind == 'd' and re.fullmatch(r'\d{4}-\d\d-\d\d', value):
        return (dt.date.fromisoformat(value) - dt.date(1899, 12, 30)).days
    if isinstance(value, str) and kind == 'h' and re.fullmatch(r'\d\d?:\d\d', value):
        h, m = value.split(':')
        return (int(h) * 60 + int(m)) / 1440
    return value


def shown(value, kind):
    """What a visitor reads in the cell."""
    if value is None:
        return ''
    if isinstance(value, bool):
        return str(value).upper()
    if isinstance(value, str):
        return value
    if kind == 'd':
        day = dt.date(1899, 12, 30) + dt.timedelta(days=int(value))
        return f'{day.day} {day:%b %Y}'
    if kind == 'h':
        minutes = round(value * 1440)
        return f'{minutes // 60 % 24:02d}:{minutes % 60:02d}'
    if kind == 'p':
        return f'{value:.1%}'
    return f'{value:,.2f}' if kind == 'm' else f'{round(value, 4):,.10g}'


STYLE = {'t': 'text', 'n': 'gen', 'm': 'money', 'p': 'pct1', 'd': 'date', 'h': 'time', 'head': 'text'}


class Tab:
    """What free_sheets needs to write one tab."""
    freeze, filled = None, False

    def __init__(self, table, answer, main, spread):
        from free_sheets import INK, FORMATS
        self.cells, self.merges, self.heights, self.menus, self.rules, self.charts = {}, [], {}, [], [], []
        color, wide = COLORS[answer['topic']], {}
        for (r, c), (value, formula, kind, expected) in table.items():
            head = kind == 'head'
            style = (FORMATS[STYLE[kind]], 11, head, False, 'FFFFFF' if head else INK, color if head else 'FFF6DC' if formula else None, True,
                     'left' if kind in ('t', 'head') else 'right', 'center', '\n' in str(value or '') + str(expected or ''))
            self.cells[r, c] = (stored(value, kind), wide_columns(formula) if formula and spread else formula and NEW_FUNCTIONS.sub(r'_xlfn.\1(', formula), style)
            if '\n' in str(value or '') + str(expected or ''):
                self.heights[r] = 36
            wide[c] = max(wide.get(c, 0), *(len(p) for p in str(expected if formula else shown(stored(value, kind), kind)).split('\n')), len(str(value)) + 1 if head else 0)
        self.last_row = max(r for r, _c in table)
        self.widths = [max(9, min(44, wide.get(c, 1) + 4)) if c in wide else 4 for c in range(max(c for _r, c in table) + 1)]
        if main:
            self.rules, self.menus = list(answer['rules']), [m for m in answer['menus'] if not isinstance(m[1], str)]
            if answer['chart']:
                chart = answer['chart']
                bare = lambda area: area.split('!')[-1]            # free_sheets puts the name of the tab in front
                self.charts = [(dict(title=chart['title'], categories=bare(chart['categories']), series=[(n, bare(f)) for n, f in chart['series']], bars=chart['kind'] == 'bar', rows=16), self.last_row + 2, 0, max(6, len(self.widths)))]

    @staticmethod
    def resolve(formula, *_rest):
        return formula


def wide_columns(formula):
    """B:B -> B1:B60 for our own calculator, which works with cells."""
    return re.sub(r'(?<![A-Z0-9:])([A-Z]):([A-Z])(?![A-Z0-9(])', r'\g<1>1:\g<2>60', formula)


def _write(answer, target, values, spread):
    import free_sheets as fs
    tabs = [(name, Tab(table, answer, n == 0, spread)) for n, (name, table) in enumerate(cells(answer).items())]
    raw = io.BytesIO()
    fs._pack(dict(group='money', title=answer['title'], long=False), tabs, raw, values, False)
    with zipfile.ZipFile(raw) as z:
        files = {n: z.read(n).decode() for n in z.namelist()}
    main = 'xl/worksheets/sheet1.xml'
    for name in [n for n in files if n.startswith('xl/worksheets/sheet')]:
        files[name] = re.sub(r' t="str"(><f>[^<]*</f><v>#[A-Z0-9/]+[!?]?</v>)', r' t="e"\1', files[name]).replace('Free sheet from', 'Sample file from')
        files[name] = files[name].replace('showGridLines="0"', 'showGridLines="1"').replace('horizontalCentered="1"', '')
    extra = ''.join(f"<definedName name=\"{k}\">'Answer'!{v}</definedName>" for k, v in answer['names'].items())
    if extra:
        files['xl/workbook.xml'] = files['xl/workbook.xml'].replace('</definedNames>', extra + '</definedNames>')
    typed = [m for m in answer['menus'] if isinstance(m[1], str)]
    if typed:
        rows = ''.join(f'<dataValidation type="list" allowBlank="1" sqref="{area}"><formula1>{html.escape(f)}</formula1></dataValidation>' for area, f in typed)
        if '<dataValidations' in files[main]:
            files[main] = re.sub(r'<dataValidations count="\d+">(.*?)</dataValidations>', lambda m: f'<dataValidations count="{m[1].count("<dataValidation ") + len(typed)}">{m[1]}{rows}</dataValidations>', files[main])
        else:
            files[main] = files[main].replace('<printOptions', f'<dataValidations count="{len(typed)}">{rows}</dataValidations><printOptions', 1)
    if answer['tweak']:
        TWEAKS[answer['tweak']](files, main)
    with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as z:
        for name in files:
            info = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))
            info.compress_type, info.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
            z.writestr(info, files[name])


# ---- sample files that show a setting -----------------------------------------------------------------------------------------
def _titles(files, main):
    files['xl/workbook.xml'] = files['xl/workbook.xml'].replace('</definedNames>', "<definedName name=\"_xlnm.Print_Titles\" localSheetId=\"0\">'Answer'!$1:$1</definedName></definedNames>")


def _gridlines(files, main):
    files[main] = files[main].replace('<printOptions ', '<printOptions gridLines="1" ').replace('<printOptions/>', '<printOptions gridLines="1"/>')


def _freeze(files, main):
    files[main] = re.sub(r'(<sheetView [^>]*>)', r'\1<pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/><selection pane="bottomLeft" activeCell="A2" sqref="A2"/>', files[main], count=1)


def _filter(files, main):
    last = max(int(n) for n in re.findall(r'<row r="(\d+)"', files[main]))
    files[main] = files[main].replace('</sheetData>', f'</sheetData><autoFilter ref="A1:C{last}"/>', 1)
    files['xl/workbook.xml'] = files['xl/workbook.xml'].replace('<definedNames>', f"<definedNames><definedName name=\"_xlnm._FilterDatabase\" localSheetId=\"0\" hidden=\"1\">'Answer'!$A$1:$C${last}</definedName>")


def _protect(files, main):
    """Columns A to C stay open, everything else is locked; there is no password."""
    styles = files['xl/styles.xml']
    head, inside, tail = re.search(r'(.*<cellXfs count=")(\d+".*?)(</cellXfs>.*)', styles, re.S).groups()
    count, rows = inside.split('">', 1)
    xfs = re.findall(r'<xf .*?(?:</xf>|/>)', re.sub(r'(<alignment[^>]*)/>', r'\1></alignment>', rows), re.S)
    used = {}
    def open_cell(m):
        old = int(m[2])
        if old not in used:
            used[old] = len(xfs)
            xfs.append(xfs[old].replace('<xf ', '<xf applyProtection="1" ', 1).replace('</xf>', '<protection locked="0"/></xf>'))
        return f'{m[1]}{used[old]}"'
    files[main] = re.sub(r'(<c r="[ABC](?!1")\d+" s=")(\d+)"', open_cell, files[main])
    files['xl/styles.xml'] = f'{head}{len(xfs)}">' + ''.join(xfs) + tail
    files[main] = files[main].replace('</sheetData>', '</sheetData><sheetProtection sheet="1" objects="1" scenarios="1"/>', 1)


def _pie(files, main):
    """The bar chart of the engine, changed into a pie with percent labels."""
    name = next(n for n in files if n.startswith('xl/charts/chart'))
    raw = files[name]
    serie = re.search(r'<c:ser>.*?</c:ser>', raw, re.S)[0]
    serie = re.sub(r'<c:spPr>.*?</c:spPr>|<c:invertIfNegative[^>]*/>|<c:dLbls>.*?</c:dLbls>|<c:marker>.*?</c:marker>|<c:smooth[^>]*/>|<c:gapWidth[^>]*/>', '', serie, flags=re.S)
    labels = '<c:dLbls><c:showLegendKey val="0"/><c:showVal val="0"/><c:showCatName val="1"/><c:showSerName val="0"/><c:showPercent val="1"/><c:showBubbleSize val="0"/></c:dLbls>'
    serie = serie.replace('<c:cat>', labels + '<c:cat>', 1)
    files[name] = re.sub(r'<c:barChart>.*?</c:barChart>', lambda _m: '<c:pieChart><c:varyColors val="1"/>' + serie + '<c:firstSliceAng val="0"/></c:pieChart>', raw, flags=re.S)
    files[name] = re.sub(r'<c:(catAx|valAx)>.*?</c:\1>', '', files[name], flags=re.S)


def _center(files, main):
    files[main] = files[main].replace('<printOptions ', '<printOptions horizontalCentered="1" ').replace('<printOptions/>', '<printOptions horizontalCentered="1"/>')


def _stacked(files, main):
    name = next(n for n in files if n.startswith('xl/charts/chart'))
    files[name] = files[name].replace('<c:grouping val="clustered"/>', '<c:grouping val="stacked"/>').replace('<c:gapWidth val="60"/>', '<c:gapWidth val="60"/><c:overlap val="100"/>')


def _histogram(files, main):
    name = next(n for n in files if n.startswith('xl/charts/chart'))
    files[name] = files[name].replace('<c:gapWidth val="60"/>', '<c:gapWidth val="4"/>')


def _line(files, main):
    """The columns of the engine, changed into lines with a dot at every value."""
    name = next(n for n in files if n.startswith('xl/charts/chart'))
    raw = re.sub(r'<c:spPr><a:solidFill>(<a:srgbClr [^>]*/>)</a:solidFill></c:spPr><c:invertIfNegative val="0"/>',
                 r'<c:spPr><a:ln w="28575"><a:solidFill>\1</a:solidFill></a:ln></c:spPr><c:marker><c:symbol val="circle"/><c:size val="6"/></c:marker>', files[name])
    raw = raw.replace('</c:val></c:ser>', '</c:val><c:smooth val="0"/></c:ser>').replace('<c:gapWidth val="60"/>', '<c:marker val="1"/>')
    files[name] = raw.replace('<c:barDir val="col"/><c:grouping val="clustered"/>', '<c:grouping val="standard"/>').replace('c:barChart>', 'c:lineChart>')


TWEAKS = {'center': _center, 'line': _line, 'stacked': _stacked, 'histogram': _histogram, 'titles': _titles, 'gridlines': _gridlines, 'freeze': _freeze, 'filter': _filter, 'protect': _protect, 'pie': _pie}


# ---- the second calculator -------------------------------------------------------------------------------------------------
def results(answer):
    """{(tab, 'C2'): value or '#N/A'} of every formula, from free_sheets_calc. An unknown function raises."""
    import free_sheets_calc as calc
    raw = io.BytesIO()
    _write(answer, raw, {}, True)
    book, out = calc.Calc(raw, TODAY), {}
    for (tab, ref), data in book.cells.items():
        if not data['formula']:
            continue
        try:
            value = book.cell(tab, ref)
        except calc.sc.Unsupported:
            raise
        except ZeroDivisionError:
            value = '#DIV/0!'
        except calc.FormulaError as exc:
            value = str(exc).split()[0]
        out[tab, ref] = 0.0 if value is None else value
    return out


def problems(answer):
    """Every cell where the calculator does not reach the result that we worked out by hand."""
    found, out = results(answer), []
    for tab, table in cells(answer).items():
        for (r, c), (_v, formula, kind, expected) in table.items():
            if formula:
                got = shown(found[tab, letter(c) + str(r)], kind)
                want = shown(stored(expected, kind), kind) if kind in ('d', 'h') else str(expected)
                if got != want:
                    out.append(f"{answer['slug']} {tab}!{letter(c)}{r} {formula}: {got!r}, expected {want!r}")
    return out


def write_sample(answer, target):
    values = {}
    for (tab, ref), value in results(answer).items():
        if 'TODAY(' not in cells(answer)[tab][_at(ref)][1]:
            values.setdefault(tab, {})[ref] = value
    _write(answer, target, values, False)


def _at(ref):
    m = re.fullmatch(r'([A-Z])(\d+)', ref)
    return int(m[2]), ord(m[1]) - 65


# ---- pages ------------------------------------------------------------------------------------------------------------------
def _table_html(answer, table, name=''):
    import site_extras as sx
    last_r, last_c = max(r for r, _c in table), max(c for _r, c in table)
    wide = 24 + 11 * (last_c + 1)      # about the width in pixels on a phone
    longest = [0] * (last_c + 1)
    out = '<div class="result scroll grid"><table><tr><th></th>' + ''.join(f'<th scope="col">{letter(c)}</th>' for c in range(last_c + 1)) + '</tr>'
    for r in range(1, last_r + 1):
        out += f'<tr><th scope="row">{r}</th>'
        for c in range(last_c + 1):
            value, formula, kind, expected = table.get((r, c), (None, None, 't', None))
            text = shown(stored(expected, kind), kind) if formula else shown(stored(value, kind), kind)
            look = ' class="' + ' '.join(x for x in ('f' if formula else '', 'n' if kind in 'nmpdh' else '') if x) + '"' if formula or kind in 'nmpdh' else ''
            tag = 'b' if kind == 'head' else ''
            longest[c] = max([longest[c]] + [len(x) for x in (text.split() if tag else text.split('\n'))])
            text = sx.e(text).replace('\n', '<br>')
            out += f'<td{look}>' + (f'<b>{text}</b>' if tag else text) + '</td>'
        out += '</tr>'
    return (f'<p><b>Tab “{sx.e(name)}”</b></p>' if name else '') + out + '</table></div>' + (
        '<p class="slide">Is the table cut off? Slide it to the left.</p>' if wide + 7 * sum(longest) > 296 else '')


def _svg_two(chart):
    """Two series, as lines or as two parts of one column; data = [(name, first, second)]."""
    import site_extras as sx
    rows, colors, step = chart['data'], ('#175749', '#d98e32'), 500 / len(chart['data'])
    top = max(a + b for _n, a, b in rows) if chart['kind'] == 'stacked' else max(max(a, b) for _n, a, b in rows)
    middle, high = lambda i: 50 + i * step + step / 2, lambda v: 190 * v / top
    body = ''.join(f'<text x="{middle(i):.1f}" y="262" text-anchor="middle">{sx.e(r[0])}</text>' for i, r in enumerate(rows)) + '<path d="M50 240H550" stroke="#5b6864"/>'
    for n, (name, _area) in enumerate(chart['series']):
        body += f'<rect x="{60 + n * 200}" y="4" width="16" height="16" fill="{colors[n]}"/><text x="{84 + n * 200}" y="18">{sx.e(name)}</text>'
        if chart['kind'] == 'line':
            spots = [(middle(i), 240 - high(r[n + 1])) for i, r in enumerate(rows)]
            body += f'<path d="M' + 'L'.join(f'{x:.1f} {y:.1f}' for x, y in spots) + f'" fill="none" stroke="{colors[n]}" stroke-width="4"/>' + ''.join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{colors[n]}"/>' for x, y in spots)
        else:
            for i, r in enumerate(rows):
                y = 240 - high(sum(r[1:n + 2]))
                body += (f'<rect x="{middle(i) - step * .3:.1f}" y="{y:.1f}" width="{step * .6:.1f}" height="{high(r[n + 1]):.1f}" fill="{colors[n]}"/>'
                         f'<text x="{middle(i):.1f}" y="{y + high(r[n + 1]) / 2 + 7:.1f}" text-anchor="middle" fill="{("#fff", "#1d2b2a")[n]}">{r[n + 1]:g}</text>')
    return body


def _svg(chart):
    """The same chart as in the sample file, drawn from the same numbers."""
    import math
    import site_extras as sx
    rows, top = chart['data'], max(r[1] for r in chart['data'])
    if chart['kind'] == 'pie':
        total, at, parts, texts = sum(v for _n, v in rows), -math.pi / 2, '', ''
        for (name, v), color in zip(rows, ('#175749', '#c4472b', '#d9a441', '#5a7fa8')):
            end = at + 2 * math.pi * v / total
            p = [(170 + 120 * f(a), 140 + 120 * g(a)) for a in (at, end) for f, g in ((math.cos, math.sin),)]
            parts += f'<path d="M170 140L{p[0][0]:.1f} {p[0][1]:.1f}A120 120 0 {int(end - at > math.pi)} 1 {p[1][0]:.1f} {p[1][1]:.1f}Z" fill="{color}" stroke="#fff" stroke-width="2"/>'
            n = texts.count('<rect')
            texts += f'<rect x="330" y="{62 + n * 40}" width="18" height="18" fill="{color}"/><text x="358" y="{77 + n * 40}">{sx.e(name)}, {v / total:.0%}</text>'
            at = end
        body = parts + texts
    elif chart['kind'] in ('line', 'stacked'):
        body = _svg_two(chart)
    else:
        step = 500 / len(rows)
        body = ''.join(f'<rect x="{50 + i * step + step * .16:.1f}" y="{240 - 190 * v / top:.1f}" width="{step * .68:.1f}" height="{190 * v / top:.1f}" fill="#175749"/>'
                       f'<text x="{50 + i * step + step / 2:.1f}" y="{232 - 190 * v / top:.1f}" text-anchor="middle">{v:g}</text>'
                       f'<text x="{50 + i * step + step / 2:.1f}" y="262" text-anchor="middle">{sx.e(n)}</text>' for i, (n, v) in enumerate(rows)) + '<path d="M50 240H550" stroke="#5b6864"/>'
        if chart.get('line'):
            y = 240 - 190 * chart['line'] / top
            body += f'<path d="M50 {y:.1f}H550" stroke="#c4472b" stroke-width="4"/><text x="50" y="20" fill="#a03820">Red line: average {chart["line"]:g}</text>'
    return f'<svg viewBox="0 0 580 280" role="img" aria-label="{sx.e(chart["title"])}" style="width:100%;max-width:580px;font:19px sans-serif">{body}</svg>'


def _title(answer):
    from template_pages import titled
    name = answer['title']
    return titled(name, ' in Excel and Google Sheets', ' in Excel and Sheets', ' in Excel') if 'Excel' not in name and '#' not in name else titled(name, ': Meaning and Cure') if '#' in name else name


def formulas(answer):
    table = cells(answer)['Answer']
    return [(ref, table[_at(ref)][1]) for ref in answer['copy']]


def near(ctx, answer, count=3):
    """Three other answers that are online: the same topic first, not the same three everywhere."""
    import hashlib
    from template_pages import _words
    online, mine, rows = plan.online(ctx), _words(answer['title'] + ' ' + answer['slug'].replace('-', ' ')), []
    for other in load():
        key = MAIN + '/' + other['slug']
        if other is not answer and key in online:
            score = 2 * len(mine & _words(other['title'] + ' ' + other['slug'].replace('-', ' '))) + 3 * (other['topic'] == answer['topic'])
            rows.append((-score, hashlib.sha256((answer['slug'] + key).encode()).hexdigest(), other))
    return [r[2] for r in sorted(rows, key=lambda r: r[:2])[:count]]


def fitting_sheet(ctx, answer):
    """A free sheet that already does this job, when its page is online."""
    import free_sheets
    from template_pages import _words
    online = plan.online(ctx)
    live = [s for s in free_sheets.load() if 'templates/' + s['slug'] in online]
    wish = [s for s in live if s['slug'] == answer['sheet']]
    if wish or not live:
        return wish[0] if wish else None
    mine = _words(' '.join([answer['title'], answer['first'], *answer['words']]))
    best = max(live, key=lambda s: (len(mine & _words(s['title'] + ' ' + ' '.join(s['words']))), s['slug']))
    return best if mine & _words(best['title'] + ' ' + ' '.join(best['words'])) else None


def page(ctx, answer):
    import site_extras as sx
    import template_pages as tp
    base, slug, topic = ctx['base'], answer['slug'], answer['topic']
    key = f'{MAIN}/{slug}'
    url, title = f'{base}/{key}/', _title(answer)
    sample = sx.copy_asset(ctx, f'{MAIN}/files/{slug}.xlsx', f'{key}/{slug}.xlsx')
    share = sx.copy_asset(ctx, f'{MAIN}/{topic}.jpg', f'{MAIN}/{topic}.jpg')
    if not sample or not share:
        raise sx.PageProblem(key, 'file or picture missing')
    tables = cells(answer)
    code = ''.join(f'<p class="formula">{sx.e(f)}</p><p class="copy"><button type="button" class="second" hidden data-copy="{sx.e(f)}">Copy</button> <small>for cell {ref}</small></p>' for ref, f in formulas(answer))
    note = ' The table was counted on 20 January 2027; in your file the results follow the calendar.' if any(f and 'TODAY(' in f for t in tables.values() for _v, f, _k, _e in t.values()) else ''
    example = ('<h2>The example</h2>' + (f'<p>{sx.e(answer["say"] + note)}</p>' if answer['say'] or note else '') + ''.join(_table_html(answer, t, n if len(tables) > 1 else '') for n, t in tables.items())
               + (_svg(answer['chart']) if answer['chart'] else '')
               + f'<p class="acts"><a class="button" href="{sx.e(sample)}" download>Download this example</a></p><p><small>An Excel file with the same cells. '
               + ('Yellow cells hold a formula. ' if any(f for t in tables.values() for _v, f, _k, _e in t.values()) else '') + 'No sign-up.</small></p>')
    sign, cure = answer['error']
    body = (f'<p class="lead">{sx.e(answer["first"])} {sx.e(answer["second"])}</p>' + code + '<section class="about-tool">' + example + '<h2>Step by step</h2>' + tp._list('ol', answer['steps'])
            + f'<h2>{sx.e(sign)}</h2><p>{sx.e(cure)}</p><h2>Excel, LibreOffice, Google Sheets</h2><p>{sx.e(answer["differ"])}</p>'
            + ('<p><small>Some countries use a semicolon between the parts of a formula. If yours does, write ; instead of the comma.</small></p>' if any(',' in f for _r, f in formulas(answer)) else '') + '</section>')
    sheet = fitting_sheet(ctx, answer)
    if sheet:
        body += f'<section class="text"><h2>Already built in</h2><p>The free <a href="{sx.e(base)}/templates/{sheet["slug"]}/">{sx.e(sheet["title"])}</a> comes ready to fill in. {sx.e(sheet["page"]["line"])}</p></section>'
    others = near(ctx, answer)
    if others:
        body += '<section class="more text"><h2>More short answers</h2><ul>' + ''.join(f'<li><a href="{sx.e(base)}/{MAIN}/{o["slug"]}/">{sx.e(o["title"])}</a></li>' for o in others) + '</ul></section>'
    model = tp.pick_pack(ctx['models'], answer['words'] + WORDS[topic], SHOP[topic])
    if model:
        body += sx.product_card(model, tp.medium('answer'), slug, 'When you want a finished set')
    about = next(d for d in (answer['first'] + ' ' + answer['second'], answer['first']) if len(d) <= 155)
    work = {'@context': 'https://schema.org', '@type': 'CreativeWork', 'name': title, 'url': url, 'description': about, 'image': share, 'learningResourceType': 'How-to', 'isAccessibleForFree': True}
    name = next(t[1] for t in TOPICS if t[0] == topic)
    trail = [('Spreadsheet help', f'{base}/{MAIN}/')] + ([(name, f'{base}/{MAIN}/{topic}/')] if f'{MAIN}/{topic}' in plan.online(ctx) else []) + [(answer['title'], url)]
    sx.write_page(ctx, key, title, about, body, trail, share, (work,), script=COPY if code else '')
    ctx['items'].append(dict(kind='answer', slug=slug, title=answer['title'], line=answer['first'], topic=SHOP[topic], picture=share, link=url))
    return url


def _links(ctx, rows):
    import site_extras as sx
    return '<ul>' + ''.join(f'<li><a href="{sx.e(ctx["base"])}/{MAIN}/{a["slug"]}/">{sx.e(a["title"])}</a><br><small>{sx.e(a["first"])}</small></li>' for a in rows) + '</ul>'


def _listed(ctx, name, url, about, rows):
    return {'@context': 'https://schema.org', '@type': 'CollectionPage', 'name': name, 'url': url, 'description': about,
            'mainEntity': {'@type': 'ItemList', 'itemListElement': [{'@type': 'ListItem', 'position': n, 'name': a['title'], 'url': f"{ctx['base']}/{MAIN}/{a['slug']}/"} for n, a in enumerate(rows, 1)]}}


def topic_page(ctx, topic, rows):
    import site_extras as sx
    slug, name, title, about = topic
    base, url = ctx['base'], f"{ctx['base']}/{MAIN}/{slug}/"
    other = [t for t in TOPICS if t[0] != slug and f'{MAIN}/{t[0]}' in plan.online(ctx)]
    body = (f'<p class="lead">{sx.e(about)}</p><section class="text"><h2>Choose your question</h2>' + _links(ctx, rows) + '</section>'
            + '<p>Each answer has the formula to copy, a small table that shows it and a sample file. We check every result with a second program of our own before the page goes online.</p>'
            + ('<section class="text"><h2>Other topics</h2><p class="chips">' + ''.join(f'<a href="{sx.e(base)}/{MAIN}/{t[0]}/">{sx.e(t[1])}</a>' for t in other) + '</p></section>' if other else ''))
    return sx.write_page(ctx, f'{MAIN}/{slug}', title, about, body, [('Spreadsheet help', f'{base}/{MAIN}/'), (name, url)], sx.copy_asset(ctx, f'{MAIN}/{slug}.jpg', f'{MAIN}/{slug}.jpg'),
                         (_listed(ctx, title, url, about, rows),))


def build_pages(ctx):
    import site_extras as sx
    online = plan.online(ctx)
    rows = [a for a in load() if f'{MAIN}/{a["slug"]}' in online]
    if not rows or MAIN in ctx['skip']:
        return []
    urls, base, body = [page(ctx, a) for a in rows], ctx['base'], ''
    for topic in TOPICS:
        mine = [a for a in rows if a['topic'] == topic[0]]
        if not mine:
            continue
        own = f'{MAIN}/{topic[0]}' in online and len(mine) > 1
        if own:
            urls.append(topic_page(ctx, topic, mine))
        body += f'<section class="shelf text"><h2>' + (f'<a href="{sx.e(base)}/{MAIN}/{topic[0]}/">{sx.e(topic[1])}</a>' if own else sx.e(topic[1])) + '</h2><ul>' + ''.join(
            f'<li><a href="{sx.e(base)}/{MAIN}/{a["slug"]}/">{sx.e(a["title"])}</a></li>' for a in mine) + '</ul></section>'
    about = 'Short answers for Excel, LibreOffice and Google Sheets: the formula to copy, a small real table and a sample file.'
    lead = '<p class="lead">The first two lines of every page are the answer. Below them you find the same thing as a table, as a file to download, and with the usual mistake.</p>'
    shelf = sx.write_page(ctx, MAIN, 'Spreadsheet Help: Short Answers With Examples', about, lead + body, [('Spreadsheet help', f'{base}/{MAIN}/')],
                          sx.copy_asset(ctx, f'{MAIN}/sums.jpg', f'{MAIN}/sums.jpg'), (_listed(ctx, 'Spreadsheet help', f'{base}/{MAIN}/', about, rows),))
    return [shelf] + urls
