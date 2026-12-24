"""U5-H: everything to put our workspace pack on the shelf of the Notion marketplace. Nothing is uploaded from here.

page(kind) -> title, category, short text, full text, inside, honest line; problems(page) -> what breaks the marketplace
rules we read on 24 Dec 2026 (docs/NOTION-SHELF-TENGLISH.md has the addresses); pictures(kind, folder) -> 3 pictures of
the pack's real tables. Marketplace screenshots must show the real template: the owner takes those after the import.
"""
import re
from pathlib import Path

import deep_notion
import notion_systems

# kind -> (title, marketplace category, who it is for, the first picture's line)
SHELF = {
    'student': ('Semester Planner: Courses, Assignments, Exams', 'Student Life', 'students who want one place for a whole term', 'One place for a whole term'),
    'client': ('Client Workspace: Projects, Tasks, Talks', 'Project Management', 'freelancers and small teams who look after several clients', 'From the first talk to the thank-you note'),
    'content': ('Content Planner: Topics, Ideas, Posts', 'Marketing', 'people who publish posts and lose their ideas on the way', 'From a rough idea to a finished post'),
    'general': ('Home Base: Areas, Projects, Tasks, Notes', 'Personal Productivity', 'people who want one calm list for daily life', 'Daily life in one place'),
}
HAND = ('How it is set up: you import pages and tables from files. Property types, views and links between the tables are set by hand, '
        'step by step, with a help page for each table. Plan a few minutes for each table.')
BANNED = re.compile(r'\b(official|endorsed|recommended by|partner of|certified|best|#1|number one|coupon|discount|promo code|sale ends|guarantee\w*|unlimited)\b', re.I)


def tables(kind):
    return deep_notion.tables_for({'name': SHELF[kind][0], 'short_name': kind, 'databases': [], 'pages': [],
                                   'listing': {'title': SHELF[kind][0]}, 'format': 'notion'} if kind == 'general' else
                                  {'name': {'student': 'Student Semester', 'client': 'Client Projects', 'content': 'Content Plan'}[kind], 'short_name': kind,
                                   'databases': [], 'pages': [], 'listing': {'title': SHELF[kind][0]}, 'format': 'notion'})


def page(kind):
    title, category, who, _line = SHELF[kind]
    system, found = notion_systems.SYSTEMS[kind], tables(kind)
    inside = [f"{t['name']}: {t['use']}" for t in found]
    full = '\n'.join([f'A workspace for {who}.', '', system['intro'], '', 'What is inside'] + ['- ' + i for i in inside]
                     + ['- A start page, a weekly routine, a monthly review and a page with questions and answers', f"- {min(len(t['rows']) for t in found)} example lines in every table, ready to delete",
                        '', 'A quick week with it'] + [f'{n}. {s}' for n, s in enumerate(system['routine'], 1)] + ['', HAND, '', 'All names in the example lines are invented.'])
    return dict(kind=kind, title=title, category=category, short=f'Pages and {len(found)} tables for {who}.', full=full, inside=inside, honest=HAND, language='English')


def problems(sheet):
    """Reasons against submitting this text (empty = good)."""
    import secret_guard
    import sell_ready
    text = '\n'.join((sheet['title'], sheet['short'], sheet['full']))
    out = []
    if BANNED.search(text):
        out.append('word: ' + BANNED.search(text)[0])
    if sell_ready.check_money_text(text) or secret_guard.scan_text(text):
        out.append('money or private data')
    if re.search(r'https?://|www\.|gumroad', text, re.I):
        out.append('link or shop name in the text')
    if HAND not in sheet['full']:
        out.append('the line about setting it up by hand is missing')
    if re.search(r'one[- ]click|ready[- ]made links|automatic', text, re.I):
        out.append('promises more than the files do')
    if len(sheet['short'].split()) > 25 or len(sheet['title']) > 60:
        out.append('title or short text too long')
    return out


def _table_picture(kind, table, headline, target):
    """1280x720: a headline and the first lines of one real table, never a cell cut in the middle of a word."""
    from PIL import Image, ImageDraw
    import mockups
    import shop_pictures
    image = Image.new('RGB', (1280, 720), '#f4f1e8')
    draw = ImageDraw.Draw(image)
    lines, font = mockups.fit(headline, 'bold', 54, 34, 1160, 1)
    mockups.draw_text(draw, (60, 44), lines[0], font, '#1d2b2a')
    mockups.draw_text(draw, (60, 116), f"{table['name']}: {table['use']}", mockups.fit(f"{table['name']}: {table['use']}", 'regular', 26, 18, 1160, 1)[1], '#43524e')
    keep = [i for i in range(len(table['columns']))][:5]
    widths = [300 if i == 0 else 860 // (len(keep) - 1) for i in keep]
    draw.rounded_rectangle((60, 176, 1220, 670), 14, fill='#ffffff', outline='#cfd8d2', width=2)
    head, cell = mockups.font('bold', 21), mockups.font('regular', 20)
    rows = [[c[0] for c in table['columns']]] + table['rows'][:7]
    for r, row in enumerate(rows):
        top, left = 178 + r * 61, 62
        if r == 0:
            draw.rectangle((62, 178, 1218, 238), fill='#175749')
        else:
            draw.line((62, top, 1218, top), fill='#e4e6df', width=1)
        for i, width in zip(keep, widths):
            f = head if r == 0 else cell
            text = mockups.wrap(str(row[i]), f, width - 24)
            for n, line in enumerate(text[:2]):
                more = '…' if n == 1 and len(text) > 2 else ''
                mockups.draw_text(draw, (left + 12, top + (18 if len(text) == 1 else 6) + n * 25), line + more, f, '#ffffff' if r == 0 else '#1d2b2a')
            left += width
    return shop_pictures.save(image, target)


def pictures(kind, folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    found = tables(kind)
    heads = (SHELF[kind][3], 'Every line has its place', 'Small steps, one list')
    return [_table_picture(kind, t, head, folder / f'notion-{kind}-{n}.png') for n, (t, head) in enumerate(zip(found, heads), 1)]
