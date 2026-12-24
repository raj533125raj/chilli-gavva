"""U2-C/D/E: the requirement list -> finished files.

build(order, folder, today=None, logo='', table=None) -> {'files': [...], 'seconds': n, 'facts': {...}}
A spreadsheet goes through deep_sheets (linked tabs, menus, calculated columns, dashboard, guide). The client's own words are
the tab and column names: the plan is made with the English meaning and named with his words at the end.
read_table(path) reads a client's CSV or XLSX; its columns become the start of the workbook and its rows can move in.
"""
import csv
import datetime as dt
import io
import os
import re
import shutil
import tempfile
import time
import zipfile
from pathlib import Path

import order_files

MAX_ROWS, MAX_FILE = 950, 2 * 1024 * 1024
MAX_LONG = 1000                                       # rows of a long tab: more would make the file slow
COLOURS = {'blue': '#1E5A9A', 'green': '#2F6B3C', 'red': '#A32626', 'orange': '#B45309', 'purple': '#6B3FA0', 'pink': '#A8326B', 'black': '#22272E',
           'teal': '#0F6B6B', 'brown': '#6B4423', 'grey': '#4B5563', 'gray': '#4B5563'}
RESERVED = {'start here', 'instructions', 'dashboard', 'settings', 'example', 'examples', 'lists'}


# ---- a client's own file -------------------------------------------------------------------------------------
def _cell_text(value):
    if value is None:
        return ''
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def _csv_rows(data):
    for code in ('utf-8-sig', 'cp1252'):
        try:
            text = data.decode(code)
            break
        except UnicodeDecodeError:
            continue
    head = text[:4000]
    mark = max(',;\t', key=head.count)
    return [[_cell_text(v) for v in row] for row in csv.reader(io.StringIO(text), delimiter=mark)]


def _xlsx_rows(path):
    import sheet_check
    book = sheet_check.Book(path)
    sheet = next(iter(book.sheets))
    grid = {}
    for (name, ref), cell in book.cells.items():
        if name == sheet:
            col, row = sheet_check.split_ref(ref)
            value = cell['value']
            if value not in (None, '') and book.is_date(cell) and isinstance(value, (int, float)):
                value = (book.epoch + dt.timedelta(days=int(value))).isoformat()
            grid[row, col] = _cell_text(value)
    if not grid:
        return []
    return [[grid.get((r, c), '') for c in range(1, max(c for _r, c in grid) + 1)] for r in range(1, min(max(r for r, _c in grid), 5000) + 1)]


def _day(text, month_first=False):
    for form in ((('%m/%d/%Y', '%m-%d-%Y', '%m/%d/%y') if month_first else ()) + ('%Y-%m-%d', '%d/%m/%Y', '%d.%m.%Y', '%d-%m-%Y', '%Y/%m/%d', '%d %b %Y', '%d %B %Y', '%d/%m/%y', '%B %d, %Y', '%b %d, %Y')):
        try:
            return dt.datetime.strptime(text, form).date()
        except ValueError:
            continue
    return None


def _month_first(values):
    """True for 12/25/2026, False for 25/12/2026, None when every date could be both."""
    pairs = [(int(m[1]), int(m[2])) for m in (re.match(r'(\d{1,2})[/-](\d{1,2})[/-]\d{2,4}$', v) for v in values) if m]
    if not pairs or any(a > 12 for a, _b in pairs):
        return False
    return True if any(b > 12 for _a, b in pairs) else None


def _number(text):
    plain = re.sub(r'[^\d.,-]', '', text)
    if not re.search(r'\d', plain) or re.search(r'[^\W\d_]{2,}', text):
        return None
    if re.fullmatch(r'-?\d{1,3}(?:\.\d{3})+,\d+|-?\d+,\d{1,2}', plain):
        plain = plain.replace('.', '').replace(',', '.')
    try:
        return float(plain.replace(',', ''))
    except ValueError:
        return None


