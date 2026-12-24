"""U2-E: a printable planner or log book from the client's own title, sections, start day and paper.

spec = {'title', 'pages': [{'title', 'span': 'day'|'week'|'month'|'', 'sections': [{'heading', 'type', 'items', 'columns'}]}],
        'start': date or None, 'count': pages of each design, 'first_weekday': 0 Monday | 6 Sunday, 'papers': ['A4', 'Letter'], 'logo': path or ''}
Section types: lines, checks (printed items), table (columns), hours, week, month, grid (names down, days across).
Nothing is added that the client did not ask for, except the cover, the contents page and room for the date.
"""
import calendar
import datetime as dt
import os
import re

import order_files
import pdf_design
import pdf_themes
from pdf_book import Book

MAX_PAGES = 400
SPANS = {'day': 'Daily', 'week': 'Weekly', 'month': 'Monthly'}


def _box(section, first_weekday, year_month=None):
    kind, heading = section.get('type') or 'lines', str(section.get('heading') or '')
    items, columns = [str(i) for i in section.get('items') or []], [str(c) for c in section.get('columns') or []]
    if kind == 'checks':
        return max(1.6, .75 * max(len(items), 3)), ('checks', heading, items)
    if kind == 'table':
        shares = [2.2 if _wide(c) else 1.4 if len(c) > 10 else 1 for c in columns]
        return max(4.5, .8 * len(items) + 1.5), ('table', heading, columns, shares, [], 22, items)
    if kind == 'hours':
        start, end = section.get('from', 7), section.get('to', 20)
        return 6, ('table', heading or 'Hours', ['Time', 'Plan'], [1, 5], [], 20, [f'{h}:00' for h in range(start, end + 1)])
    if kind == 'week':
        return 6, ('week', first_weekday)
    if kind == 'month':
        return 6, ('month', first_weekday, year_month)
    if kind == 'grid':
        return max(3, .8 * max(len(items), 6)), ('grid', heading, items, section.get('days', 31), section.get('label', 'Name'))
    return max(1.3, .5 * int(section.get('count') or 0)), ('lines', heading)


def _wide(name):
    return any(w in name.lower() for w in ('note', 'what', 'name', 'task', 'work', 'comment', 'reason', 'description', 'address', 'done by', 'remark'))


def page_layout(sections, first_weekday=0, year_month=None):
    """Big boxes one below the other, short ones side by side, in the client's order."""
    boxes = [_box(s, first_weekday, year_month) for s in sections]
    rows, small = [], []

    def flush():
        while small:
            pair = [small.pop(0) for _ in range(min(2, len(small)))]
            rows.append(pair[0] if len(pair) == 1 else (max(w for w, _ in pair), ('cols', [(1, node) for _w, node in pair])))
    for weight, node in boxes:
        if node[0] in ('lines', 'checks') and weight < 5 and len(boxes) > 3:
            small.append((weight, node))
        else:
            flush()
            rows.append((weight, node))
    flush()
    return ('rows', rows or [(1, ('lines', 'Notes'))])


def _day(day):
    return f'{calendar.day_name[day.weekday()]}, {day.day} {calendar.month_name[day.month]} {day.year}'


def schedule(spec):
    """[(design number, heading, group, (year, month) or None)] of every page, in the order of the book."""
    start, count = spec.get('start'), max(1, int(spec.get('count') or 1))
    designs, out = spec['pages'], []
    dated = [i for i, p in enumerate(designs) if start and p.get('span') in SPANS]
    dated.sort(key=lambda i: ('month', 'week', 'day').index(designs[i]['span']))      # the month, then its weeks, then the days
    if dated:
        end = spec.get('end') or start + dt.timedelta(days=count - 1)
        day, first = start, True
        while day <= end:
            group = f'{calendar.month_name[day.month]} {day.year}'
            for i in dated:
                span = designs[i]['span']
                if span == 'month' and (first or day.day == 1):
                    out.append((i, group, group, (day.year, day.month)))
                elif span == 'week' and (first or day.weekday() == spec.get('first_weekday', 0)):
                    monday = day - dt.timedelta(days=(day.weekday() - spec.get('first_weekday', 0)) % 7)
                    last = monday + dt.timedelta(days=6)
                    out.append((i, f'{monday.day} {calendar.month_abbr[monday.month]} to {last.day} {calendar.month_abbr[last.month]} {last.year}', group, None))
                elif span == 'day':
                    out.append((i, _day(day), group, None))
            day, first = day + dt.timedelta(days=1), False
    for i, page in enumerate(designs):
        if i not in dated:
            out += [(i, '', page['title'], None)] * (min(12, count) if dated else count)
    return out


def count_pages(spec):
    return len(schedule(spec)) + 2


