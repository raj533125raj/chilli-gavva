"""T1-B-6 / T1-G-1: a picture of a real workbook tab, drawn from the finished .xlsx itself.

Cells, colours, widths, merged cells, colour rules and charts are read from the file; formulas are calculated by
sheet_check. Sample rows may be laid over the empty input cells (overrides), so a picture shows a tab in use while the
buyer's file stays empty. Currency signs are left out. Needs Pillow; no network, writes nothing by itself.
"""
from __future__ import annotations

import datetime as dt
import re
import xml.etree.ElementTree as ET
import zipfile

import sheet_check

try:
    from PIL import Image, ImageDraw
except ImportError:                                  # pragma: no cover - CI installs Pillow
    Image = ImageDraw = None

NS = sheet_check.NS
C = '{http://schemas.openxmlformats.org/drawingml/2006/chart}'
A = '{http://schemas.openxmlformats.org/drawingml/2006/main}'
XDR = '{http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing}'
REL = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
INK, GRID, SHEET, EDGE = '#1F2933', '#DDE3E8', '#FFFFFF', '#F1F4F6'


def _colour(node, default=None):
    value = node.get('rgb') if node is not None else None
    return '#' + value[-6:] if value else default


class Workbook:
    """An open .xlsx with its look. type(sheet, ref, value) lays a sample value over an input cell."""
    def __init__(self, path, today=None):
        self.path, self.book = str(path), sheet_check.Book(path, today)
        self.overrides = {}
        with zipfile.ZipFile(path) as archive:
            self.files = {n: archive.read(n) for n in archive.namelist() if n.startswith(('xl/styles', 'xl/charts', 'xl/drawings',
                                                                                          'xl/worksheets/_rels', 'xl/workbook', 'xl/_rels'))}
        root = ET.fromstring(self.files['xl/styles.xml'])
        self.fonts = [dict(size=float(f.find(NS + 'sz').get('val')), bold=f.find(NS + 'b') is not None, colour=_colour(f.find(NS + 'color'), INK))
                      for f in root.find(NS + 'fonts')]
        self.fills = [_colour(f.find(NS + 'patternFill/' + NS + 'fgColor')) for f in root.find(NS + 'fills')]
        self.xfs = list(root.find(NS + 'cellXfs'))
        self.dxfs = [(_colour(d.find(NS + 'fill/' + NS + 'patternFill/' + NS + 'bgColor'), '#F8DEDE'), _colour(d.find(NS + 'font/' + NS + 'color'), INK))
                     for d in root.findall(NS + 'dxfs/' + NS + 'dxf')]
        book = ET.fromstring(self.files['xl/workbook.xml'])
        links = {r.get('Id'): r.get('Target') for r in ET.fromstring(self.files['xl/_rels/workbook.xml.rels'])}
        self.members = {s.get('name'): links[s.get(REL + 'id')].split('/')[-1] for s in book.iter(NS + 'sheet')}
        self.tabs = [s.get('name') for s in book.iter(NS + 'sheet') if s.get('state') != 'hidden']

    def type(self, sheet, ref, value):
        self.overrides[sheet, ref] = (value - self.book.epoch).days if isinstance(value, dt.date) else value

    def value(self, sheet, ref):
        try:
            return self.book.cell(sheet, ref)
        except (sheet_check.FormulaError, ArithmeticError, ValueError, TypeError):
            return '#ERROR'

    def refresh(self):
        self.book.reset(dict(self.overrides))


def shown(value, xf, book):
    """The text a cell shows. (text, is it a number)"""
    if value in (None, ''):
        return '', False
    if isinstance(value, str):
        return value, False
    fmt = int(xf.get('numFmtId', 0))
    code = book.formats.get(fmt, '')
    if isinstance(value, bool):
        return str(value).upper(), False
    if fmt == 166 or 'mmm' in code:
        return (book.epoch + dt.timedelta(days=int(value))).strftime('%b %Y'), False
    if 'yy' in code:
        return (book.epoch + dt.timedelta(days=int(value))).strftime('%d/%m/%Y' if code.startswith('d') else '%Y-%m-%d'), False
    if fmt == 9:
        return f'{value * 100:.0f}%', True
    if fmt == 3:
        return f'{value:,.0f}', True
    if fmt == 2 or '0.00' in code:
        return f'{value:,.2f}', True
    return (f'{value:g}' if isinstance(value, float) else str(value)), True


