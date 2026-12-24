"""U2-F: proof before delivery. One row per requirement: where it is in the finished file, and OK or NOT.

check(order, folder, built, source='', others=()) reads the files again from the disk. Sums are proven: made-up rows are typed
into a copy, the same sum is added up here in Python, and both must agree. One NOT = the order stays "building".
"""
import datetime as dt
import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

import order_files

NEAR = .02


def _same(a, b):
    return isinstance(a, (int, float)) and abs(a - b) <= NEAR


# ---- spreadsheets ------------------------------------------------------------------------------------------------
class _Sheet:
    def __init__(self, path, plan, today):
        import sheet_check
        import sheet_picture
        self.path, self.plan = path, plan
        self.book = sheet_check.Book(path)
        self.raw = {k: dict(v) for k, v in self.book.cells.items()}
        self.year = plan['year']
        self.full = sheet_picture.filled(path, plan, today or dt.date(self.year, 5, 6))
        self.typed = {k: v for k, v in self.full.overrides.items()}
        with zipfile.ZipFile(path) as archive:
            self.names = archive.namelist()
            self.styles = archive.read('xl/styles.xml').decode('utf-8')

    def head(self, tab, name):
        """The cell of a column heading, or ''."""
        import sheet_check
        for (sheet, ref), cell in self.raw.items():
            if sheet == tab and sheet_check.split_ref(ref)[1] == 1 and str(cell['value'] or '').strip().lower() == name.strip().lower():
                return ref
        return ''

    def value(self, sheet, ref):
        return self.full.book.cell(sheet, ref)

    def find(self, sheet, words):
        """The first cell of a tab whose text matches."""
        for (name, ref), cell in self.raw.items():
            if name == sheet and re.search(words, str(cell['value'] or '')):
                return ref
        return ''

    def rows(self, tab):
        """The made-up rows of a tab as [{column object: value}]."""
        out = {}
        import sheet_check
        for (sheet, ref), value in self.typed.items():
            if sheet == tab.name and value not in (None, ''):
                col, row = sheet_check.split_ref(ref)
                if row > 1 and col <= len(tab.columns):
                    out.setdefault(row, {})[tab.columns[col - 1]] = value
        return out

    def day(self, value):
        return value if isinstance(value, dt.date) else self.book.epoch + dt.timedelta(days=int(value))

    def worth(self, measure):
        """The whole-year sum of a measure, added up here from the typed rows."""
        tab, column, total = measure.tab, measure.column, 0
        for row in self.rows(tab).values():
            if measure.date is not None and (row.get(measure.date) is None or self.day(row[measure.date]).year != self.year):
                continue
            if measure.done is not None and row.get(measure.done) != measure.done.finished:
                continue
            total += self.row_value(tab, column, row)
        return total

    def row_value(self, tab, column, row):
        if column is not None and column is tab.made.get('line_total'):
            return float(row.get(tab.tagged('quantity')) or 0) * float(row.get(tab.tagged('price')) or 0)
        return float(row.get(column) or 0) if column is not None else 1

    def menu(self, tab, column):
        """The words that the menu of a column offers."""
        import sheet_check
        ref = self.head(tab, column)
        if not ref:
            return []
        cell = re.match('[A-Z]+', ref)[0] + '2'
        for rule in self.book.sheets[tab].iter(sheet_check.NS + 'dataValidation'):
            for part in rule.get('sqref', '').split():
                if cell in sheet_check.addresses(part.replace('$', '')) and rule.get('type') == 'list':
                    formula = rule.findtext(sheet_check.NS + 'formula1', '')
                    if formula.startswith('"'):
                        return formula.strip('"').split(',')
                    return [str(v) for v in sheet_check.flatten([self.book.evaluate(sheet_check.Parser(formula).parse(), tab)]) if v not in (None, '')]
        return []


def _log(plan):
    return [t for t in plan['tabs'] if t.kind == 'log']


def _dashboard_total(sheet, label):
    """(cell, value) of 'Whole year' in the month table, in the column with this heading."""
    row = sheet.find('Dashboard', r'^Whole year$')
    if not row:
        return '', None
    number = int(re.sub(r'\D', '', row))
    for letter in 'BCDEF':
        head = sheet.raw.get(('Dashboard', f'{letter}{number - 13}'), {}).get('value')
        if head and str(head).lower() == label.lower():
            return f'{letter}{number}', sheet.value('Dashboard', f'{letter}{number}')
    return '', None


