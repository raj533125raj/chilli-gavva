"""Make the committed files and pictures of the free templates (site_assets/templates, letters, sheet-help). Needs Pillow; the site
build itself only copies the finished files.

    python3 tools/make_v2_assets.py sheets [slug ...]
"""
import contextlib
import datetime as dt
import io
import sys
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import free_sheets as fs  # noqa: E402
import free_sheets_calc as calc  # noqa: E402

OUT = ROOT / 'site_assets' / 'templates'


def _shown(value, xf, book):
    """What a cell shows, for the number formats of free_sheets."""
    if value in (None, ''):
        return '', False
    if isinstance(value, bool):
        return str(value).upper(), False
    if isinstance(value, str):
        return value, False
    kind = int(xf.get('numFmtId', 0))
    if kind in (172, 173, 174, 175):
        if kind == 173:
            minutes = round(value * 1440)
            return f'{minutes // 60 % 24:02d}:{minutes % 60:02d}', True
        day = calc.day_of(value)
        return {172: f'{day:%Y-%m-%d}', 174: f'{day:%b %Y}', 175: f'{day:%a}'}[kind], True
    body = {3: '{:,.0f}', 1: '{:.0f}', 4: '{:,.2f}', 170: '{:,.1f}', 9: '{:.0%}', 171: '{:.1%}'}.get(kind)
    return (body.format(value) if body else f'{value:g}'), True


@contextlib.contextmanager
def picture_rules():
    import sheet_picture
    with mock.patch.object(sheet_picture, 'shown', _shown), mock.patch.object(sheet_picture.sheet_check, 'Book', calc.Calc):
        yield sheet_picture


def sheet_picture_of(path, sheet, rows=None, tab='Example', scale=2.0):
    with picture_rules() as sp:
        book = sp.Workbook(path, dt.date(2027, 1, 20))
        layout = fs.Layout(sheet, True)
        if not rows:                     # the filled part and a few empty rows, charts complete
            used = [r for (r, _c), cell in layout.cells.items() if cell[0] not in (None, '') or cell[1] and book.book.cell(tab, fs.col_name(_c) + str(r)) not in (None, '')]
            rows = min(36 if len(sheet['blocks'][-1].get('sample', ())) < 30 and sheet['slug'] != 'loan-amortization-schedule' else 24, max(used) + 3)
            rows = max([rows] + [c[1] + c[0]['rows'] for c in layout.charts if c[1] < 30])
        return sp.render(book, tab, rows=min(layout.last_row, rows), scale=scale, tab_bar=False)


def save(image, path, width=1200, limit=95 * 1024):
    from PIL import Image
    if image.width > width:
        image = image.resize((width, round(image.height * width / image.width)), Image.Resampling.LANCZOS)
    path.parent.mkdir(parents=True, exist_ok=True)
    for wide, quality in ((width, 84), (width, 74), (width, 64), (1040, 66), (900, 64), (800, 60)):
        small = image if image.width <= wide else image.resize((wide, round(image.height * wide / image.width)), Image.Resampling.LANCZOS)
        small.save(path, 'JPEG', quality=quality, optimize=True, progressive=True)
        if path.stat().st_size <= limit:
            return small.size
    return image.size


def sheets(only=()):
    for sheet in fs.load():
        if only and sheet['slug'] not in only:
            continue
        folder = OUT / sheet['slug']
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / (sheet['slug'] + '.xlsx')
        raw = io.BytesIO()
        fs.write(sheet, raw)
        if not target.is_file() or target.read_bytes() != raw.getvalue():
            target.write_bytes(raw.getvalue())
        size = save(sheet_picture_of(target, sheet), folder / 'picture.jpg')
        print(sheet['slug'], target.stat().st_size, size, fs.facts(sheet))


def table(_rest=()):
    """docs/V2-SHEETS.md: file, size, formulas and the result of the second calculation."""
    sys.path.insert(0, str(ROOT / 'tests'))
    import test_v2_sheets as check
    lines = ['# V2-SHEETS — every free sheet, checked a second time (V2-B-2)', '',
             'Every formula of the empty page and of the example is calculated by our own small calculator (free_sheets_calc.py), then the main results are compared with plain Python.',
             'Opened by hand in Excel, LibreOffice or Google Sheets: not checked.', '', '| File | Size (KB) | Formulas on the page | Results compared | Result |', '|---|---|---|---|---|']
    for sheet in fs.load():
        path = OUT / sheet['slug'] / (sheet['slug'] + '.xlsx')
        book = calc.Calc(path, check.DAY)
        problems = book.calculate()[1] + check.differences(sheet, book)
        lines.append(f"| {path.name} | {path.stat().st_size / 1024:.1f} | {fs.facts(sheet)['formulas']} | {len(sheet['want'])} | {'right' if not problems else 'WRONG: ' + problems[0]} |")
    (ROOT / 'docs' / 'V2-SHEETS.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(len(lines) - 7, 'lines,', sum('| right |' in x for x in lines), 'right')


if __name__ == '__main__':
    what, *rest = sys.argv[1:] or ['sheets']
    globals()[what](rest)
