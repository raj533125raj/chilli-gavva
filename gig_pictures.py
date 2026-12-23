"""U2-A-2: pictures for the gig pages (1280 x 769), made from really finished files of invented clients.

python gig_pictures.py writes docs/u2-gigs/<service>-1..3.jpg and docs/u2-gigs/samples/sample-1..6.jpg. Every sample says SAMPLE.
"""
import datetime as dt
import tempfile
from pathlib import Path

import gig_pages
import order_build
import order_check
import order_files
import order_read

SIZE = (1280, 769)
DAY = dt.date(2026, 12, 24)
INK, SOFT, GREY = '#1F2933', '#F4F6F8', '#52606D'
# Six invented clients: (service, short name, message)
CLIENTS = [
    ('sheet', 'Small candle shop', 'Hi! I sell handmade candles from home. I need a spreadsheet to track my orders: date, customer, item, quantity, price, shipping cost and status (new, packed, sent). '
     'Also one tab for stock that warns me when something is running low. I want to see my profit each month. I use Google Sheets.'),
    ('sheet', 'Piano teacher', 'hello i teach piano. need a google sheet: date, student, minutes, fee, paid. i forget who has not paid!! totals for each student please, colour green'),
    ('resume', 'Shop assistant', 'hi my name is Mira Stone and I live in Leeds. phone 555-0142, email name@example.com. I am working as a shop assistant at Greenway Market since 2022, where I serve about 90 customers a day '
     'and close the till. Before that I was a cashier at Corner Bakery from 2019 to 2022. I trained two new colleagues. I counted the stock every Friday. I went to Hillcrest School, finished in 2019. '
     'I speak English and Polish. I am good at mental arithmetic, till systems and complaints. I want to apply for team leader at Harbor Foods. A4 please'),
    ('resume', 'Warehouse worker', 'Theo Lane\nEmail: name@example.com\nPhone: 555-0143\nCity: Bristol\nJob I want: Warehouse supervisor at Northway Logistics\nWork experience:\n'
     'Warehouse worker, Quayside Storage, Bristol (2020 - now)\n- loaded eight vehicles a night\n- corrected storage places in the system on the same shift\n- showed 15 colleagues the new scanner\n'
     'Driver helper, Parcel desk (2018 - 2020)\n- delivered 60 parcels a day\nEducation:\nForklift licence, 2020\nSchool certificate, Easton School, 2017\nSkills: forklift, scanners, stock lists, first aid\nLanguages: English, Spanish'),
    ('planner', 'Dog walker', 'I walk dogs and need a printable log book with columns time, dog, route, minutes, notes. One page per day from 4 January 2027, for 60 days, A4. Called "Paws and Paths Walking Log". Week starts Monday.'),
    ('planner', 'Garden club', 'Can you make a printable garden planner, one page per week, starting 1 March 2027, with sections weather, planted, harvest, watering and to do? Also a month overview. US Letter please, called "Green Corner Garden Planner". 30 weeks.'),
]


def _one(job):
    number, folder = job
    service, name, message = CLIENTS[number - 1]
    order = order_read.read(message, DAY)
    place = Path(folder) / str(number)
    built = order_build.build(order, place, DAY)
    result = order_check.check(order, place, built, message)
    if order['service'] != service or not result['ok']:
        raise ValueError(f'sample {number} is not proven: ' + '; '.join(r['text'] for r in result['rows'] if not r['ok']))
    return (service, name, message), order, built, result, place


def finished(folder):
    """[(client, order, built, result, place)] of all six, built and proven."""
    return [_one((number, folder)) for number in range(1, len(CLIENTS) + 1)]


def _fonts():
    from money_sheets import _font
    return _font


def _wrap(draw, text, face, width):
    lines, line = [], ''
    for paragraph in text.split('\n'):
        for word in paragraph.split():
            trial = (line + ' ' + word).strip()
            if draw.textlength(trial, font=face) > width and line:
                lines.append(line)
                line = word
            else:
                line = trial
        lines.append(line)
        line = ''
    return lines