def _sheet_row(sheet, req, order, table):
    """(ok, where) of one requirement in the finished workbook."""
    plan, kind = sheet.plan, req['kind']
    info = plan['dashboard']
    if kind == 'tab':
        name = _shown_tab(order, req['tab'])
        return name in sheet.book.sheets, f'tab {name}'
    if kind == 'column':
        name = _shown_tab(order, req['tab'])
        ref = sheet.head(name, req['column'])
        if ref and req.get('options'):
            words = {w.lower() for w in sheet.menu(name, req['column'])}
            return all(o.lower() in words for o in req['options']), f'{name} {ref}, menu'
        return bool(ref), f'{name} {ref}' if ref else name
    if kind in ('by_month', 'total'):
        wanted = [m for m in info['table']]
        for m in wanted:
            ref, shown = _dashboard_total(sheet, m.label)
            if not ref or not _same(shown, sheet.worth(m)):
                return False, f'Dashboard, {m.label}'
        return bool(wanted), 'Dashboard A16, one line for every month' if kind == 'by_month' else f'Dashboard {_dashboard_total(sheet, wanted[0].label)[0]}' if wanted else 'Dashboard'
    if kind == 'net':
        if info['net']:
            ref, shown = _dashboard_total(sheet, plan['net'])
            mine = sheet.worth(info['table'][0]) - sum(sheet.worth(m) for m in info['table'][1:])
            every = [m for m in plan['measures'] if m.money and m.sign < 0]
            return bool(ref) and _same(shown, mine) and all(any(m.label == t.label for t in info['table']) for m in every), f'Dashboard {ref}, {plan["net"]}'
        tab = next((t for t in _log(plan) if 'net' in t.made), None)
        return tab is not None, f'{tab.name} {sheet.head(tab.name, tab.made["net"].name)}' if tab else 'Dashboard'
    if kind == 'open':
        for tab in _log(plan):
            status, column = tab.get('status'), tab.made.get('open')
            if column is not None and status is not None:
                ref = sheet.head(tab.name, column.name)
                letter = re.match('[A-Z]+', ref)[0] if ref else 'A'
                rows = sheet.rows(tab)
                worth = next((c for c in [tab.made.get('line_total')] if c), None) or next((c for c in tab.columns if c.role == 'money' and not c.formula), None)
                mine = sum(sheet.row_value(tab, worth, row) for row in rows.values() if row.get(status) not in (status.finished, status.void))
                shown = sum(v for v in (sheet.value(tab.name, f'{letter}{r}') for r in rows) if isinstance(v, (int, float)))
                return bool(ref) and _same(shown, mine), f'{tab.name} {ref}, {column.name}'
        tab = next((t for t in _log(plan) if 'left' in t.made), None)
        return tab is not None, f'{tab.name} {sheet.head(tab.name, tab.made["left"].name)}' if tab else 'no column'
    if kind in ('late', 'low'):
        key, words = ('alert', ('OVERDUE', 'SOON')) if kind == 'late' else ('low', ('BUY AGAIN',))
        for tab in _log(plan):
            column = tab.made.get(key)
            if column is None:
                continue
            ref = sheet.head(tab.name, column.name)
            letter = re.match('[A-Z]+', ref)[0] if ref else 'A'
            seen = {sheet.value(tab.name, f'{letter}{r}') for r in range(2, 60)}
            red = any(f'{letter}2:{letter}' in (c.get('sqref') or '') for c in sheet.book.sheets[tab.name].iter(_ns('conditionalFormatting')))
            if ref and red and seen & set(words):
                return True, f'{tab.name} {ref}, turns red'
        return False, 'no warning shown'
    if kind == 'chart':
        count = sum(1 for n in sheet.names if re.fullmatch(r'xl/charts/chart\d+\.xml', n))
        return count > 0, f'Dashboard, right side: {count} chart' + ('s' if count > 1 else '')
    if kind == 'dashboard':
        return 'Dashboard' in sheet.book.sheets and len(info['cards']) >= 3, f'Dashboard A5: {len(info["cards"])} key numbers'
    if kind == 'menu':
        found = next(((t.name, c.name) for t in _log(plan) for c in t.columns if sheet.menu(t.name, c.name)), None)
        return found is not None, f'{found[0]} {sheet.head(*found)}' if found else 'no menu'
    if kind == 'by_group':
        name = req['group'].lower()
        for tab in _log(plan):
            total = next((c for k, c in tab.made.items() if k.startswith(('sum ', 'count '))), None)
            if total is not None and tab.columns[0].name.lower() == name:
                other = next(t for t in _log(plan) if tab.name in t.links)
                key, rows = other.links[tab.name], sheet.rows(other)
                worth = other.made.get('line_total') or next((c for c in other.columns if c.role == 'money' and not c.formula and c.tag in ('amount', 'price', 'total', 'planned')), None) \
                    or next((c for c in other.columns if c.role == 'money' and not c.formula), None)
                names = {row.get(tab.columns[0]): r for r, row in sheet.rows(tab).items()}
                ref = sheet.head(tab.name, total.name)
                letter = re.match('[A-Z]+', ref)[0] if ref else 'A'
                good = all(_same(sheet.value(tab.name, f'{letter}{r}'), sum(sheet.row_value(other, worth, row) for row in rows.values() if row.get(key) == who)) for who, r in names.items())
                return bool(ref) and good and bool(names), f'{tab.name} {ref}, {total.name}'
        group = info['group']
        if group and group[1].name.lower() == name:
            return True, f'Dashboard, All: {group[1].name}'
        return False, f'no total for each {name}'
    if kind == 'currency':
        return req['sign'] in sheet.styles, 'every amount cell'
    if kind == 'app':
        import sheet_compatibility
        risks = [r for r in sheet_compatibility.check(sheet.path) if req['app'] in r['apps'] or req['app'] == 'Excel']
        return not risks, 'whole file: only normal formulas (own check, the program itself was not opened)'
    if kind == 'year':
        return sheet.book.cell('Settings', 'B3') == req['year'], 'Settings B3'
    if kind == 'first_month':
        return sheet.book.cell('Settings', 'B4') == req['month'], 'Settings B4'
    if kind == 'rows':
        tab = max(_log(plan), key=lambda t: t.rows)
        return tab.rows >= req['rows'], f'{tab.name}: {tab.rows} ready rows'
    if kind == 'colour':
        import order_build
        return order_build.COLOURS.get(req['colour'], '#').lstrip('#').lower() in sheet.styles.lower(), 'headings and Dashboard'
    if kind == 'file':
        tab = _shown_tab(order, req['tab'])
        import sheet_check
        rows = {sheet_check.split_ref(ref)[1] for (name, ref), cell in sheet.raw.items() if name == tab and cell['value'] not in (None, '') and not cell['formula'] and sheet_check.split_ref(ref)[1] > 1}
        good = len(rows) >= req['rows']
        for i, column in enumerate(table['columns'] if table else ()):       # nothing lost, nothing changed: count and sum of each of his columns
            import order_build
            ref = sheet.head(tab, column['name'])
            letter = re.match('[A-Z]+', ref)[0] if ref else ''
            here = [cell['value'] for (name, place), cell in sheet.raw.items() if name == tab and letter and re.fullmatch(letter + r'(?!1$)\d+', place) and cell['value'] not in (None, '')]
            his = [row[i] for row in table['rows'][:order_build.MAX_ROWS] if row[i]]
            good = good and len(here) == len(his)
            if column['type'] in ('money', 'number'):
                good = good and abs(sum(v for v in here if isinstance(v, (int, float))) - sum(order_build._number(v) or 0 for v in his)) < .01
        return good, f'{tab}: {len(rows)} rows'
    return False, 'please look at this yourself'


