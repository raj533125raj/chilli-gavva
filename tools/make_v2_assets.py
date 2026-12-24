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


def font(size, weight='Bold'):
    from PIL import ImageFont
    return ImageFont.truetype(str(ROOT / 'fonts' / f'Inter-{weight}.ttf'), size)


def wrapped(draw, text, face, width):
    lines = ['']
    for word in text.split():
        trial = (lines[-1] + ' ' + word).strip()
        if draw.textlength(trial, font=face) <= width or not lines[-1]:
            lines[-1] = trial
        else:
            lines.append(word)
    return lines


def share_picture(source, title, small, color, folder, tall=False):
    """share.jpg (1200 x 630) and card.jpg (480 x 252): the name in large letters beside the real page."""
    from PIL import Image, ImageDraw
    canvas = Image.new('RGB', (1200, 630), '#F4F1EA')
    page = source if isinstance(source, Image.Image) else Image.open(source).convert('RGB')
    width = 560 if tall else max(820, min(1300, round(520 * page.width / page.height)))
    page = page.resize((width, round(page.height * width / page.width)), Image.Resampling.LANCZOS)
    x, y = (560, 52) if tall else (500, 70)
    draw = ImageDraw.Draw(canvas)
    draw.rectangle((x - 3, y - 3, x + page.width + 3, y + page.height + 3), fill='#D5D3CB')
    canvas.paste(page, (x, y))
    draw.rectangle((0, 0, 460, 630), fill='#' + color)
    for size in (66, 60, 54, 48, 42):
        lines = wrapped(draw, title, font(size), 390)
        if len(lines) <= 5 and all(draw.textlength(line, font=font(size)) <= 390 for line in lines) and len(lines) * size * 1.16 < 370:
            break
    top = 64
    for line in lines:
        draw.text((36, top), line, font=font(size), fill='white')
        top += round(size * 1.16)
    top += 20
    for line in wrapped(draw, small, font(30, 'SemiBold'), 390):
        draw.text((36, top), line, font=font(30, 'SemiBold'), fill='#E9EFEA')
        top += 40
    draw.text((36, 566), 'Chilli Gavva', font=font(26, 'SemiBold'), fill='#E9EFEA')
    save(canvas, folder / 'share.jpg', limit=62 * 1024)
    save(canvas.resize((480, 252), Image.Resampling.LANCZOS), folder / 'card.jpg', width=480, limit=19 * 1024)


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
        drawn = sheet_picture_of(target, sheet)
        size = save(drawn, folder / 'picture.jpg')
        share_picture(drawn, sheet['title'], 'Free Excel template with a filled example', fs.GROUPS[sheet['group']][1], folder)
        print(sheet['slug'], target.stat().st_size, size, fs.facts(sheet))


def letters(only=()):
    """The letters and forms: Word file, two PDFs and the picture of the filled example (needs pdftoppm)."""
    import subprocess
    import tempfile
    from PIL import Image
    import free_docs as fd
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from make_site_assets import shrink_pdf
    for item in fd.load():
        slug = item['slug']
        if only and slug not in only:
            continue
        folder = OUT / slug
        folder.mkdir(parents=True, exist_ok=True)
        fd.write_word(item, folder / f'{slug}.docx')
        rooms = []
        with tempfile.TemporaryDirectory() as temp:
            for size in fd.SIZES:
                rooms.append(fd.write_pdf(item, Path(temp) / 'raw.pdf', size))
                shrink_pdf(Path(temp) / 'raw.pdf', folder / f'{slug}-{size}.pdf', item['title'])
            rooms.append(fd.write_pdf(item, Path(temp) / 'x.pdf', 'A4', True))
            subprocess.run(['pdftoppm', '-r', '110', '-png', '-singlefile', str(Path(temp) / 'x.pdf'), str(Path(temp) / 'x')], check=True)
            page = Image.open(Path(temp) / 'x.png').convert('RGB')
        save(page, folder / 'picture.jpg', width=900)
        share_picture(page, item['title'], 'Free Word template and PDF', fd.ACCENT, folder, tall=True)
        print(slug, 'room left', [round(r) for r in rooms], (folder / f'{slug}.docx').stat().st_size)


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


def shelf(_rest=()):
    """share/templates.jpg: the picture of the shelf page, four real sheets."""
    from PIL import Image, ImageDraw
    canvas = Image.new('RGB', (1200, 630), '#F4F1EA')
    draw = ImageDraw.Draw(canvas)
    for n, slug in enumerate(('guest-list', 'project-tracker', 'grocery-list', 'gradebook')):
        page = Image.open(OUT / slug / 'picture.jpg').convert('RGB')
        page = page.resize((520, round(page.height * 520 / page.width)), Image.Resampling.LANCZOS).crop((0, 0, 520, 270))
        x, y = 490 + n % 2 * 540, 30 + n // 2 * 300
        draw.rectangle((x - 3, y - 3, x + 523, y + 273), fill='#D5D3CB')
        canvas.paste(page, (x, y))
    draw.rectangle((0, 0, 460, 630), fill='#175749')
    for n, line in enumerate(('Free', 'templates')):
        draw.text((36, 64 + n * 80), line, font=font(70), fill='white')
    for n, line in enumerate(('Sheets and letters', 'with a filled example')):
        draw.text((36, 250 + n * 42), line, font=font(30, 'SemiBold'), fill='#E9EFEA')
    draw.text((36, 566), 'Chilli Gavva', font=font(26, 'SemiBold'), fill='#E9EFEA')
    save(canvas, ROOT / 'site_assets' / 'share' / 'templates.jpg', limit=70 * 1024)


if __name__ == '__main__':
    what, *rest = sys.argv[1:] or ['sheets']
    globals()[what](rest)