def build_pdf(path, spec, size, saver=False):
    """Writes one PDF. Returns {'pages': n, 'first': {design title: page number}}."""
    pdf_themes.register_themes_in_pdf_design()
    title, plan = ' '.join(str(spec['title']).split()), schedule(spec)
    if len(plan) + 2 > MAX_PAGES:
        raise ValueError(f'{len(plan) + 2} pages: at most {MAX_PAGES} fit into one book')
    texts = [title] + [str(v) for p in spec['pages'] for s in p['sections'] for v in [s.get('heading', '')] + list(s.get('items') or []) + list(s.get('columns') or [])]
    if not all(order_files.fits_pdf(t) for t in texts):
        raise ValueError('letters: our PDF font has only Western European letters')
    book = Book(size, title, spec.get('style') or 'ocean', saver=saver, footer=title[:70])
    first, seen, week0 = {}, set(), spec.get('first_weekday', 0)
    for number, heading, group, month in plan:
        design = spec['pages'][number]
        dated = bool(heading)
        name = heading or design['title']
        sub = '' if dated else {'week': 'Week from ____________________ to ____________________', 'month': 'Month: ______________________________'}.get(
            design.get('span'), 'Date: ______________________________')
        eyebrow = design['title'] if dated else ''
        area = book.page(name, sub, eyebrow, toc=False, group=group)
        page = len(book.pdf.pages) - 1
        first.setdefault(design['title'], page + 3)
        if (number, group) not in seen:
            seen.add((number, group))
            label = f"{design['title']}: {group}" if dated else design['title']
            book.entries.append((label, group if dated else 'Pages', page))
        book.draw(page_layout(design['sections'], week0, month), *area)
    logo = _logo(spec.get('logo'))
    inside = [p['title'] for p in spec['pages']][:6]
    facts = [f"{t}: {sum(1 for n, *_ in plan if spec['pages'][n]['title'] == t)} pages" for t in inside]
    if spec.get('start') and any(p.get('span') in SPANS for p in spec['pages']):
        facts.append(f"First day: {_day(spec['start'])}")
    if any(s.get('type') in ('week', 'month') for p in spec['pages'] for s in p['sections']) or any(p.get('span') == 'week' for p in spec['pages']) or spec.get('week_said'):
        facts.append('The week begins on ' + ('Sunday' if week0 == 6 else 'Monday'))
    label = 'Ink-saving copy' if saver else spec.get('label') or 'Planner'
    total = book.save(path, label, spec.get('tagline') or '', facts, subject=title)
    if logo is not None:
        _put_logo(path, logo, book)
    order_files.neutral(path)
    return {'pages': total, 'first': first}


def _logo(path):
    if not path:
        return None
    from PIL import Image
    try:
        with Image.open(path) as image:
            image.verify()
    except (OSError, SyntaxError, ValueError) as exc:
        raise ValueError('the logo file could not be opened: please send a PNG or JPG') from exc
    with Image.open(path) as image:
        image.load()
        picture = image.convert('RGBA')
    picture.thumbnail((700, 420))
    flat = Image.new('RGB', picture.size, '#FFFFFF')
    flat.paste(picture, mask=picture.split()[3])
    return flat


def _put_logo(path, logo, book):
    """The client's logo on a white card at the right side of the cover."""
    import pack_upgrade
    import sheet_guide
    wide = min(150.0, 90.0 * logo.width / logo.height)
    high = wide * logo.height / logo.width
    x, y = book.right - wide - 8, book.h - book.h * .44 + 16
    ops = (f'\nq 1 1 1 rg {x - 8:.1f} {y - 8:.1f} {wide + 16:.1f} {high + 16:.1f} re f Q '
           f'q {wide:.1f} 0 0 {high:.1f} {x:.1f} {y:.1f} cm /Logo Do Q\n').encode()
    with open(path, 'rb') as handle:
        doc = pack_upgrade.read_pdf(handle.read())
    _draw_behind(doc, doc['kids'][0], ops)
    with open(path, 'wb') as handle:
        handle.write(pack_upgrade.write_pdf(doc))
    sheet_guide.add_images(path, {'Logo': logo})     # last: the reader of our PDFs stops at packed pictures


def _draw_behind(doc, page, ops):
    """Add drawing commands behind the ones of a page."""
    number = int(re.search(rb'/Contents (\d+) 0 R', doc['objs'][page]).group(1))
    head, _, rest = doc['objs'][number].partition(b'stream\n')
    body = rest[:rest.rindex(b'\nendstream')] + ops
    head = re.sub(rb'/Length \d+', b'/Length %d' % len(body), head)
    doc['objs'][number] = head + b'stream\n' + body + b'\nendstream'


def build(folder, spec):
    """Every paper size, each also as an ink-saving copy. Returns (files, facts of the first file)."""
    base, files, facts = order_files.slug(spec['title'], 'planner'), [], None
    for saver in (False, True):
        for size in spec.get('papers') or ('A4', 'Letter'):
            name = f"{base}{'-ink-saving' if saver else ''}-{size}.pdf"
            made = build_pdf(os.path.join(folder, name), spec, size, saver)
            facts = facts or made
            files.append(name)
    return files, facts