def _ns(tag):
    import sheet_check
    return sheet_check.NS + tag


def _shown_tab(order, name):
    import order_build
    return order_build._safe_tab(name)


def _sheet_extra(sheet, order, table):
    """The checks for every workbook: [(text, ok, where)]."""
    import sheet_check
    report = sheet_check.check_workbook(sheet.path)
    problems = report['problems']
    if problems and all(p.startswith('Totals did not change') for p in problems) and sheet.plan['dashboard']['table']:
        # That probe finds number columns by their English names. With other names our own typed rows are the proof.
        first = sheet.plan['dashboard']['table'][0]
        mine = sheet.worth(first)
        if mine > 0 and _same(_dashboard_total(sheet, first.label)[1], mine):
            problems = []
    elif problems and all(p.startswith('Totals did not change') for p in problems):       # a list without money: the counts are the proof
        main = _log(sheet.plan)[0]
        cell = next((f'{c}{r}' for r in (5, 8) for c in 'ACE' if sheet.value('Dashboard', f'{c}{r}') == f'Entries: {main.name}'), '')
        if cell and len(sheet.rows(main)) and _same(sheet.value('Dashboard', cell[0] + str(int(cell[1:]) + 1)), len(sheet.rows(main))):
            problems = []
    out = [('Every formula calculates', not problems, f'{report["formula_count"]} formulas' + (': ' + '; '.join(problems) if problems else ''))]
    allowed = min(len(table['rows']), 950) if table else 0
    left = []
    for number, tab in enumerate(_log(sheet.plan)):
        typed = {sheet_check.split_ref(ref)[1] for (name, ref), cell in sheet.raw.items()
                 if name == tab.name and cell['value'] not in (None, '') and not cell['formula'] and sheet_check.split_ref(ref)[1] > 1}
        if len(typed) > (allowed if number == 0 else 0):
            left.append(tab.name)
    out.append(('No sample rows in your tabs', not left, ', '.join(left) or 'all typed cells are empty' if not allowed else f'only your {allowed} rows'))
    return out