def _shift(formula, rows, cols):
    """A colour rule is written for its first cell: move the free references to another cell."""
    def move(m):
        if m[0].startswith('"') or m[0].startswith("'"):
            return m[0]
        letter = m[2] if m[1] else sheet_check.column(sheet_check.split_ref(m[2] + '1')[0] + cols)
        return m[1] + letter + m[3] + (m[4] if m[3] else str(int(m[4]) + rows))
    return re.sub(r'"[^"]*"|(\$?)\b([A-Z]{1,2})(\$?)(\d+)\b', lambda m: m[0] if m[0].startswith('"') else move(m), formula)


def _rules(xml):
    out = []
    for block in xml.iter(NS + 'conditionalFormatting'):
        rule = block.find(NS + 'cfRule')
        for area in block.get('sqref').split():
            first, last = (area.split(':') * 2)[:2]
            (c1, r1), (c2, r2) = sheet_check.split_ref(first), sheet_check.split_ref(last)
            out.append((c1, r1, c2, r2, rule.findtext(NS + 'formula'), int(rule.get('dxfId', 0))))
    return out


def _wrap(draw, words, face, width):
    lines, line = [], ''
    for word in words.split():
        test = (line + ' ' + word).strip()
        if line and draw.textlength(test, font=face) > width:
            lines.append(line)
            line = word
        else:
            line = test
    return lines + [line] if line else lines


def _cut(draw, words, face, width):
    if draw.textlength(words, font=face) <= width:
        return words
    while words and draw.textlength(words + '…', font=face) > width:
        words = words[:-1]
    return words + '…' if words else ''


