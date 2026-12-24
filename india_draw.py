"""V4-B: real pictures of the Indian workbooks with correct Telugu and Hindi letters.

Pillow alone cannot join Indian letters, a browser can. So a filled tab is written as a small page and a browser without a window draws it.
No browser on the machine: available() is False and nothing is drawn; the workbooks themselves never need this file.

page(tab_html) -> whole page      sheet(workbook, name, ...) -> (html, width, height)      shoot(html, path, width, height)
cut_texts(html, width, height) -> texts that do not fit their cell, measured by the browser itself
"""
from __future__ import annotations

import datetime as dt
import html as escape
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import sheet_check
import sheet_picture

NS = sheet_check.NS
BROWSERS = ('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', 'google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser')
FONT = "'Nirmala UI','Kohinoor Telugu','Kohinoor Devanagari','Noto Sans Telugu','Noto Sans Devanagari','Tamil Sangam MN','Kannada Sangam MN','Bangla Sangam MN',Arial,sans-serif"
GRID, EDGE, INK = '#E1E6EA', '#F1F4F6', '#1F2933'


def browser():
    for name in BROWSERS:
        found = name if name.startswith('/') and Path(name).is_file() else shutil.which(name)
        if found:
            return found
    return None


def available():
    return bool(browser())


def _run(page_html, *flags, timeout=60):
    with tempfile.TemporaryDirectory(prefix='india-draw-') as temp:
        source = Path(temp) / 'page.html'
        source.write_text(page_html, encoding='utf-8')
        done = subprocess.run([browser(), '--headless=new', '--disable-gpu', '--no-first-run', '--no-default-browser-check', '--disable-extensions', '--hide-scrollbars',
                               '--force-device-scale-factor=1', f'--user-data-dir={temp}/profile', *flags, source.as_uri()], capture_output=True, timeout=timeout)
        return done.stdout.decode('utf-8', 'replace')


def shoot(page_html, path, width, height):
    """Draw a page as a PNG of exactly width x height."""
    path = Path(path).resolve()
    _run(page_html, f'--window-size={int(width)},{int(height)}', f'--screenshot={path}')
    if not path.is_file():
        raise RuntimeError('the browser drew nothing')
    return path


def pdf(page_html, path):
    path = Path(path).resolve()
    _run(page_html, '--no-pdf-header-footer', '--disable-pdf-tagging', f'--print-to-pdf={path}')
    if not path.is_file():
        raise RuntimeError('the browser printed nothing')
    path.write_bytes(smaller(path.read_bytes()))
    return path


def smaller(data):
    """The same PDF without repeated objects (the browser stores each letter shape again and again) and without date and program name."""
    objects, start = {}, data.rfind(b'startxref')
    table = int(data[start:].split()[1])
    rows, trailer = data[table:start].split(b'trailer')
    places, number = [], 0
    for line in rows.split(b'\n')[1:]:
        part = line.split()
        if len(part) == 2:
            number = int(part[0])
        elif len(part) == 3:
            if part[2] == b'n':
                places.append((int(part[0]), number))
            number += 1
    places.sort()
    for (at, number), (end, _n) in zip(places, places[1:] + [(table, 0)]):
        whole = data[at:end]
        objects[number] = whole[whole.index(b'obj') + 3:whole.rindex(b'endobj')].strip()
    link = re.compile(rb'(?<![\d.])(\d+) 0 R\b')

    def move(body, new):
        head, mark, stream = body.partition(b'stream')
        return link.sub(lambda m: b'%d 0 R' % new.get(int(m[1]), int(m[1])), head) + mark + stream
    while True:                                          # one object for each different content; repeat, because parents become equal too
        first, new = {}, {}
        for number, body in sorted(objects.items()):
            if re.search(rb'/Type\s*/Pages?\b', body[:4000]):
                continue
            kept = first.setdefault(body, number)
            if kept != number:
                new[number] = kept
        if not new:
            break
        objects = {n: move(b, new) for n, b in objects.items() if n not in new}
    info = re.search(rb'/Info (\d+) 0 R', trailer)
    if info:
        objects.pop(int(info[1]), None)
        trailer = trailer.replace(info[0], b'')
    order = {n: i for i, n in enumerate(sorted(objects), 1)}
    out, at = bytearray(b'%PDF-1.4\n%\xe2\xe3\xcf\xd3\n'), []
    for n in sorted(objects):
        at.append(len(out))
        out += b'%d 0 obj\n' % order[n] + move(objects[n], order) + b'\nendobj\n'
    table = len(out)
    out += b'xref\n0 %d\n0000000000 65535 f \n' % (len(at) + 1) + b''.join(b'%010d 00000 n \n' % x for x in at)
    root = order[int(re.search(rb'/Root (\d+) 0 R', trailer)[1])]
    return bytes(out + b'trailer\n<< /Size %d /Root %d 0 R >>\nstartxref\n%d\n%%%%EOF\n' % (len(at) + 1, root, table))