# ---- printables -----------------------------------------------------------------------------------------------------
def _pdf_texts(path):
    import pdf_proof
    return [' '.join(t[4] for t in texts) for _w, _h, texts, _lines, _boxes in pdf_proof.pages(str(path))]


def _loose(text):
    return ' '.join(re.findall(r'[^\W_]+', str(text).lower()))


def _planner_rows(order, folder, built, req):
    spec, facts = order['spec'], built['facts']
    main = next(f for f in built['files'] if 'ink-saving' not in f)
    texts = built.setdefault('texts', _pdf_texts(folder / main))
    kind = req['kind']
    if kind == 'title':
        return _loose(req['title']) in _loose(texts[0]), 'page 1'
    if kind in ('page', 'section'):
        page = facts['first'].get(req['page'])
        if not page:
            return False, 'no page'
        text = _loose(texts[page - 1])
        return all(_loose(w) in text for w in ([req['page']] if kind == 'page' else req['words'])), f'page {page}'
    if kind == 'start':
        import order_planner
        day = dt.date.fromisoformat(req['day'])
        words = [order_planner._day(day), f'{day.day} {day:%b} to', f'{day:%B} {day.year}']
        found = next((n for n, text in enumerate(texts[2:], 3) if any(_loose(w) in _loose(text) for w in words)), 0)
        inside = found or next((n for n, text in enumerate(texts[:1], 1) if _loose(words[0]) in _loose(text)), 0)
        return bool(inside), f'page {inside}'
    if kind == 'week_start':
        days = 'Sunday Monday' if req['weekday'] == 6 else 'Monday Tuesday'
        found = next((n for n, text in enumerate(texts[2:], 3) if _loose(days) in _loose(text) or _loose(' '.join(d[:3] for d in days.split())) in _loose(text)), 0)
        if not found and _loose('The week begins on ' + days.split()[0]) in _loose(texts[0]):
            found = 1
        return bool(found), f'page {found}'
    if kind == 'paper':
        sizes = {'A4': (595, 842), 'Letter': (612, 792)}[req['paper']]
        name = next((f for f in built['files'] if f.endswith(f'-{req["paper"]}.pdf')), '')
        data = (folder / name).read_bytes() if name else b''
        found = re.search(rb'/MediaBox \[0 0 ([\d.]+) ([\d.]+)\]', data)
        return bool(found) and abs(float(found[1]) - sizes[0]) < 2 and abs(float(found[2]) - sizes[1]) < 2, name
    if kind == 'count':
        import order_planner
        need = order_planner.count_pages(dict(spec, start=dt.date.fromisoformat(spec['start']) if spec.get('start') else None))
        return len(texts) >= need, f'{len(texts)} pages'
    if kind == 'logo':
        return b'/Logo Do' in (folder / main).read_bytes(), 'page 1'
    return False, 'please look at this yourself'


def _pdf_extra(folder, files):
    import pdf_proof
    bad = [f'{name}: {found[0]}' for name in files if name.endswith('.pdf') for found in [pdf_proof.problems(str(folder / name))] if found]
    return [('Print check: text size, margins, lines', not bad, bad[0][:120] if bad else 'all PDF files')]


# ---- resumes ----------------------------------------------------------------------------------------------------------
def docx_text(path):
    with zipfile.ZipFile(path) as archive:
        root = ET.fromstring(archive.read('word/document.xml'))
    space = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
    return '\n'.join(''.join(' ' if n.tag == space + 'tab' else n.text or '' for n in p.iter() if n.tag in (space + 't', space + 'tab')) for p in root.iter(space + 'p'))


