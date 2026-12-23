"""T1-E/G: made-up rows for the money workbooks (money_sheets designs): a real row-form Example tab and pictures of filled tabs.

The seven money builders describe their tabs for the engine only. plan(design, spec) reads such a design as a deep_sheets
plan, so the same believable, neutral sample rows and the same Example tab are used in every workbook we sell.
"""
from __future__ import annotations

import datetime as dt
import re

import money_sheets as ms

KINDS = {ms.DATE: 'date', ms.MONEY: 'money', ms.NUMBER: 'number'}
TYPED = ((r'\byear\b', None), (r'%|percent', 20), (r'months of|in months', 3), (r'monthly pay|each month', 150), (r'start date', 'start'))


def _amount(low, step, span):
    return lambda k, row, year: low + (k * step) % span


def _sample(design, tab, column, preset):
    """Made-up values that fit together: more income than bills, money taken out only now and then."""
    place, name = tab['name'].lower(), column['name'].lower()
    if 'override' in name:
        return lambda k, row, year: None
    if column['kind'] == ms.MONEY and not column['formula']:
        if 'income' in place:
            return _amount(1150, 53, 240)
        if name == 'taken out':
            return lambda k, row, year: 40 + 5 * (k % 4) if k % 6 == 5 else None
        if name in ('amount', 'budget') and re.search('expens|spend|bill', place):
            return _amount(18, 37, 120)
    if name == 'description' and 'bill' in place:
        bills = ('Rent', 'Electricity', 'Internet', 'Home insurance', 'Water', 'Car insurance', 'Phone')
        return lambda k, row, year: bills[k % 7]
    if design['format'] == 'job_application':
        role = ('Office assistant', 'Shop manager', 'Data clerk', 'Team lead', 'Receptionist', 'Buyer', 'Trainer')
        firm = ('Maple Studio', 'Harbor Lane Co', 'Bright Fern', 'Oak and Ivory', 'Lantern Works', 'Quiet River', 'Blue Gate')
        words = {'company': firm, 'role': role, 'job link': ('example.com/jobs/1', 'example.com/jobs/2', 'example.com/jobs/3'),
                 'contact name': ('Asha Vale', 'Noel Hart', 'Mira Stone', 'Theo Lane'), 'interview notes': ('Talked about daily tasks', 'Met the team', 'Asked about hours'),
                 'next step': ('Send thank-you note', 'Wait for the call', 'Prepare second talk'), 'status': ('Applied', 'Applied', 'Interview', 'No reply', 'Applied', 'Offer', 'Rejected')}.get(name)
        return (lambda k, row, year: words[k % len(words)]) if words else None
    if design['format'] == 'freelance_budget' and place == 'expenses':
        pick = {'type': ('Business', 'Personal', 'Personal', 'Personal'), 'category': ('Software', 'Groceries', 'Transport', 'Health'),
                'description': ('Design app', 'Weekly groceries', 'Bus card', 'Medicine')}.get(name)
        return (lambda k, row, year: pick[k % 4]) if pick else None
    return None


def _words(design, area):
    """The menu words of a range like Lists!$A$2:$A$9 when they stand in a form tab, else []."""
    found = re.fullmatch(r"'?([^'!]+)'?!\$?[A-Z]+\$?(\d+):\$?[A-Z]+\$?(\d+)", str(area or ''))
    tab = found and next((t for t in design['tabs'] if t['name'] == found[1] and t['type'] == 'form'), None)
    return [l[0] for l in tab['lines'][int(found[2]) - 1:int(found[3])] if l[0]] if tab else []


def plan(design, spec=None):
    """A deep_sheets plan of the table tabs, with sample settings for the form inputs."""
    import deep_sheets as deep
    import sheet_presets
    draft = {'name': design['title'], 'short_name': design['format'], 'listing': {'title': design['title']}, 'sheets': [
        {'name': t['name'], 'columns': [{'name': c['name']} for c in t['columns']]} for t in design['tabs'] if t['type'] == 'table']}
    topic, preset = sheet_presets.pick(draft)
    tabs = []
    for tab in design['tabs']:
        if tab['type'] != 'table':
            continue
        columns = []
        for i, c in enumerate(tab['columns']):
            raw = {'name': c['name'], 'type': KINDS.get(c['kind'], 'text'), 'options': c['options'] or _words(design, c['validation'])}
            made = deep._column(raw, tab['name'], preset, i == 0)
            made.kind, made.help = c['kind'], ''
            if c['formula']:
                made.formula = lambda r, f=c['formula']: f(r).lstrip('=')
            made.sample = _sample(design, tab, c, preset)
            columns.append(made)
        new = deep.Tab(tab['name'], columns, rows=tab['rows'])
        new.raw, new.made, new.conditions = {'columns': []}, {}, list(tab.get('conditions') or [])
        new.main = columns[0].role == 'text' or None
        tabs.append(new)
    homes = {deep.singular(t.columns[0].name): t for t in tabs if t.main}
    for new, tab in zip(tabs, [t for t in design['tabs'] if t['type'] == 'table']):
        for made, c in zip(new.columns, tab['columns']):
            area = re.match(r"'?([^'!]+)'?!\$?([A-Z]+)", str(c['validation'] or ''))
            home = next((t for t in tabs if area and t.name == area[1] and area[2] == 'A' and t.main), None) or homes.get(deep.singular(made.name))
            if home is not None and home is not new and not made.formula and not made.words:
                made.role, made.source = 'entity', home
    book = {'title': design['title'], 'preset': preset, 'topic': topic, 'tabs': tabs, 'year': deep.default_year(draft), 'typed': [], 'short_example': True}
    for tab in design['tabs']:
        for r, line in enumerate(tab['lines'] if tab['type'] == 'form' else [], 1):
            if line[1] == 'input' and tab['name'] != 'Dashboard':
                if len(line) > 2 and line[2]:
                    book['typed'].append((tab['name'], f'B{r}', line[2][0]))
                    continue
                for pattern, value in TYPED:
                    if re.search(pattern, line[0].lower()):
                        book['typed'].append((tab['name'], f'B{r}', dt.date(book['year'], 5, 1) if value == 'start' else value or book['year']))
                        break
    return book


def example_tab(design):
    import deep_sheets
    book = plan(design)
    return deep_sheets.example_tab(book) if book['tabs'] else None


def shots(design, path):
    """{tab name: picture} of the dashboard and the three preview tabs, filled with sample rows."""
    import sheet_picture
    book = sheet_picture.filled(path, plan(design))
    kinds = {t['name']: t for t in design['tabs']}
    rows = {'Dashboard': 30}
    for preview in design['previews']:
        tab = kinds[preview['tab']]
        rows[tab['name']] = 24 if tab['type'] == 'table' else min(26, len(tab.get('lines') or [0] * 26) + 1)
    return {name: sheet_picture.render(book, name, rows=count, scale=1.5) for name, count in rows.items() if name in kinds}