def page(body, css=''):
    return (f'<!DOCTYPE html><html><head><meta charset="utf-8"><style>*{{box-sizing:border-box}}html,body{{margin:0;padding:0;background:#fff;color:{INK};font-family:{FONT};'
            f'-webkit-print-color-adjust:exact;print-color-adjust:exact}}{css}</style></head><body>{body}</body></html>')


def indian(number, places=0):
    """1234567 -> 12,34,567"""
    whole, _, rest = f'{abs(number):.{places}f}'.partition('.')
    head, tail = whole[:-3], whole[-3:]
    groups = []
    while head:
        groups.insert(0, head[-2:])
        head = head[:-2]
    text = ','.join(groups + [tail]) + ('.' + rest if rest else '')
    return ('-' if number < 0 and float(f'{abs(number):.{places}f}') else '') + text


def shown(value, xf, book, currency=False):
    """(text, is it a number) as Excel shows the cell with our Indian formats."""
    if value in (None, ''):
        return '', False
    if isinstance(value, str):
        return value, False
    if isinstance(value, bool):
        return str(value).upper(), False
    code = book.formats.get(int(xf.get('numFmtId', 0)), '')
    if code == ';;;':
        return '', False
    if int(xf.get('numFmtId', 0)) == 9:
        return f'{value * 100:.0f}%', True
    if 'yy' in code:
        return (book.epoch + dt.timedelta(days=int(value))).strftime('%d-%m-%Y'), True
    if '##' in code or '#,' in code or int(xf.get('numFmtId', 0)) in (2, 3, 4):
        places = 2 if '.00' in code or int(xf.get('numFmtId', 0)) in (2, 4) else 0
        return ('₹ ' if currency and '₹' in code else '') + indian(value, places), True
    return f'{round(value, 2):g}' if abs(value) < 1e6 else indian(value), True


def _geometry(workbook, name, rows, first_row, cols):
    xml = workbook.book.sheets[name]
    widths = {}
    for col in xml.iter(NS + 'col'):
        for c in range(int(col.get('min')), int(col.get('max')) + 1):
            widths[c] = 0 if col.get('hidden') == '1' else float(col.get('width'))
    used = max([sheet_check.split_ref(ref)[0] for (s, ref) in workbook.book.cells if s == name] or [1])
    charts = _charts(workbook, name)
    last = cols or max([used] + [c['to'][0] for c in charts])
    heights = {int(r.get('r')): float(r.get('ht')) for r in xml.iter(NS + 'row') if r.get('ht')}
    form = xml.find(NS + 'sheetFormatPr')
    usual = float(form.get('defaultRowHeight', 15)) if form is not None else 15
    xs = [0]
    for c in range(1, last + 1):
        xs.append(xs[-1] + (round(widths.get(c, 9.5) * 7 + 5) if widths.get(c, 9.5) else 0))
    ys = [0]
    for r in range(first_row, first_row + rows):
        ys.append(ys[-1] + round(heights.get(r, usual) * 4 / 3))
    return xml, xs, ys, last, charts