def read_table(path):
    """{'columns': [{'name','type'}], 'rows': [[...]], 'problem': ''} of the first table in a client's file."""
    path = Path(path)
    if path.stat().st_size > MAX_FILE:
        return {'columns': [], 'rows': [], 'problem': 'The file is bigger than 2 MB.'}
    try:
        if path.suffix.lower() == '.xlsx':
            with zipfile.ZipFile(path) as archive:           # a small file that unpacks to a giant one is not opened
                if sum(i.file_size for i in archive.infolist()) > 30 * MAX_FILE:
                    return {'columns': [], 'rows': [], 'problem': 'The file is too big inside.'}
            rows = _xlsx_rows(path)
        elif path.suffix.lower() in ('.csv', '.tsv', '.txt'):
            rows = _csv_rows(path.read_bytes())
        else:
            return {'columns': [], 'rows': [], 'problem': 'Please send a CSV or XLSX file.'}
    except (OSError, ValueError, KeyError, SyntaxError, zipfile.BadZipFile, csv.Error, UnboundLocalError):
        return {'columns': [], 'rows': [], 'problem': 'The file could not be opened.'}
    rows = [r for r in rows if any(r)]
    top = next((i for i, r in enumerate(rows[:12]) if sum(bool(v) for v in r) >= 2 and all(_number(v) is None for v in r if v)), None)
    if top is None:
        return {'columns': [], 'rows': [], 'problem': 'No line with column names was found.'}
    places = [i for i, v in enumerate(rows[top]) if v][:15]
    columns, body = [], rows[top + 1:]
    for i in places:
        values = [r[i] for r in body[:200] if i < len(r) and r[i]]
        kind, order = '', _month_first(values)
        if values and sum(_day(v, bool(order)) is not None for v in values) >= .8 * len(values):
            kind = 'date'
        elif values and sum(_number(v) is not None for v in values) >= .8 * len(values):
            import order_read
            kind = order_read._kind(rows[top][i]) or ('money' if any(re.search(r'[€£$₹]|[.,]\d\d$', v) for v in values) else 'number')
            kind = 'number' if kind == 'date' else kind
        columns.append({'name': ' '.join(rows[top][i].split())[:34], 'type': kind, 'month_first': bool(order), 'unsure': kind == 'date' and order is None})
    return {'columns': columns, 'rows': [[r[i] if i < len(r) else '' for i in places] for r in body], 'problem': ''}


def use_table(order, table):
    """The columns of the client's file become the main tab of his order. Columns he named in the message stay."""
    import order_read
    tabs = order['spec'].setdefault('tabs', [])
    if not tabs:
        tabs.append({'name': 'My List', 'en': 'My List', 'columns': [], 'ours': True, 'base': ''})
    main = tabs[0]
    mine = [{'name': c['name'], 'en': c['name'], 'type': c['type'], 'options': [], 'ours': False} for c in table['columns']]
    names = {c['name'].lower() for c in mine}
    main['columns'] = (mine + [c for c in main['columns'] if not c['ours'] and c['name'].lower() not in names and c['en'].lower() not in names])[:order_read.MAX_COLUMNS]
    kept = [r for r in order['reqs'] if not (r['kind'] in ('column', 'file') and r.get('tab') == main['name'])]
    at = next((i + 1 for i, r in enumerate(kept) if r['kind'] == 'tab' and r['tab'] == main['name']), 0)
    fresh = [{'kind': 'column', 'text': f'{main["name"]}: column "{c["name"]}"', 'tab': main['name'], 'column': c['name'], 'options': c['options']} for c in main['columns']]
    rows = min(len(table['rows']), MAX_ROWS)
    if len(table['rows']) > 250:                              # room for his rows and for new ones
        order['spec']['rows'] = max(order['spec'].get('rows') or 0, rows + 50)
    if len(table['rows']) > MAX_ROWS:
        kept.append({'kind': 'other', 'text': f'Your file has {len(table["rows"])} rows, one tab holds {MAX_ROWS}: which rows should move in?'})
    unsure = next((c['name'] for c in table['columns'] if c.get('unsure')), '')
    if unsure:
        order['questions'] = [f'In your column "{unsure}": is 03/04 the 3rd of April or March 4? I read it as the 3rd of April.'] + order['questions'][:4]
    order['questions'] = [q for q in order['questions'] if 'old list' not in q and not q.startswith('Which columns do you need')]
    if rows:
        fresh.append({'kind': 'file', 'text': f'Your {rows} rows are in the tab "{main["name"]}"', 'tab': main['name'], 'rows': rows})
    if not at:
        kept.insert(0, {'kind': 'tab', 'text': f'A tab "{main["name"]}"', 'tab': main['name']})
        at = 1
    order['reqs'] = kept[:at] + fresh + kept[at:]
    for n, req in enumerate(order['reqs'], 1):
        req['n'] = n
    return order