def _paste(canvas, image, box, top=False):
    """The whole picture inside the box (never cut), with a thin frame."""
    from PIL import Image, ImageDraw
    x0, y0, x1, y1 = box
    share = min((x1 - x0) / image.width, (y1 - y0) / image.height)
    size = (int(image.width * share), int(image.height * share))
    x, y = x0 + (x1 - x0 - size[0]) // 2, y0 if top else y0 + (y1 - y0 - size[1]) // 2
    draw = ImageDraw.Draw(canvas)
    draw.rectangle((x + 5, y + 6, x + size[0] + 5, y + size[1] + 6), fill='#D5DBE1')
    canvas.paste(image.convert('RGB').resize(size, Image.LANCZOS), (x, y))
    draw.rectangle((x, y, x + size[0], y + size[1]), outline='#B8C2CC', width=1)


ACCENT = {'sheet': '#1E3A8A', 'resume': '#1E5A7A', 'planner': '#005F73'}


def _canvas(service, title, sub=''):
    from PIL import Image, ImageDraw
    font = _fonts()
    canvas = Image.new('RGB', SIZE, SOFT)
    draw = ImageDraw.Draw(canvas)
    draw.rectangle((0, 0, SIZE[0], 112), fill=ACCENT[service])
    draw.text((36, 18), title, font=font(40, True), fill='#FFFFFF')
    draw.text((38, 72), sub, font=font(22), fill='#FFFFFF')
    return canvas, draw, font


def _sheet_views(made, dashboard=(30, None), rows=13):
    import sheet_picture
    sheet = made[3]['sheet']
    log = next(t.name for t in sheet.plan['tabs'] if t.kind == 'log')
    return (sheet_picture.render(sheet.full, 'Dashboard', rows=dashboard[0], scale=1.6, headings=False, tab_bar=False),
            sheet_picture.render(sheet.full, log, rows=rows, scale=1.8, headings=False))


def _pages(made, count=3, width=900):
    _client, order, built, _result, place = made
    if order['service'] == 'planner':
        return order_files.pdf_pages(place / next(f for f in built['files'] if 'ink-saving' not in f), list(range(1, count + 1)), width)
    names = [f for f in built['files'] if f.endswith('.pdf')]
    return [page for name in names[:count] for page in order_files.pdf_pages(place / name, [1], width)]


def _letter_crop(page, share=.62):
    """The written part of a page: a short resume leaves the lower part white."""
    return page.crop((0, 0, page.width, int(page.height * share)))


def hero(service, made):
    titles = {'sheet': ('Your spreadsheet, built for you', 'Your columns, your words, a dashboard that adds up by itself'),
              'resume': ('A clean resume from your own facts', 'Two layouts and a cover letter, in Word and PDF'),
              'planner': ('A planner or log book with your sections', 'Your title, your boxes, ready to print')}
    canvas, _draw, _font = _canvas(service, *titles[service])
    if service == 'sheet':
        board, log = _sheet_views(made)
        _paste(canvas, board, (36, 140, 850, 745), top=True)
        _paste(canvas, log.crop((0, 0, int(log.width * .62), log.height)), (640, 440, 1250, 745))
    else:
        pages = _pages(made)
        wide = 392
        for n, page in enumerate(pages[:3]):
            _paste(canvas, _letter_crop(page, .8) if service == 'resume' else page, (36 + n * (wide + 16), 136, 36 + n * (wide + 16) + wide, 748), top=service == 'resume')
    return canvas