def render(workbook, sheet, rows=24, cols=None, scale=2.0, first_row=1, tab_bar=True, charts=True, headings=True):
    """One tab as a Pillow image: rows first_row..first_row+rows-1, the first cols columns (default: all used ones)."""
    from money_sheets import _font
    workbook.refresh()
    book, xml = workbook.book, workbook.book.sheets[sheet]
    widths = {}
    for col in xml.iter(NS + 'col'):
        for c in range(int(col.get('min')), int(col.get('max')) + 1):
            widths[c] = float(col.get('width'))
    pictures = _charts(workbook, sheet) if charts else []
    used = max([sheet_check.split_ref(ref)[0] for (s, ref) in book.cells if s == sheet] or [1])
    last_col = cols or max([used] + [p['to'][0] for p in pictures])
    last_row = first_row + rows - 1
    px = lambda n: int(round(n * scale))
    left, head = (px(26), px(18)) if headings else (0, 0)
    xs = [left]
    for c in range(1, last_col + 1):
        xs.append(xs[-1] + px(widths.get(c, 9.5) * 7.1 + 5))
    heights = {int(r.get('r')): float(r.get('ht')) for r in xml.iter(NS + 'row') if r.get('ht')}
    probe = ImageDraw.Draw(Image.new('RGB', (8, 8)))
    merged, covered = {}, set()
    for merge in xml.iter(NS + 'mergeCell'):
        a, b = merge.get('ref').split(':')
        (c1, r1), (c2, r2) = sheet_check.split_ref(a), sheet_check.split_ref(b)
        merged[r1, c1] = (r2, c2)
        covered |= {(r, c) for r in range(r1, r2 + 1) for c in range(c1, c2 + 1)} - {(r1, c1)}
    # wrapped text makes a row taller, as in Excel
    for (s, ref), cell in book.cells.items():
        if s != sheet:
            continue
        c, r = sheet_check.split_ref(ref)
        xf = workbook.xfs[cell['style']]
        align = xf.find(NS + 'alignment')
        if first_row <= r <= last_row and c <= last_col and r not in heights and align is not None and align.get('wrapText') and isinstance(cell['value'], str):
            font = workbook.fonts[int(xf.get('fontId'))]
            end = merged.get((r, c), (r, c))[1]
            lines = _wrap(probe, cell['value'], _font(px(font['size'] * 1.22), font['bold']), xs[min(end, last_col)] - xs[c - 1] - px(8))
            heights[-r] = max(heights.get(-r, 0), 4 + len(lines) * font['size'] * 1.36)
    row_px = lambda r: px((heights.get(r) or max(heights.get(-r, 0), 15.5)) * 1.33)
    ys = [head]
    for r in range(first_row, last_row + 1):
        ys.append(ys[-1] + row_px(r))
    foot = px(26) if tab_bar else 0
    image = Image.new('RGB', (xs[-1] + 1, ys[-1] + foot + 1), SHEET)
    draw = ImageDraw.Draw(image)
    grid = not any(v.get('showGridLines') == '0' for v in xml.iter(NS + 'sheetView'))
    rules = _rules(xml)
    for r in range(first_row, last_row + 1):
        for c in range(1, last_col + 1):
            if (r, c) in covered:
                continue
            ref = sheet_check.column(c) + str(r)
            cell = book.cells.get((sheet, ref))
            r2, c2 = merged.get((r, c), (r, c))
            box = [xs[c - 1], ys[r - first_row], xs[min(c2, last_col)], ys[min(r2, last_row) - first_row + 1]]
            if cell is None:
                if grid:
                    draw.rectangle(box, outline=GRID)
                continue
            xf = workbook.xfs[cell['style']]
            font, fill = workbook.fonts[int(xf.get('fontId'))], workbook.fills[int(xf.get('fillId'))]
            colour, bold = font['colour'], font['bold']
            for c1, r1, cx, rx, formula, look in rules:
                if c1 <= c <= cx and r1 <= r <= rx:
                    try:
                        hit = book.evaluate(sheet_check.Parser(_shift(formula, r - r1, c - c1)).parse(), sheet)
                    except (sheet_check.FormulaError, ArithmeticError, ValueError, TypeError):
                        hit = False
                    if hit:
                        (fill, colour), bold = workbook.dxfs[look], True
                        break
            line = GRID if int(xf.get('borderId', 0)) or grid else fill
            draw.rectangle(box, fill=fill, outline=line)
            words, number = shown(workbook.value(sheet, ref), xf, book)
            if not words:
                continue
            align = xf.find(NS + 'alignment')
            side = (align.get('horizontal') if align is not None else None) or ('right' if number or re.fullmatch(r'\d{4}-\d\d-\d\d', words) else 'left')
            face = _font(px(font['size'] * 1.22), bold)
            room = box[2] - box[0] - px(8)
            wrap = align is not None and align.get('wrapText')
            if not wrap and side == 'left' and cell['value'] and not cell['formula']:       # long text runs over empty neighbours
                k = c2 + 1
                while k <= last_col and (sheet, sheet_check.column(k) + str(r)) not in book.cells and (r, k) not in covered:
                    room += xs[k] - xs[k - 1]
                    k += 1
            lines = _wrap(draw, words, face, room) if wrap else [_cut(draw, words, face, room) if not number else
                                                                 words if draw.textlength(words, font=face) <= room + px(6) else '####']
            size = font['size'] * 1.22 * 1.18
            y = (box[1] + box[3]) / 2 - px(size * len(lines)) / 2
            if set(words) <= set('█░') and len(words) > 1:      # the text progress bar, drawn because the font has no block signs
                full, x0, x1 = words.count('█') / len(words), box[0] + px(4), box[2] - px(6)
                draw.rectangle([x0, box[1] + px(5), x1, box[3] - px(5)], fill='#D5DBE0')
                if full:
                    draw.rectangle([x0, box[1] + px(5), x0 + (x1 - x0) * full, box[3] - px(5)], fill=colour)
                continue
            for text in lines:
                w = draw.textlength(text, font=face)
                x = box[0] + px(4) if side == 'left' else box[2] - px(4) - w if side == 'right' else (box[0] + box[2] - w) / 2
                draw.text((x, y), text, font=face, fill=colour)
                y += px(size)
    if headings:
        face = _font(px(10))
        draw.rectangle([0, 0, xs[-1], head], fill=EDGE)
        draw.rectangle([0, 0, left, ys[-1]], fill=EDGE)
        for c in range(1, last_col + 1):
            name = sheet_check.column(c)
            draw.text(((xs[c - 1] + xs[c] - draw.textlength(name, font=face)) / 2, px(2)), name, font=face, fill='#66727C')
        for r in range(first_row, last_row + 1):
            draw.text(((left - draw.textlength(str(r), font=face)) / 2, (ys[r - first_row] + ys[r - first_row + 1]) / 2 - px(6)), str(r), font=face, fill='#66727C')
    for picture in pictures:
        (c1, r1), (c2, r2) = picture['from'], picture['to']
        if c1 >= last_col or r1 + 1 < first_row or r1 >= last_row:
            continue
        spot = [xs[c1], ys[min(rows, r1 - first_row + 1)], xs[min(c2, last_col)], ys[min(rows, r2 - first_row + 1)]]
        if spot[2] - spot[0] > px(80) and spot[3] - spot[1] > px(60):
            _draw_chart(draw, workbook, picture, spot, px, _font)
    if tab_bar:
        _tab_bar(draw, workbook, sheet, [0, ys[-1], xs[-1], ys[-1] + foot], px, _font)
    return image