def _charts(workbook, name):
    from xml.etree import ElementTree as ET
    rels = workbook.files.get(f'xl/worksheets/_rels/{workbook.members[name]}.rels')
    if not rels:
        return []
    C, A, XDR, REL = sheet_picture.C, sheet_picture.A, sheet_picture.XDR, sheet_picture.REL
    book, out = workbook.book, []

    def read(source):
        return book.evaluate(sheet_check.Parser(source).parse(), name)

    def words(node):
        if node is None:
            return ''
        source = node.findtext('.//' + C + 'strRef/' + C + 'f')
        if source:
            value = read(source)
            while isinstance(value, (list, tuple)):
                value = value[0]
            return str(value or '')
        return ''.join(t.text or '' for t in node.iter(A + 't')) or node.findtext(C + 'v') or ''
    for link in ET.fromstring(rels):
        if not link.get('Type').endswith('/drawing'):
            continue
        drawing = link.get('Target').split('/')[-1]
        files = {r.get('Id'): r.get('Target').split('/')[-1] for r in ET.fromstring(workbook.files[f'xl/drawings/_rels/{drawing}.rels'])}
        for anchor in ET.fromstring(workbook.files[f'xl/drawings/{drawing}']).iter(XDR + 'twoCellAnchor'):
            def corner(tag):
                return tuple(int(anchor.find(XDR + tag).findtext(XDR + part)) for part in ('col', 'row'))
            chart = ET.fromstring(workbook.files['xl/charts/' + files[anchor.find('.//' + C + 'chart').get(REL + 'id')]])
            out.append({'from': corner('from'), 'to': corner('to'), 'bars': chart.find('.//' + C + 'barDir').get('val') == 'bar', 'title': words(chart.find('.//' + C + 'title')),
                        'labels': [str(v or '') for v in read(chart.findtext('.//' + C + 'cat//' + C + 'f'))],
                        'series': [(words(s.find(C + 'tx')), [v if isinstance(v, (int, float)) else 0 for v in read(s.findtext(C + 'val//' + C + 'f'))],
                                    '#' + s.find(C + 'spPr//' + A + 'srgbClr').get('val')) for s in chart.iter(C + 'ser')]})
    return out