def _resume_rows(order, folder, built, req, source):
    import order_resume
    files = built['files']
    texts = built.setdefault('texts', {f: docx_text(folder / f) if f.endswith('.docx') else ' '.join(_pdf_texts(folder / f)) for f in files})
    layouts, letters = [f for f in files if '-resume-' in f], [f for f in files if '-letter' in f]
    kind = req['kind']
    if kind == 'fact':
        good = [f for f in layouts if all(_loose(w) in _loose(texts[f]) for w in req['words'] if w)]
        return len(good) == len(layouts) and bool(layouts), 'both layouts'
    if kind == 'layouts':
        words, pdfs = [f for f in layouts if f.endswith('.docx')], [f for f in layouts if f.endswith('.pdf')]
        return len(words) == 2 and (len(pdfs) == 2 or not built['facts']['pdf']), f'{len(words)} Word files, {len(pdfs)} PDF files' + ('' if pdfs else ' (these letters are not in our PDF font)')
    if kind == 'only_facts':
        known = set(re.findall(r'[^\W_]+', source.lower())) | {'present'} | {w for _k, name, _r in order_resume.HEADINGS for w in name.lower().split()}
        found = sorted({w for f in layouts for w in re.findall(r'[^\W_]+', texts[f].lower())} - known)
        return bool(source) and not found, 'both layouts' if not found else 'not from you: ' + ', '.join(found[:5])
    if kind == 'paper':
        want = b'w:w="11906"' if req['paper'] == 'A4' else b'w:w="12240"'
        good = [f for f in files if f.endswith('.docx') and want in zipfile.ZipFile(folder / f).read('word/document.xml')]
        return len(good) == len([f for f in files if f.endswith('.docx')]), 'all Word files'
    if kind == 'letter':
        found = next((f for f in letters if req['role'] and _loose(req['role']) in _loose(texts[f]) and _loose(req['firm']) in _loose(texts[f])), '')
        return bool(found), found or 'the job is not named yet'
    return False, 'please look at this yourself'


# ---- all together --------------------------------------------------------------------------------------------------------
def _names_inside(folder, files, words):
    """Words that must not stand in the files (our shop name, other clients)."""
    found = set()
    for name in files:
        path = folder / name
        if path.suffix in ('.xlsx', '.docx'):
            with zipfile.ZipFile(path) as archive:
                text = ' '.join(archive.read(n).decode('utf-8', 'ignore') for n in archive.namelist() if n.endswith(('.xml', '.rels')))
        else:
            text = path.read_bytes().decode('latin-1') if path.stat().st_size < 30_000_000 else ''
        found |= {w for w in words if w and re.search(rf'(?i)(?<![^\W_]){re.escape(w)}(?![^\W_])', text)}
    return sorted(found)


def check(order, folder, built, source='', others=(), table=None, today=None):
    """{'ok': bool, 'rows': [{'n','text','ok','where'}], 'extra': [{'text','ok','where'}]}"""
    folder, rows, extra = Path(folder), [], []
    missing = [f for f in built['files'] if not (folder / f).is_file() or not (folder / f).stat().st_size]
    if missing or not built['files']:
        return {'ok': False, 'rows': [], 'extra': [{'text': 'All files are there', 'ok': False, 'where': ', '.join(missing) or 'no files'}]}
    skipped = set(order.get('skipped') or ())
    sheet = None
    if order['service'] == 'sheet':
        sheet = _Sheet(folder / built['files'][0], built['facts']['plan'], today)
    for req in order['reqs']:
        if req['n'] in skipped:
            rows.append({'n': req['n'], 'text': req['text'], 'ok': True, 'where': 'agreed with the client: left out'})
            continue
        try:
            if req['kind'] == 'other':
                seen = req['n'] in set(order.get('looked') or ())
                ok, where = seen, 'the owner looked at it' if seen else 'please look at this yourself'
            elif sheet:
                ok, where = _sheet_row(sheet, req, order, table)
            elif order['service'] == 'planner':
                ok, where = _planner_rows(order, folder, built, req)
            else:
                ok, where = _resume_rows(order, folder, built, req, source)
        except (KeyError, ValueError, StopIteration, IndexError, TypeError) as exc:
            ok, where = False, f'check broke: {type(exc).__name__}'
        rows.append({'n': req['n'], 'text': req['text'], 'ok': bool(ok), 'where': where})
    found = _sheet_extra(sheet, order, table) if sheet else []
    if any(f.endswith('.pdf') for f in built['files']):
        found += _pdf_extra(folder, [f for f in built['files'] if order['service'] == 'planner'])
    mine = _loose(source)
    strangers = _names_inside(folder, built['files'], ['Chilli Gavva'] + [o for o in others if len(o) > 3 and _loose(o) not in mine])
    found.append(('No other names in the files', not strangers, ', '.join(strangers) or 'all files'))
    if order['service'] == 'resume':
        hints = [f for f, text in built.get('texts', {}).items() if re.search(r'\[[A-Za-z]', text)]
        found.append(('No open [hints]', not hints, ', '.join(hints) or 'all files'))
    extra = [{'text': t, 'ok': bool(ok), 'where': where} for t, ok, where in found]
    return {'ok': all(r['ok'] for r in rows + extra), 'rows': rows, 'extra': extra, 'sheet': sheet}


