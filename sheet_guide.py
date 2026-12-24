"""T1-B-6: the short PDF guide of a deep workbook, in A4 and Letter, with real pictures of its own tabs.

write(folder, workbook, plan, accent) -> file names. The pictures are drawn by sheet_picture from the finished workbook
with made-up sample rows; the workbook itself stays empty. Text and fonts come from the pdf_design writer.
"""
from __future__ import annotations

import re
import zlib
from pathlib import Path

import pack_upgrade
import pdf_design
import sheet_picture

MARGIN = 40


def _image_object(image):
    """A Pillow picture as a small, sharp PDF image (64 colours, no quality loss from JPEG)."""
    flat = image.convert('RGB').quantize(64, dither=0)
    palette = bytes(flat.getpalette()[:64 * 3]).ljust(192, b'\0')
    data = zlib.compress(flat.tobytes(), 9)
    return (b'<< /Type /XObject /Subtype /Image /Width %d /Height %d /ColorSpace [/Indexed /DeviceRGB 63 <%s>] /BitsPerComponent 8 '
            b'/Filter /FlateDecode /Length %d >>\nstream\n' % (flat.width, flat.height, palette.hex().encode(), len(data)) + data + b'\nendstream')


def add_images(path, images):
    """Put {name: Pillow picture} into the page resources of a PDF made by pdf_design."""
    doc = pack_upgrade.read_pdf(Path(path).read_bytes())
    names = b''
    for name, image in images.items():
        number = max(doc['objs']) + 1
        doc['objs'][number] = _image_object(image)
        names += b'/%s %d 0 R ' % (name.encode(), number)
    for kid in doc['kids']:
        doc['objs'][kid] = doc['objs'][kid].replace(b'/Resources << ', b'/Resources << /XObject << ' + names + b'>> ', 1)
    Path(path).write_bytes(pack_upgrade.write_pdf(doc))


def pictures(workbook, plan):
    """[(tab name, picture)]: dashboard, the first two log tabs, a calculated tab, settings."""
    open_book = sheet_picture.filled(workbook, plan)
    logs = [t for t in plan['tabs'] if t.kind == 'log' and t.raw][:2]
    results = [t for t in plan['tabs'] if t.kind != 'log'][:1]
    out = [('Dashboard', sheet_picture.render(open_book, 'Dashboard', rows=38, scale=1.25))]
    for tab in logs:
        out.append((tab.name, sheet_picture.render(open_book, tab.name, rows=16, scale=1.4)))
    for tab in results:
        out.append((tab.name, sheet_picture.render(open_book, tab.name, rows=min(tab.top, 15), scale=1.4)))
    out.append(('Settings', sheet_picture.render(open_book, 'Settings', rows=20, scale=1.4)))
    return out


def write(folder, workbook, plan, accent, style='A'):
    folder, shots = Path(folder), pictures(Path(folder) / workbook, plan)
    base = Path(workbook).stem
    names = []
    for size in ('A4', 'Letter'):
        name = f'{base}-guide-{size}.pdf'
        _guide(folder / name, plan, shots, accent, size, style)
        names.append(name)
    return names