def inside(service, made):
    """What the client gets: five short lines beside one big picture."""
    points = {'sheet': ('What is in the file', ['Tabs and columns with your words', 'Menus instead of typing', 'Totals and profit for every month', 'Low stock and late dates turn red', 'Opens without macros or password']),
              'resume': ('What you get', ['Every line from your own facts', 'One column, normal headings', 'Word file you can change', 'PDF file to send', 'Missing facts? I ask, never guess']),
              'planner': ('What you get', ['Your title and your logo', 'Pages with your own columns', 'Dates from the day you choose', 'A4 and US Letter', 'A second copy that saves ink'])}
    title, lines = points[service]
    canvas, draw, font = _canvas(service, title, gig_pages.by_service(service)['name'])
    y = 190
    for line in lines:
        draw.ellipse((40, y + 5, 62, y + 27), fill=ACCENT[service])
        draw.line((45, y + 16, 50, y + 21, 58, y + 11), fill='#FFFFFF', width=3, joint='curve')
        for part in _wrap(draw, line, font(27), 380):
            draw.text((78, y - 1), part, font=font(27), fill=INK)
            y += 36
        y += 34
    if service == 'sheet':
        _paste(canvas, _sheet_views(made, (34, None))[0], (490, 140, 1250, 745))
    elif service == 'resume':
        _paste(canvas, _letter_crop(_pages(made)[1], .8), (520, 136, 1230, 750))
    else:
        pages = _pages(made, 5)
        _paste(canvas, pages[2], (480, 136, 860, 750))
        _paste(canvas, pages[1], (875, 136, 1255, 750))
    return canvas


def before_after(service, made, number=0):
    """Left the message of an invented client, right the finished file."""
    (_service, name, message), order, _built, result, _place = made
    canvas, draw, font = _canvas(service, 'Before and after', f'SAMPLE {number or ""}: {name} (invented client)'.replace('  ', ' ').replace(' :', ':'))
    draw.text((36, 128), 'BEFORE: the message', font=font(20, True), fill=GREY)
    draw.text((492, 128), 'AFTER: the finished file', font=font(20, True), fill=GREY)
    for size in range(23, 14, -1):
        lines = _wrap(draw, message, font(size), 392)
        if len(lines) * size * 1.4 <= 555:
            break
    draw.rounded_rectangle((36, 160, 464, 742), 14, fill='#FFFFFF', outline='#C9D1D8', width=2)
    for n, line in enumerate(lines):
        draw.text((54, 174 + n * size * 1.4), line, font=font(size), fill=INK)
    if service == 'sheet':
        board, log = _sheet_views(made, rows=9)
        _paste(canvas, board, (492, 160, 1250, 570), top=True)
        _paste(canvas, log, (492, 585, 1250, 745))
    elif service == 'resume':
        pages = _pages(made)
        _paste(canvas, _letter_crop(pages[2], .56), (702, 338, 1250, 745))
        _paste(canvas, _letter_crop(pages[0], .56), (492, 160, 1000, 560), top=True)
    else:
        pages = _pages(made, 3)
        _paste(canvas, pages[0], (492, 160, 864, 745), top=True)
        _paste(canvas, pages[2], (880, 160, 1252, 745), top=True)
    good = len(result['rows'])
    draw.rounded_rectangle((980, 34, 1244, 80), 10, fill='#FFFFFF')
    draw.text((998, 44), f'{good} of {good} points OK', font=font(22, True), fill='#2F6B3C')
    return canvas


def save(canvas, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    for quality in (88, 80, 70):
        canvas.save(path, quality=quality, optimize=True)
        if path.stat().st_size < 400_000:
            return path
    return path


def write(folder=gig_pages.FOLDER):
    folder, out = Path(folder), []
    with tempfile.TemporaryDirectory() as temp:
        done = finished(temp)
        for service in ('sheet', 'resume', 'planner'):
            first, second = [m for m in done if m[0][0] == service]
            slug = gig_pages.by_service(service)['slug']
            out += [save(hero(service, first), folder / f'{slug}-1.jpg'), save(inside(service, second if service != 'sheet' else first), folder / f'{slug}-2.jpg'),
                    save(before_after(service, first), folder / f'{slug}-3.jpg')]
        for number, made in enumerate(done, 1):
            out.append(save(before_after(made[0][0], made, number), folder / 'samples' / f'sample-{number}.jpg'))
    return out


if __name__ == '__main__':
    for name in write():
        print(name.name, name.stat().st_size // 1000, 'KB')