def _tab_bar(draw, workbook, current, box, px, font):
    draw.rectangle(box, fill=EDGE)
    x = px(8)
    names = workbook.tabs
    start = max(0, names.index(current) - 3)
    for name in names[start:]:
        active = name == current
        face = font(px(11), active)
        width = draw.textlength(name, font=face) + px(18)
        if x + width > box[2]:
            break
        colour = _colour(workbook.book.sheets[name].find(NS + 'sheetPr/' + NS + 'tabColor'), '#8A949E')
        draw.rectangle([x, box[1] + px(2), x + width, box[3] - px(3)], fill='#FFFFFF' if active else EDGE, outline='#D3DAE0')
        draw.rectangle([x, box[3] - px(6), x + width, box[3] - px(3)], fill=colour)
        draw.text((x + px(9), box[1] + px(4)), name, font=face, fill=INK)
        x += width + px(3)


def _charts(workbook, sheet):
    rels = workbook.files.get(f'xl/worksheets/_rels/{workbook.members[sheet]}.rels')
    if not rels:
        return []
    out = []
    for link in ET.fromstring(rels):
        if not link.get('Type').endswith('/drawing'):
            continue
        name = link.get('Target').split('/')[-1]
        charts = {r.get('Id'): r.get('Target').split('/')[-1] for r in ET.fromstring(workbook.files[f'xl/drawings/_rels/{name}.rels'])}
        for anchor in ET.fromstring(workbook.files[f'xl/drawings/{name}']).iter(XDR + 'twoCellAnchor'):
            corner = lambda tag: tuple(int(anchor.find(XDR + tag).findtext(XDR + part)) for part in ('col', 'row'))
            chart = ET.fromstring(workbook.files['xl/charts/' + charts[anchor.find('.//' + C + 'chart').get(REL + 'id')]])
            out.append({'from': corner('from'), 'to': corner('to'), 'bars': chart.find('.//' + C + 'barDir').get('val') == 'bar',
                        'title': ''.join(t.text or '' for t in chart.find('.//' + C + 'title').iter(A + 't')),
                        'categories': chart.findtext('.//' + C + 'cat//' + C + 'f'),
                        'series': [(s.findtext(C + 'tx/' + C + 'v'), s.findtext(C + 'val//' + C + 'f'),
                                    '#' + s.find(C + 'spPr//' + A + 'srgbClr').get('val')) for s in chart.iter(C + 'ser')]})
    return out