def _guide(path, plan, shots, accent, size, style):
    import deep_sheets
    import pdf_themes
    pdf_themes.register_themes_in_pdf_design()
    title = deep_sheets.clean_title(plan['title'])
    pdf = pdf_design.Pdf(size, f'{title} · quick guide · {size}', style)
    pdf.auto_notes = False
    width = pdf.w - 2 * MARGIN
    state = {'y': 0}

    def page(heading, sub):
        pdf.new_page()
        pdf.fill(0, pdf.h - 84, pdf.w, 84, accent)
        lines, big = pdf_design.fit_text(heading, 22, width, bold=True, max_lines=1, min_size=13)
        pdf.text(MARGIN, pdf.h - 44, lines[0], big, bold=True, color='#FFFFFF')
        pdf.text(MARGIN, pdf.h - 66, sub, 10.5, color='#FFFFFF')
        state['y'] = pdf.h - 112

    def words(text, size_=10.5, bold=False, gap=4):
        for line in pdf_design.wrap_text(text, size_, width, bold):
            pdf.text(MARGIN, state['y'], line, size_, bold=bold, color='#1F2933')
            state['y'] -= size_ * 1.42
        state['y'] -= gap

    def shot(index, limit):
        name, image = shots[index]
        wide = min(width, limit * image.width / image.height)
        high = wide * image.height / image.width
        x, y = MARGIN, state['y'] - high + 8
        pdf.pages[-1].append(f'q {wide:.1f} 0 0 {high:.1f} {x:.1f} {y:.1f} cm /Im{index} Do Q')
        pdf.rect(x, y, wide, high, color='#C9D1D8', width=.6)
        state['y'] = y - 20
    page(title, 'Quick guide: start here')
    for step in deep_sheets.start_steps(plan):
        words(step)
    state['y'] -= 4
    words('Your Dashboard, shown with made-up sample rows', 11.5, True)
    shot(0, state['y'] - 80)
    words('Choose a month in the yellow cell. The cards, the table and the charts change by themselves.', gap=0)
    logs = [i for i, (name, _) in enumerate(shots) if i and any(t.name == name and t.kind == 'log' for t in plan['tabs'])]
    rest = [i for i in range(len(shots) - 1, 0, -1) if i not in logs]
    room = 0                                          # a picture starts a new page only when the last page is well filled
    for i in logs + rest:
        name, image = shots[i]
        if room < 250:
            if i in logs:
                page('Fill your tabs', 'You type in the pale blue cells. Grey cells are formulas.')
            else:
                page('Settings and results', 'Change the words once. Every menu and summary follows.')
        words(f'{name}: 300 ready rows' if i in logs else f'{name}: year, first month, warning days and your menu words'
              if name == 'Settings' else f'{name}: filled in by formulas', 11.5, True)
        shot(i, min(state['y'] - 70, 290))
        room = state['y'] - 60
    if room < 250:
        page('What every column does', 'The same list is on the Instructions tab.')
    else:
        words('What every column does', 14, True)
    for tab in plan['tabs']:
        if state['y'] < 130:
            page('What every column does', 'Continued')
        words(f'{tab.name} ({"you type" if tab.kind == "log" else "formulas"})', 11.5, True, 2)
        for column in tab.columns:
            if state['y'] < 78:
                page('What every column does', 'Continued')
            pdf.text(MARGIN + 6, state['y'], column.name, 9.5, bold=True, color='#1F2933')
            for line in pdf_design.wrap_text(column.help or 'Your own words.', 9.5, width - 160) or ['']:
                pdf.text(MARGIN + 160, state['y'], line, 9.5, color='#1F2933')
                state['y'] -= 13
            state['y'] -= 1.5
        state['y'] -= 10
    import next_step                                  # U6-D-1: one line about the next pack, only when the owner switched it on
    sentence, link = next_step.for_spec(dict(plan.get('spec') or {}, title=title))
    if sentence:
        if state['y'] < 130:
            page('One more thing', 'After this workbook')
        words('Next', 14, True)
        words(sentence, 10.5, gap=2)
        words(link, 9.5)
        state['y'] -= 6
    if state['y'] > 300:                              # the rest of the last page is used for help, never left empty
        words('Five minutes a week', 14, True)
        for line in ('1. Add the new rows of the week, one line each.', '2. Change the status of everything that is finished.',
                     '3. Open the Dashboard and look at the red and yellow marks first.', '4. Save the file, and keep one copy in another place.'):
            words(line, 10.5, gap=2)
        state['y'] -= 10
        words('When something looks wrong', 14, True)
        for line in ('A total stays at zero: check that the date is a real date and lies in the year on the Settings tab.',
                     'A row is not counted: the name must be the same in both tabs, so choose it from the menu.',
                     'A formula is gone: copy the cell above it and paste it into the empty grey cell.',
                     'You see #### in a cell: make the column a little wider.'):
            words(line, 10.5, gap=2)
    if state['y'] > 200:                              # and what is left are lines for the buyer's own notes
        state['y'] -= 10
        words('My notes', 14, True)
        state['y'] -= 12
        while state['y'] > 84:                        # stays clear of the footer
            pdf.fill(MARGIN, state['y'], width, .7, '#C9D1D8')
            state['y'] -= 24
    outlines = []
    for number, ops in enumerate(pdf.pages):
        found = next((re.search(r'Td \((.*)\) Tj', op) for op in ops if ' /F2 ' in op or 'BT /F2' in op), None)
        if found and (not outlines or outlines[-1][0] != found[1]):
            outlines.append((found[1].replace('\\', ''), number))
    pdf.save(str(path), title, meta={'Title': title + ' quick guide', 'Author': 'Chilli Gavva', 'Subject': 'Quick guide', 'Keywords': [],
                                     'Creator': 'Chilli Gavva robot'}, outlines=outlines)
    add_images(path, {f'Im{i}': image for i, (_, image) in enumerate(shots)})