# ---- spreadsheets ----------------------------------------------------------------------------------------------
def _unique(names):
    seen, out = set(), []
    for name in names:
        new, k = name, 2
        while new.lower() in seen:
            new, k = f'{name} {k}', k + 1
        seen.add(new.lower())
        out.append(new)
    return out


def _safe_tab(name):
    name = re.sub(r"[\[\]:*?/\\']", ' ', name).strip()[:31] or 'List'
    return name + ' List' if name.lower() in RESERVED else name


def sheet_spec(order):
    """The draft that deep_sheets understands (English meaning), and the names to give at the end."""
    spec = order['spec']
    sheets, names = [], {}
    tabs = [t for t in spec['tabs'] if t['columns']]
    english = _unique([_safe_tab(t['en']) for t in tabs])
    own = _unique([_safe_tab(t['name']) for t in tabs])
    for tab, en, name in zip(tabs, english, own):
        columns = _unique([c['en'] for c in tab['columns']])
        shown = _unique([c['name'] for c in tab['columns']])
        names[en] = (name, dict(zip(columns, shown)))
        sheets.append({'name': en, 'columns': [{'name': c, 'type': raw['type'] or 'text', 'options': list(raw['options'])} for c, raw in zip(columns, tab['columns'])], 'rows': []})
    import order_words_lists
    topic = order_words_lists.SHEET_TOPICS.get(spec.get('topic'), ('', spec['title']))[1]
    title = spec['title'][:60]
    return {'name': f'{topic}: {title}' if topic and topic.lower() not in title.lower() else title, 'short_name': order_files.slug(title, 'workbook'), 'kind': 'sheets',
            'niche': 'Budget Sheets Agent', 'instructions': [], 'listing': {'title': title, 'buyer': 'the person who ordered it'}, 'sheets': sheets,
            'locale': 'in' if spec.get('day_first') else 'us'}, names


IN_TABS = r'(?i)income|orders?|sales?|invoices?|\brent$|lessons|bookings|appointments|members|donations|salary'


def _drop(tab, column):
    """Takes a column out of a planned tab; the colour rules move with the columns that stand behind it."""
    import deep_sheets as ds
    place = tab.columns.index(column)
    gone, last = ds._col(place), len(tab.columns)
    new = {ds._col(i): ds._col(i - 1) for i in range(place + 1, last)}
    ref = re.compile(r'(?<![A-Za-z$"])(\$?)([A-Z]{1,2})(?=\$?\d)')
    move = lambda text: ref.sub(lambda m: m[1] + new.get(m[2], m[2]), text)
    tab.conditions = [(move(cells), move(rule), *rest) for cells, rule, *rest in tab.conditions if gone not in {m[2] for m in ref.finditer(cells + ' ' + rule)}]
    tab.columns.remove(column)