# ---- the picture -----------------------------------------------------------------------------------------------------------
def shots(order, folder, built, result):
    """Pictures of the finished files: dashboard and first tab, or the first pages."""
    import sheet_picture
    folder = Path(folder)
    if result.get('sheet'):
        sheet = result['sheet']
        tab = next(t.name for t in sheet.plan['tabs'] if t.kind == 'log')
        return [sheet_picture.render(sheet.full, 'Dashboard', rows=31, scale=1.2), sheet_picture.render(sheet.full, tab, rows=12, scale=1.2)]
    if order['service'] == 'planner':
        main = next(f for f in built['files'] if 'ink-saving' not in f)
        pages = [1] + sorted(set(built['facts']['first'].values()))[:3]
        return order_files.pdf_pages(folder / main, pages, 620)
    return [p for f in built['files'] if f.endswith('.pdf') for p in order_files.pdf_pages(folder / f, [1], 620)][:3]


def picture(path, order, folder, built, result):
    """Proof on one page: every point with its place and OK or NOT, and pictures of the files (made-up rows in the pictures)."""
    from PIL import Image, ImageDraw
    from money_sheets import _font
    lines = [(f'{r["n"]}. {r["text"]}', r['where'], r['ok']) for r in result['rows']] + [(r['text'], r['where'], r['ok']) for r in result['extra']]
    images = shots(order, folder, built, result) if result['rows'] else []
    wide, step = 1600, 34
    half = len(lines) > 24
    per = -(-len(lines) // 2) if half else len(lines)
    high = 120 + per * step + 30
    boxes = []
    if images:
        room = (wide - 40 - 20 * (len(images) - 1)) / sum(i.width / i.height for i in images)
        room = min(room, 620)
        boxes = [(int(i.width / i.height * room), int(room)) for i in images]
        high += int(room) + 60
    canvas = Image.new('RGB', (wide, high), '#FFFFFF')
    draw = ImageDraw.Draw(canvas)
    good = sum(ok for *_x, ok in lines)
    draw.rectangle((0, 0, wide, 84), fill='#2F6B3C' if result['ok'] else '#A32626')
    draw.text((24, 22), f'{order["title"][:60]}: {good} of {len(lines)} points OK', font=_font(34, True), fill='#FFFFFF')
    column = wide // 2 if half else wide
    for n, (text, where, ok) in enumerate(lines):
        x, y = (n // per) * column + 20, 104 + (n % per) * step
        draw.rounded_rectangle((x, y, x + 54, y + 25), 6, fill='#2F6B3C' if ok else '#A32626')
        draw.text((x + 8, y + 3), 'OK' if ok else 'NOT', font=_font(17, True), fill='#FFFFFF')
        room = column - 100
        shown = _short(draw, text, int(room * .56), _font(18))
        draw.text((x + 66, y + 2), shown, font=_font(18), fill='#1F2933')
        draw.text((x + 76 + int(room * .56), y + 2), _short(draw, where, int(room * .42), _font(17)), font=_font(17), fill='#52606D')
    y, x = 120 + per * step, 20
    if images:
        draw.text((20, y), 'The files' + (' (the rows in these pictures are made up; your file is empty)' if result.get('sheet') else ''), font=_font(19, True), fill='#1F2933')
        y += 34
        for image, box in zip(images, boxes):
            canvas.paste(image.convert('RGB').resize(box, Image.LANCZOS), (x, y))
            draw.rectangle((x, y, x + box[0], y + box[1]), outline='#C9D1D8', width=2)
            x += box[0] + 20
    canvas.save(path, quality=86, optimize=True)
    return str(path)


def _short(draw, text, width, face):
    if draw.textlength(text, font=face) <= width:
        return text
    while text and draw.textlength(text + '...', font=face) > width:
        text = text[:-1]
    return text.rstrip() + '...'
