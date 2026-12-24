"""Make the committed files of job U3 (site_assets/): calendar PDFs with their pictures. Needs Pillow and Poppler.

    python3 tools/make_u3_assets.py              # everything
    python3 tools/make_u3_assets.py calendars
"""
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools')]

from PIL import Image, ImageDraw  # noqa: E402

import make_site_assets as base  # noqa: E402

OUT = base.OUT


def shot(pdf, page=1, dpi=150):
    """One page of a PDF as a picture."""
    with tempfile.TemporaryDirectory() as temp:
        target = Path(temp) / 'p'
        subprocess.run(['pdftoppm', '-png', '-singlefile', '-f', str(page), '-r', str(dpi), str(pdf), str(target)], check=True, timeout=60)
        with Image.open(str(target) + '.png') as opened:
            return opened.convert('RGB')


def framed(page, size, path):
    small = page.resize(size, Image.Resampling.LANCZOS)
    ImageDraw.Draw(small).rectangle((0, 0, size[0] - 1, size[1] - 1), outline='#cfd8d2')
    small.save(path, 'JPEG', quality=82, optimize=True, progressive=True)


def share_picture(name, kind, title, line, topic, page):
    """1200 x 630: the words on the left, the real page on the right."""
    image, draw = base.base_card(kind, title, line, topic)
    room = (570, 530)
    scale = min(room[0] / page.width, room[1] / page.height)
    sheet = page.resize((round(page.width * scale), round(page.height * scale)), Image.Resampling.LANCZOS)
    x, y = 590 + (room[0] - sheet.width) // 2, (630 - sheet.height) // 2
    draw.rectangle((x + 8, y + 8, x + sheet.width + 8, y + sheet.height + 8), fill='#101817')
    image.paste(sheet, (x, y))
    return base.save(image, name)


def make_calendars():
    import calendar_pages as cp
    folder = OUT / cp.ROOT
    folder.mkdir(parents=True, exist_ok=True)
    made = cp.files()
    with tempfile.TemporaryDirectory() as temp:
        def one(name):
            raw = Path(temp) / (name + '.pdf')
            made[name][1]().save(str(raw), title=name.replace('-', ' '))
            base.shrink_pdf(raw, folder / (name + '.pdf'), name)
        with ThreadPoolExecutor(4) as pool:   # the work is done by pdftocairo, so a few threads are enough
            list(pool.map(one, made))
    for old in folder.glob('*.pdf'):
        if old.stem not in made:
            old.unlink()
    page = shot(folder / '2027-year-sunday-Letter.pdf')
    framed(page, (600, 776), folder / '2027-year.jpg')
    share_picture('calendar-year', 'FREE PRINTABLE', '2027 calendars', 'Year, three months or one month a page. With holidays.', 'planners-2027', page)

    def pictures(slug, name):
        page = shot(folder / f'{slug}-2027-sunday-Letter.pdf')
        framed(page, (800, 618), folder / f'{slug}-2027.jpg')
        share_picture('calendar-' + slug, 'FREE PRINTABLE', name + ' 2027', 'One page with big boxes. Sunday or Monday start.', 'planners-2027', page)
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(pictures, cp.SLUGS, cp.MONTHS))
    return list(made)


def result_sheet(tool):
    """What the tool really shows for its start values, as a large card."""
    import pin_factory
    result = base.real_result(tool)
    page = pin_factory.Sheet()
    page.text(tool['short'], 36, 'semibold', '#43524e', gap=16)
    if result.get('big'):
        page.text(re.sub(r'\s{2,}', ', ', result['big'].strip()), 58, 'bold', gap=18)
    if result.get('line'):
        page.text(re.sub(r'\s{2,}', ', ', result['line'].strip()), 36, gap=20)
    tables = result.get('tables') or ([{'name': '', 'head': result['head'], 'rows': result['rows']}] if result.get('rows') else [])
    for table in tables[:2]:
        if page.y > page.h - 320:      # a heading never stands alone at the end
            break
        if table['name']:
            page.text(table['name'], 40, 'bold', gap=8)
        page.table(table['head'], table['rows'])
    for name, text in result.get('texts') or ():
        if not page.pair(name, text.replace('\n\n', ' '), 34, gap=20):
            break
    return page.done()


def pin_page(name):
    """The real page of a pin as a picture."""
    import free_tools
    import pin_factory
    kind, _, rest = name.partition(':')
    if kind in ('pdf', 'pdf-zoom'):
        stem, _, number = rest.partition(':')
        path = next(p for p in (OUT / 'calendar-2027' / (stem + '.pdf'), OUT / 'calendar-2028' / (stem + '.pdf'), OUT / 'printables' / (stem + '-Letter.pdf'), OUT / 'kit' / (stem + '.pdf')) if p.is_file())
        page = shot(path, int(number or 1), 120)
        return page.crop((0, 0, page.width, round(page.height * 0.62))) if kind == 'pdf-zoom' else page
    if kind == 'kit':
        with Image.open(OUT / 'january-kit' / 'kit.jpg') as opened:
            return opened.convert('RGB')
    if kind == 'result':
        return result_sheet(next(t for t in free_tools.TOOLS if t['slug'] == rest))
    if kind == 'shots':
        import free_printables
        items = [('tool-', t) for t in free_tools.TOOLS if t['topic'] == rest] + [('printable-', p) for p in free_printables.PRINTABLES if p['topic'] == rest]
        files = [OUT / 'share' / (k + i['slug'] + '.jpg') for k, i in items]
        page = Image.new('RGB', (900, 34 + 3 * 480), '#ffffff')
        for n, path in enumerate(files[:3]):
            with Image.open(path) as opened:
                page.paste(opened.convert('RGB').resize((832, 437), Image.Resampling.LANCZOS), (34, 34 + n * 480))
        return page.crop((0, 0, 900, 34 + min(3, len(files)) * 480))
    return pin_factory.sheet_picture(name)