def _chart_html(chart, x, y, w, h):
    """A plain bar chart as SVG. The letters are drawn by the browser."""
    e = escape.escape
    top = max([1] + [v for _n, values, _c in chart['series'] for v in values])
    step = 10 ** len(str(int(top / 4)))
    step = next(s for s in (step / 10, step / 5, step / 4, step / 2, step) if s * 4.6 >= top)
    limit = step * max(1, -(-top // step))
    keep = [i for i, label in enumerate(chart['labels']) if label] or [0]
    x0, y0, x1, y1 = (118 if chart['bars'] else 58), 38, w - 16, h - (24 if chart['bars'] else 46)
    out = [f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" fill="#fff" stroke="#D3DAE0"/><text x="{w / 2}" y="23" text-anchor="middle" font-size="14" font-weight="700">{e(chart["title"])}</text>']
    for k in range(int(round(limit / step)) + 1):
        share, label = k * step / limit, indian(k * step)
        if chart['bars']:
            at = x0 + (x1 - x0) * share
            out.append(f'<line x1="{at}" y1="{y0}" x2="{at}" y2="{y1}" stroke="#E1E6EA"/><text x="{at}" y="{y1 + 15}" text-anchor="middle" font-size="10" fill="#5B6770">{label}</text>')
        else:
            at = y1 - (y1 - y0) * share
            out.append(f'<line x1="{x0}" y1="{at}" x2="{x1}" y2="{at}" stroke="#E1E6EA"/><text x="{x0 - 6}" y="{at + 4}" text-anchor="end" font-size="10" fill="#5B6770">{label}</text>')
    slot = ((y1 - y0) if chart['bars'] else (x1 - x0)) / len(keep)
    bar = slot * .68 / len(chart['series'])
    for n, i in enumerate(keep):
        for m, (_name, values, colour) in enumerate(chart['series']):
            size, at = max(0, values[i]) / limit, n * slot + slot * .16 + m * bar
            out.append(f'<rect x="{x0}" y="{y0 + at}" width="{(x1 - x0) * size}" height="{bar}" fill="{colour}"/>' if chart['bars'] else
                       f'<rect x="{x0 + at}" y="{y1 - (y1 - y0) * size}" width="{bar}" height="{(y1 - y0) * size}" fill="{colour}"/>')
        label = chart['labels'][i]
        out.append(f'<text x="{x0 - 6}" y="{y0 + n * slot + slot / 2 + 4}" text-anchor="end" font-size="10.5">{e(label[:18])}</text>' if chart['bars'] else
                   f'<text x="{x0 + n * slot + slot / 2}" y="{y1 + 15}" text-anchor="middle" font-size="{10.5 if slot > 50 else 9}">{e(label)}</text>')
    if len(chart['series']) > 1:
        out.append(f'<foreignObject x="0" y="{h - 26}" width="{w}" height="22"><div style="text-align:center;font-size:11px">' + ''.join(
            f'<span style="margin:0 9px"><i style="display:inline-block;width:9px;height:9px;background:{c};margin-right:5px"></i>{e(n)}</span>' for n, _v, c in chart['series']) + '</div></foreignObject>')
    return f'<svg style="position:absolute;left:{x}px;top:{y}px" width="{w}" height="{h}" xmlns="http://www.w3.org/2000/svg" fill="{INK}">{"".join(out)}</svg>'


def sheet(workbook, name, rows=24, first_row=1, cols=None, headings=True, tabs=True, currency=False, freeze=False):
    """One tab of an opened (sheet_picture.Workbook) file as (html, width, height). freeze: keep row 1 above first_row."""
    workbook.refresh()
    book = workbook.book
    xml, xs, ys, last, charts = _geometry(workbook, name, rows, first_row, cols)
    left, head = (30, 20) if headings else (0, 0)
    merged, covered = {}, set()
    for merge in xml.iter(NS + 'mergeCell'):
        (c1, r1), (c2, r2) = (sheet_check.split_ref(p) for p in merge.get('ref').split(':'))
        merged[r1, c1] = (r2, c2)
        covered |= {(r, c) for r in range(r1, r2 + 1) for c in range(c1, c2 + 1)} - {(r1, c1)}
    grid = not any(v.get('showGridLines') == '0' for v in xml.iter(NS + 'sheetView'))
    rules, e, out = sheet_picture._rules(xml), escape.escape, []
    for r in range(first_row, first_row + rows):
        for c in range(1, last + 1):
            if (r, c) in covered:
                continue
            ref = sheet_check.column(c) + str(r)
            cell = book.cells.get((name, ref))
            r2, c2 = merged.get((r, c), (r, c))
            x, y = left + xs[c - 1], head + ys[r - first_row]
            if xs[min(c2, last)] == xs[c - 1]:
                continue
            w, h = xs[min(c2, last)] - xs[c - 1], ys[min(r2 - first_row + 1, rows)] - ys[r - first_row]
            place = f'left:{x}px;top:{y}px;width:{w + 1}px;height:{h + 1}px'
            if cell is None:
                if grid:
                    out.append(f'<div style="{place};border:1px solid {GRID}"></div>')
                continue
            xf = workbook.xfs[cell['style']]
            font, fill = workbook.fonts[int(xf.get('fontId'))], workbook.fills[int(xf.get('fillId'))]
            colour, bold = font['colour'], font['bold']
            for c1, r1, cx, rx, formula, look in rules:
                if c1 <= c <= cx and r1 <= r <= rx:
                    try:
                        hit = book.evaluate(sheet_check.Parser(sheet_picture._shift(formula, r - r1, c - c1)).parse(), name)
                    except (sheet_check.FormulaError, ArithmeticError, ValueError, TypeError):
                        hit = False
                    if hit:
                        (fill, colour), bold = workbook.dxfs[look], True
                        break
            text, number = shown(workbook.value(name, ref), xf, book, currency)
            align = xf.find(NS + 'alignment')
            side = (align.get('horizontal') if align is not None else None) or ('right' if number else 'left')
            up = {'top': 'flex-start', 'center': 'center'}.get(align.get('vertical') if align is not None else '', 'center')
            wrap = align is not None and align.get('wrapText')
            line = GRID if int(xf.get('borderId', 0)) or grid else 'transparent'
            spill = ''
            if not wrap and side == 'left' and text and not number:              # long text runs over empty neighbours, as in Excel
                k = c2 + 1
                while k <= last and (name, sheet_check.column(k) + str(r)) not in book.cells and (r, k) not in covered:
                    k += 1
                if k > c2 + 1:
                    spill = f'overflow:visible;z-index:2;width:{xs[k - 1] - xs[c - 1] + 1}px;'
                    out.append(f'<div style="{place};background:{fill or "transparent"};border:1px solid {line}"></div>')
            if set(text) <= set('█░') and len(text) > 1:
                share = text.count('█') / len(text)
                text = ''
                out.append(f'<div style="{place};background:linear-gradient(90deg,{colour} {share:.0%},#D5DBE0 {share:.0%});border:5px solid {fill or "#fff"}"></div>')
                continue
            look = (f'{place};{spill}background:{"transparent" if spill else fill or "transparent"};border:1px solid {"transparent" if spill else line};color:{colour};font-size:{font["size"] * 4 / 3:.1f}px;'
                    f'font-weight:{700 if bold else 400};text-align:{side};align-items:{up}')
            out.append(f'<div class="c{" w" if wrap else ""}" data-at="{name}!{ref}" style="{look}"><span style="width:100%">{e(text)}</span></div>')
    for chart in charts:
        (c1, r1), (c2, r2) = chart['from'], chart['to']
        if r1 + 1 >= first_row and c1 < last and r1 - first_row + 1 < rows:
            y1, y2 = ys[r1 - first_row + 1], ys[min(rows, r2 - first_row + 1)]
            if y2 - y1 > 80:
                out.append(_chart_html(chart, left + xs[c1], head + y1, xs[min(c2, last)] - xs[c1], y2 - y1))
    width, height = left + xs[-1] + 1, head + ys[-1] + 1
    if headings:
        out.append(f'<div style="left:0;top:0;width:{width}px;height:{head}px;background:{EDGE}"></div><div style="left:0;top:0;width:{left}px;height:{height}px;background:{EDGE}"></div>')
        for c in (c for c in range(1, last + 1) if xs[c] > xs[c - 1]):
            out.append(f'<div class="h" style="left:{left + xs[c - 1]}px;top:0;width:{xs[c] - xs[c - 1]}px;height:{head}px;line-height:{head}px">{sheet_check.column(c)}</div>')
        for r in range(rows):
            out.append(f'<div class="h" style="left:0;top:{head + ys[r]}px;width:{left}px;height:{ys[r + 1] - ys[r]}px;line-height:{ys[r + 1] - ys[r]}px">{first_row + r}</div>')
    if tabs:
        names, bar = workbook.tabs, []
        for other in names[max(0, names.index(name) - 3):]:
            shade = sheet_picture._colour(book.sheets[other].find(NS + 'sheetPr/' + NS + 'tabColor'), '#8A949E')
            bar.append(f'<span style="display:inline-block;padding:3px 11px;margin-right:3px;background:{"#fff" if other == name else EDGE};border:1px solid #D3DAE0;border-bottom:4px solid {shade};'
                       f'font-weight:{700 if other == name else 400}">{e(other)}</span>')
        out.append(f'<div style="left:0;top:{height}px;width:{width}px;height:30px;background:{EDGE};white-space:nowrap;overflow:hidden;font-size:12px;padding:2px 8px">{"".join(bar)}</div>')
        height += 30
    return f'<div class="sheet" style="position:relative;width:{width}px;height:{height}px;background:#fff;overflow:hidden">{"".join(out)}</div>', width, height


SHEET_CSS = ('.sheet>div{position:absolute}.sheet .c{display:flex;padding:0 4px;overflow:hidden;white-space:nowrap;line-height:1.32}.sheet .w{white-space:normal}'
             '.sheet .h{text-align:center;font-size:11px;color:#66727C}')


def draw_tab(workbook, name, path, scale=1.0, **options):
    html, width, height = sheet(workbook, name, **options)
    body = f'<div style="zoom:{scale}">{html}</div>'
    return shoot(page(body, SHEET_CSS), path, width * scale, height * scale)


CHECK = """<script>window.onload=()=>{const bad=[];for(const d of document.querySelectorAll('.c')){const s=d.firstChild,t=s.textContent;if(!t)continue;
const r=document.createRange();r.selectNodeContents(s);const b=r.getBoundingClientRect(),o=d.getBoundingClientRect();
if(b.width>o.width-8||b.height>o.height+3)bad.push([d.dataset.at,t,Math.round(b.width-o.width),Math.round(b.height-o.height)])}
document.body.innerHTML='<pre id="result"></pre>';document.getElementById('result').textContent='@@'+JSON.stringify(bad)+'@@'}</script>"""


def cut_texts(workbook, names, **options):
    """[(cell, text, too wide by, too high by)] for many tabs at once: measured in the browser, not guessed."""
    body = ''.join(sheet(workbook, n, headings=False, tabs=False, **options)[0] for n in names)
    out = _run(page(body, SHEET_CSS) + CHECK, '--dump-dom')
    found = re.search(r'@@(.*)@@', out, re.S)
    if not found:
        raise RuntimeError('the browser gave no answer')
    return [tuple(x) for x in json.loads(escape.unescape(found[1]))]