def _draw_chart(draw, workbook, chart, box, px, font):
    book = workbook.book
    read = lambda source: book.evaluate(sheet_check.Parser(source).parse(), 'Dashboard')
    labels = [shown(v, {}, book)[0] if isinstance(v, str) else str(v or '') for v in read(chart['categories'])]
    series = [(name, [v if isinstance(v, (int, float)) else 0 for v in read(values)], colour) for name, values, colour in chart['series']]
    draw.rectangle(box, fill='#FFFFFF', outline='#D3DAE0')
    face = font(px(13), True)
    title = _cut(draw, chart['title'], face, box[2] - box[0] - px(16))
    draw.text(((box[0] + box[2] - draw.textlength(title, font=face)) / 2, box[1] + px(7)), title, font=face, fill=INK)
    small = font(px(10))
    top = max([1] + [v for _, values, _ in series for v in values])
    step = 10 ** len(str(int(top / 4)))
    step = next(s for s in (step / 10, step / 5, step / 4, step / 2, step) if s * 4.6 >= top)
    limit = step * max(1, -(-top // step))
    x0, y0, x1, y1 = box[0] + px(44), box[1] + px(32), box[2] - px(14), box[3] - px(40 if len(series) > 1 else 26)
    count = max(1, len(labels))
    if chart['bars']:
        x0, y1 = box[0] + px(92), box[3] - px(24)
    for k in range(int(round(limit / step)) + 1):
        share, text = k * step / limit, f'{k * step:,.0f}'
        if chart['bars']:
            x = x0 + (x1 - x0) * share
            draw.line([x, y0, x, y1], fill='#E1E6EA')
            draw.text((x - draw.textlength(text, font=small) / 2, y1 + px(4)), text, font=small, fill='#5B6770')
        else:
            y = y1 - (y1 - y0) * share
            draw.line([x0, y, x1, y], fill='#E1E6EA')
            draw.text((x0 - px(5) - draw.textlength(text, font=small), y - px(6)), text, font=small, fill='#5B6770')
    slot = ((y1 - y0) if chart['bars'] else (x1 - x0)) / count
    bar = slot * .68 / len(series)
    for i, label in enumerate(labels):
        for n, (_, values, colour) in enumerate(series):
            size = max(0, values[i]) / limit
            at = i * slot + slot * .16 + n * bar
            if size and chart['bars']:
                draw.rectangle([x0, y0 + at, x0 + (x1 - x0) * size, y0 + at + bar], fill=colour)
            elif size:
                draw.rectangle([x0 + at, y1 - (y1 - y0) * size, x0 + at + bar, y1], fill=colour)
        if chart['bars']:
            text = _cut(draw, label, small, px(80))
            draw.text((x0 - px(6) - draw.textlength(text, font=small), y0 + i * slot + slot / 2 - px(6)), text, font=small, fill=INK)
        else:
            text = label if draw.textlength(label, font=small) < slot else label[5:] if re.fullmatch(r'\d{4}-\d\d-\d\d', label) else label[:3]
            draw.text((x0 + i * slot + (slot - draw.textlength(text, font=small)) / 2, y1 + px(4)), text, font=small, fill=INK)
    if len(series) > 1:
        x = (box[0] + box[2]) / 2 - sum(draw.textlength(name, font=small) + px(26) for name, _, _ in series) / 2
        for name, _, colour in series:
            draw.rectangle([x, box[3] - px(15), x + px(9), box[3] - px(6)], fill=colour)
            draw.text((x + px(13), box[3] - px(18)), name, font=small, fill=INK)
            x += draw.textlength(name, font=small) + px(26)


def filled(path, plan, today=None, count=26):
    """The finished workbook with sample rows laid over its input cells (deep_sheets plan). For pictures only."""
    import deep_sheets
    today = today or dt.date(plan['year'], 5, 6)
    out = Workbook(path, today)
    for tab in plan['tabs']:
        if tab.kind != 'log':
            for column in tab.columns:               # typed cells of a calculated tab (planned amounts, own income)
                if not column.formula and column.role == 'money':
                    for r in range(2, tab.top):
                        if out.book.cells.get((tab.name, 'A' + str(r))) and not (tab.kind == 'category' and r - 2 >= len(plan['lists'].items[tab.columns[0].list][1])):
                            out.type(tab.name, tab.at(column, r), 260 + (r * 37) % 140 if tab.kind == 'category' else 2100 + (r * 53) % 300)
            continue
        wanted = count if not tab.main else 9
        for k, row in enumerate(deep_sheets.samples(plan, tab, wanted)):
            for column in tab.columns:
                if row.get(column.name) not in (None, ''):
                    out.type(tab.name, tab.at(column, k + 2), row[column.name])
    for sheet, ref, value in plan.get('typed') or []:
        out.type(sheet, ref, value)
    for tab in plan['tabs']:                         # a plan close to what was spent: most parts inside it, one or two over it
        planned, actual = tab.tagged('planned'), tab.tagged('actual')
        if tab.kind != 'category' or not planned or planned.formula or not actual or not actual.formula:
            continue
        out.refresh()
        for r in range(2, tab.top):
            spent = out.book.cell(tab.name, tab.at(actual, r))
            if isinstance(spent, (int, float)) and spent > 0:
                out.type(tab.name, tab.at(planned, r), max(10, round(spent * (.93 if r % 4 == 3 else 1.12), -1)))
    out.type('Dashboard', 'B3', 'April')
    out.refresh()
    return out