def _right_numbers(book, order):
    """What a custom order needs beyond the general plan: the sums a client means, never a near miss."""
    import deep_sheets as ds
    import money_sheets as ms
    kinds = {r['kind'] for r in order['reqs']}
    logs = [t for t in book['tabs'] if t.kind == 'log']

    def value(tab):                                           # what one row of a tab is worth: quantity x price, else its price or amount
        return tab.made.get('line_total') or next((c for c in tab.columns if c.role == 'money' and not c.formula and c.tag in ('amount', 'price', 'total', 'planned')), None) \
            or next((c for c in tab.columns if c.role == 'money' and not c.formula), None)
    asked = {(_safe_tab(t['en']).lower(), c['en'].lower()) for t in order['spec']['tabs'] for c in t['columns']}
    for tab in logs:                                          # a column nobody asked for is not in a custom file
        extra = next((c for c in tab.columns if c.added and c.role == 'category' and (tab.name.lower(), c.name.lower()) not in asked), None)
        if extra is not None:
            _drop(tab, extra)
            if not any(getattr(c, 'list', None) == extra.list for t in logs for c in t.columns):
                book['lists'].items[extra.list][:] = ['Spare list', [], None]
    for tab in logs:
        running = tab.made.get('running')
        if running is not None and running.added and 'line_total' in tab.made:      # it would add up single prices, not line totals
            _drop(tab, running)
            del tab.made['running']
        for key in [k for k in tab.made if k.startswith(('sum ', 'count '))]:       # 'Orders Total' of a customer
            other = next((t for t in logs if t.name == key.split(' ', 1)[1]), None)
            worth = value(other) if other else None
            link = other.links.get(tab.name) if other else None
            if worth is None or link is None:
                continue
            made = tab.made[key]
            made.kind, made.name = ms.MONEY, f'{other.name} Total' if made.added else made.name
            made.formula = lambda r, t=tab, o=other, n=link, v=worth: ds._once(t, r, f'SUMIF({o.range(n)},{t.at(t.columns[0], r)},{o.range(v)})')
            made.help = f'Adds up {worth.name} of the {other.name} tab.'
        status = tab.get('status')
        ready = tab.made.get('open')
        if ready is not None and ready.added and status and value(tab) is not None:        # money, never the minutes that stand further left
            ready.formula = lambda r, t=tab, v=value(tab): f'IF({t.at(t.columns[0], r)}="","",IF({ds._finished(t, r)},0,N({t.at(v, r)})))'
        if 'open' in kinds and status and 'open' not in tab.made and value(tab) is not None and re.search(r'(?i)paid|received|billed', status.finished or ''):
            worth = value(tab)
            column = ds.Column('Open Amount', 'calc', ms.MONEY, lambda r, t=tab, v=worth: f'IF({t.at(t.columns[0], r)}="","",IF({ds._finished(t, r)},0,N({t.at(v, r)})))',
                               help=f'{worth.name} until the status is {status.finished}.', added=True)
            tab.columns.append(column)
            tab.made['open'] = column
    wanted = int(order['spec'].get('rows') or 0)
    if wanted > ds.ROWS:                                      # more room than usual, in the biggest typed tab
        for tab in logs:
            old, tab.rows = tab.top, min(MAX_LONG, wanted + 50)
            tab.conditions = [(re.sub(rf'(?<=[A-Z]){old}\b', str(tab.top), cells), rule.replace(f'${old}', f'${tab.top}'), *rest) for cells, rule, *rest in tab.conditions]
    for measure in book['measures']:                          # money of orders comes in; the side is fixed before the tabs get other names
        side = measure.sign
        if not side and measure.money and re.search(IN_TABS, measure.tab.name):
            side = 1
        if measure.column is not None and re.search(r'(?i)cost|expens|fees?$|shipping|material', measure.column.name):
            side = -1
        measure.__class__ = type('Fixed' + type(measure).__name__, (type(measure),), {'sign': side})
    if logs and re.search(IN_TABS, logs[0].name):             # his income is not called spending
        book['preset'] = dict(book['preset'], questions=[q for q in book['preset']['questions'] if not re.search(r'(?i)spend|my money|costs|saved?\b', q[0])])
    if 'net' in kinds:
        book['net'] = 'Profit' if any(re.search(r'(?i)orders?|sales|invoices|bookings|lessons|rent', t.name) for t in logs) else 'Left'