def _one_pin(job):
    import hashlib
    import pin_factory
    number, entry = job
    image, blocks = pin_factory.draw(entry, pin_page(entry['sheet']), number)
    found = pin_factory.problems(entry, blocks)
    if found:
        raise SystemExit('; '.join(found[:3]))
    path = pin_factory.ASSETS / (entry['id'] + '.jpg')
    pin_factory.save_jpeg(image, path)
    data = path.read_bytes()
    row = {k: entry[k] for k in ('id', 'page', 'board', 'season', 'headline', 'title', 'description')}
    return dict(row, bytes=len(data), mark=hashlib.sha256(data).hexdigest()[:12], least=min(b['size'] for b in blocks))


def make_pins(only=''):
    """Every pin picture and pins.json in four processes. pins:<start of the id> draws only those (and new or changed words);
    the other pictures stay as they are."""
    import json
    from concurrent.futures import ProcessPoolExecutor
    import pin_factory
    import pin_words
    pin_factory.ASSETS.mkdir(parents=True, exist_ok=True)
    entries = pin_words.entries()
    # The design changes from pin to pin, the colour from pin to pin of the same board.
    seen, jobs = {}, []
    for n, e in enumerate(entries):
        seen[e['board']] = seen.get(e['board'], -1) + 1
        k = seen[e['board']]
        jobs.append((k + k // 15, dict(e, design=n % 3)))
    old = {r['id']: r for r in json.loads(pin_factory.INDEX.read_text(encoding='utf-8'))} if only and pin_factory.INDEX.is_file() else {}

    def fresh(job):
        row = old.get(job[1]['id'])
        same = row and all(row[k] == job[1][k] for k in ('page', 'board', 'season', 'headline', 'title', 'description'))
        return not same or job[1]['id'].startswith(only)
    todo = [j for j in jobs if fresh(j)]
    with ProcessPoolExecutor(4) as pool:
        made = {r['id']: r for r in pool.map(_one_pin, todo, chunksize=4)}
    rows = [made.get(j[1]['id']) or old[j[1]['id']] for j in jobs]
    keep = {r['id'] for r in rows}
    for path in pin_factory.ASSETS.glob('*.jpg'):
        if path.stem not in keep:
            path.unlink()
    pin_factory.INDEX.write_text(json.dumps(rows, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    return rows


def make_kit():
    """The two ZIP files and the pictures of /january-kit/, from the committed free printables."""
    import zipfile
    import january_kit as kit
    folder = OUT / kit.ROOT
    folder.mkdir(parents=True, exist_ok=True)
    for size in kit.SIZES:
        with zipfile.ZipFile(folder / kit.zip_name(size), 'w', zipfile.ZIP_DEFLATED) as pack:
            rows = [('READ-ME.txt', kit.readme(size).encode())] + [
                (f'{n}-{slug}-{size}.pdf', (OUT / 'printables' / f'{stem}-{size}.pdf').read_bytes()) for n, (slug, stem, _l) in enumerate(kit.PAGES, 1)]
            for name, data in rows:      # a fixed date: the same pages always make the same file
                pack.writestr(zipfile.ZipInfo(name, (2026, 12, 24, 0, 0, 0)), data, zipfile.ZIP_DEFLATED)
    pages = [shot(OUT / 'printables' / f'{stem}-Letter.pdf') for _s, stem, _l in kit.PAGES]
    image = Image.new('RGB', (1000, 1000), '#d9e8e4')
    from PIL import ImageDraw
    draw = ImageDraw.Draw(image)
    places = [(150, 30, 340), (510, 30, 340), (40, 520, 290), (355, 520, 290), (670, 520, 290)]
    for page, (x, y, w) in zip(pages, places):
        small = page.resize((w, round(page.height * w / page.width)), Image.Resampling.LANCZOS)
        draw.rectangle((x + 7, y + 7, x + w + 7, y + small.height + 7), fill='#a9c2bb')
        image.paste(small, (x, y))
    image.save(folder / 'kit.jpg', 'JPEG', quality=82, optimize=True, progressive=True)
    share_picture('january-kit', 'FREE DOWNLOAD', 'January kit', 'Calendar, budget, habits, bills and one goal.', 'planners-2027', image)
    return list(kit.SIZES)


def make_next():
    """The 2028 calendar, drawn one after the other."""
    import calendar_2028 as nxt
    folder = OUT / nxt.ROOT
    folder.mkdir(parents=True, exist_ok=True)
    made = nxt.files()
    with tempfile.TemporaryDirectory() as temp:
        for name, (_pages, draw) in made.items():
            raw = Path(temp) / (name + '.pdf')
            draw().save(str(raw), title=name.replace('-', ' '))
            base.shrink_pdf(raw, folder / (name + '.pdf'), name)
    page = shot(folder / '2028-year-sunday-Letter.pdf')
    framed(page, (600, 776), folder / '2028-year.jpg')
    share_picture('calendar-2028', 'FREE PRINTABLE', '2028 calendar', 'The year on one page, or one month a page.', 'planners-2027', page)
    return list(made)


STEPS = {'calendars': make_calendars, 'kit': make_kit, 'next': make_next, 'pins': make_pins}


def main(argv):
    for name in argv or STEPS:
        step, _, only = name.partition(':')
        print(name, len(STEPS[step](only) if only else STEPS[step]()), 'files', flush=True)


if __name__ == '__main__':
    main(sys.argv[1:])