def _rename(book, names):
    """The client's words on every tab, column, list and dashboard label. Formulas point at places, so they stay right."""
    tabs = {}
    for tab in book['tabs']:
        own, columns = names.get(tab.name, (tab.name, {}))
        for column in tab.columns:
            new = columns.get(column.name)
            if new:
                column.name = new
        tabs[tab.name] = own
        tab.name = own
    words = {en: own for en, own in tabs.items() if en != own}
    for _tab, columns in names.values():
        words.update({en: own for en, own in columns.items() if en != own})
    if not words:
        return
    rx = re.compile(r'(?<![^\W_])(?:' + '|'.join(re.escape(w) for w in sorted(words, key=len, reverse=True)) + r')(?![^\W_])')
    change = lambda text: rx.sub(lambda m: words[m[0]], text) if text else text
    for tab in book['tabs']:
        for column in tab.columns:
            column.help = change(column.help)
            if column.added:
                column.name = change(column.name)
    for measure in book['measures']:
        measure.label = change(measure.label)
    for row in book['lists'].items:
        row[0] = change(row[0])


def _currency(path, sign):
    """Amounts with the client's sign, or with none."""
    form = f'formatCode="&quot;{sign}&quot;#,##0.00"' if sign else 'formatCode="#,##0.00"'
    with zipfile.ZipFile(path) as archive:
        parts = [(info, archive.read(info.filename)) for info in archive.infolist()]
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as archive:
        for info, data in parts:
            if info.filename == 'xl/styles.xml':
                data = data.replace(b'formatCode="&quot;$&quot;#,##0.00"', form.encode()).replace(b'formatCode="&#34;$&#34;#,##0.00"', form.encode()) \
                           .replace(b"formatCode='\"$\"#,##0.00'", form.encode())
            archive.writestr(info, data)


def _values(tab, table):
    """{(row, column place): value} of the client's rows for this tab."""
    out = {}
    names = [c['name'].lower() for c in table['columns']]
    for place, column in enumerate(tab.columns):
        if column.formula or column.name.lower() not in names:
            continue
        i = names.index(column.name.lower())
        for r, row in enumerate(table['rows'][:MAX_ROWS]):
            text = row[i]
            if not text:
                continue
            day = _day(text, table['columns'][i].get('month_first', False)) if column.kind == 'date' else None
            number = _number(text) if column.kind in ('money', 'number', 'whole') else None
            out[r + 2, place] = (day - dt.date(1899, 12, 30)).days if day else number if number is not None else text
    return out


def _write_workbook(design, path, spec, filled):
    """Like money_sheets.build, but only the workbook, and with the client's own rows inside."""
    import money_sheets as ms
    wb = ms.Workbook(design['title'], locale=spec.get('locale', 'us'), accent=design['accent'])
    writers = {'table': ms._write_table, 'form': ms._write_form, 'cells': ms._write_cells}
    for tab in design['tabs']:
        writers[tab['type']](wb, tab)
        sheet = wb.sheets[-1]
        sheet['tab_color'] = ms.ROLE_COLOURS.get(ms._tab_role(tab), design['accent'])
        for place, value in filled.get(tab['name'], {}).items():
            _old, style, _formula = sheet['cells'][place]
            sheet['cells'][place] = (value, style, None)
    wb.save(str(path))
    if ms.store_values(wb, path):
        wb.save(str(path))


def build_sheet(order, folder, today=None, table=None):
    import deep_sheets
    import money_sheets as ms
    spec, names = sheet_spec(order)
    wanted = order['spec']
    today = today or dt.date.today()

    def adjust(book):
        if wanted.get('year'):
            book['year'] = wanted['year']
        _right_numbers(book, order)
        _rename(book, names)
    book, made = deep_sheets.design(spec, today, adjust)
    if book is None:
        raise ValueError('no tab with columns yet')
    if table and table['rows']:                               # words of his own rows belong into the menus
        _menu_words(book, table)
        book2, made = deep_sheets.design(spec, today, lambda b: (adjust(b), _menu_words(b, table)))
        book = book2
    if wanted.get('colour') in COLOURS:
        made['accent'] = COLOURS[wanted['colour']]
    if wanted.get('first_month'):
        settings = next(t for t in made['tabs'] if t['name'] == 'Settings')
        value, style, formula = settings['cells'][4, 1]
        settings['cells'][4, 1] = (wanted['first_month'], style, formula)
    filled = {}
    if table and table['rows']:
        main = next((t for t in book['tabs'] if t.kind == 'log'), None)
        filled[main.name] = _values(main, table)
    name = spec['short_name'] + '.xlsx'
    path = Path(folder) / name
    _write_workbook(made, path, spec, filled)
    files = [name]
    if ms.HAS_PILLOW:
        import sheet_guide
        files += sheet_guide.write(folder, name, book, made['accent'], _theme(spec))
    _currency(path, wanted.get('currency') or '')
    for file in files:
        order_files.neutral(Path(folder) / file)
    return files, {'plan': book, 'tabs': [t.name for t in book['tabs']]}


def _theme(spec):
    import pdf_themes
    return pdf_themes.get_theme_for_spec(spec)['slug']


def _menu_words(book, table):
    """A menu offers the words that already stand in the client's rows (at most 15)."""
    main = next((t for t in book['tabs'] if t.kind == 'log'), None)
    names = [c['name'].lower() for c in table['columns']]
    for column in main.columns if main else ():
        if not column.words or column.name.lower() not in names:
            continue
        i = names.index(column.name.lower())
        used = list(dict.fromkeys(r[i] for r in table['rows'][:MAX_ROWS] if r[i]))
        if used and len(used) <= 15:
            words = used + [w for w in column.words if w.lower() not in {u.lower() for u in used}]
            column.words = words[:15]
            book['lists'].items[column.list][1] = words[:15]
            if column.finished and column.finished not in words[:15]:
                same = next((w for w in words if w.lower() == column.finished.lower()), None)
                column.finished = same or words[0]
                book['lists'].items[column.list][2] = column.finished


# ---- the other two services ----------------------------------------------------------------------------------------
def build_planner(order, folder, logo=''):
    import order_planner
    spec = dict(order['spec'])
    spec['start'] = dt.date.fromisoformat(spec['start']) if spec.get('start') else None
    spec['logo'] = logo
    files, facts = order_planner.build(folder, spec)
    return files, facts


def build_resume(order, folder, today=None):
    import order_resume
    spec, today = order['spec'], today or dt.date.today()
    if not spec['person']['name'] or not spec['person']['sections']:
        raise ValueError('the name and the facts of the client are still missing')
    date = f'{today.day} {today:%B} {today.year}'
    return order_resume.build(folder, spec['person'], spec['paper'], date, letters=max(1, spec.get('letters') or 1))


def build(order, folder, today=None, logo='', table=None):
    """Builds into a hidden folder first, so a half-made order never looks finished."""
    started = time.monotonic()
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        if order['service'] == 'sheet':
            files, facts = build_sheet(order, temp, today, table)
        elif order['service'] == 'planner':
            files, facts = build_planner(order, temp, logo)
        elif order['service'] == 'resume':
            files, facts = build_resume(order, temp, today)
        else:
            raise ValueError('it is not clear yet what to build')
        for old in folder.iterdir():                          # only our own files of an earlier version
            if old.is_file():
                old.unlink()
        for name in files:
            shutil.copyfile(os.path.join(temp, name), folder / name)
    return {'files': files, 'seconds': round(time.monotonic() - started, 1), 'facts': facts}
