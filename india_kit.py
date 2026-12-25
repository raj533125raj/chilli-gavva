"""V4-B: the engine of the Indian workbooks. One cell on the Settings tab changes every heading, menu word and help line
between English, Hindi and Telugu, by formula, also in Google Sheets.

  build(book, folder, base, today=None) -> file names     the workbook (A4), its CSV copies and an English picture guide
  open_filled(path, book, language)     -> sheet_picture.Workbook with invented rows (pictures and tests only)

A workbook is described in india_books.py. Small language of its formulas (expanded by Book.formula):
  {Qty}  the cell of this row        {Qty#}  the same as a number (a typed word counts as 0)
  [Sales.Amount]  a whole column     W(Late)  a word in the chosen language      SET(Tax percent)  a cell of Settings
  IS({Status}|Paid)  true for that word in ANY language, so old rows still count after the language was changed
  LOOK({Item}|Stock|Price)  number from a list, 0 when missing       LOOKT(...)  the same for a text
  MSUM([Sales.Amount]|[Sales.Date])  sum of one month (MS to ME)     START, SHOWN, WARN  year start, month, warning days

Rupees are grouped the Indian way (12,34,567), dates are 24-12-2026, the year starts in the month the user chooses.
Records only: no tax rule, no legal rule, no advice. Percentages are always typed by the user.
"""
from __future__ import annotations

import copy
import csv
import datetime as dt
import math
import os
import random
import re
import shutil
import tempfile
import unicodedata
import xml.etree.ElementTree as ET
import zipfile
import zlib
from pathlib import Path

import money_sheets as ms
import sheet_polish as look
from product_builder import S_BOLD, S_HEADER, _col, _write_zip, _xml

ROOT = Path(__file__).resolve().parent
WORD_FOLDER = ROOT / 'specs' / 'india' / 'words'
LANGUAGES = [('en', 'English'), ('hi', 'हिन्दी'), ('te', 'తెలుగు')]
# Word files that no native reader has checked and no product uses: INDIA_MORE_LANGUAGES=ta,kn puts them into a trial file.
MORE_LANGUAGES = {'ta': 'தமிழ்', 'kn': 'ಕನ್ನಡ', 'mr': 'मराठी', 'bn': 'বাংলা'}
LANGUAGES += [(code, MORE_LANGUAGES[code]) for code in os.environ.get('INDIA_MORE_LANGUAGES', '').split(',') if code in MORE_LANGUAGES]
LOG_ROWS, LIST_ROWS, SLOTS, TOP = 300, 150, 15, 10
FIRST_SLOT, START_ROW, SHOWN_ROW, EXTRA_ROW = 19, 15, 16, 8
RUPEE = '[>=10000000]"₹ "##\\,##\\,##\\,##0{d};[>=100000]"₹ "##\\,##\\,##0{d};"₹ "##,##0{d}'
MONTHS = ms.MONTHS
# styles added after those of sheet_polish: names -> offset
ADDED = ('phone', 'rupee_calc', 'rupee_big', 'rupee_show', 'number_input', 'para', 'hidden', 'section_para')
# Rows a log needs for one year of a real user (90 students x 12 months, some udhaar rows a day ...). All other logs keep LOG_ROWS.
ROOM = {'kirana': {'Day Book': 400, 'Udhaar': 2000, 'Purchases': 800, 'Expenses': 500}, 'billbook': {'Bills': 1000, 'Bill Lines': 2500, 'Payments': 1200, 'Expenses': 500},
        'tuition': {'Fees': 1800, 'Absent': 1500, 'Tests': 1500, 'Lessons': 1000}, 'school': {'Payments': 1500, 'Calls': 600, 'Expenses': 500}, 'society': {'Receipts': 1800, 'Expenses': 500},
        'hostel': {'Rent Received': 1800, 'Electricity': 600, 'Expenses': 800}, 'tailor': {'Orders': 1200, 'Payments': 1200, 'Measurements': 800}, 'tiffin': {'Skip And Extra': 2000, 'Payments': 1500, 'Expenses': 800},
        'parlour': {'Appointments': 2500, 'Expenses': 500}, 'taxi': {'Trips': 2000, 'Fuel': 800, 'Expenses': 800}, 'milk': {}, 'farm': {'Workers': 600}, 'staff': {'Days Off': 1200, 'Extra Work': 1000, 'Advances': 800, 'Paid Wages': 700},
        'temple': {'Collection': 1200}, 'family': {'Spending': 1500, 'Bills Paid': 500}}
HELPERS = ('Sort', 'Line Key', 'Month Number', 'Twice', 'Used')       # columns only the formulas need: they are there, but hidden


# ---- 1. words ------------------------------------------------------------------------------------
_CACHE = {}


def words(language):
    """{English: word} of one language file. Every line: English => word."""
    if language not in _CACHE:
        found, path = {}, WORD_FOLDER / f'{language}.txt'
        for line in path.read_text(encoding='utf-8').splitlines() if path.is_file() else []:
            if ' => ' in line and not line.startswith('#'):
                key, value = line.split(' => ', 1)
                found[key.strip()] = value.strip()
        _CACHE[language] = found
    return _CACHE[language]


def translate(text, language):
    return text if language == 'en' else words(language).get(text, '')


def visual(text):
    """Rough width in digits: signs above and below a letter take no room, Indian letters are wider."""
    total = 0.0
    for char in str(text):
        if unicodedata.category(char) in ('Mn', 'Cf'):
            continue
        total += 1.35 if '\u0900' <= char <= '\u0d7f' else 1.0
    return total


def lines_needed(text, width):
    """Lines of wrapped text in a column of that width."""
    lines, used = 1, 0.0
    for word in str(text).split():
        size = visual(word)
        if used and used + 1 + size > width - 1.5:
            lines, used = lines + 1, size
        else:
            used += size + (1 if used else 0)
    return lines


# ---- 2. the file: Indian formats, room for tall letters, chart titles that follow the language ---------------
def first_added():
    root = ET.fromstring(look.styles('in'))
    return len(root.find(look.Q + 'cellXfs'))


BASE_XF = first_added()
STYLE = {name: BASE_XF + i for i, name in enumerate(ADDED)}


def _styles(xml):
    Q = look.Q
    root = ET.fromstring(xml)
    formats = root.find(Q + 'numFmts')
    for node in formats:
        if node.get('numFmtId') == '164':
            node.set('formatCode', RUPEE.format(d='.00'))
        elif node.get('numFmtId') == '165':
            node.set('formatCode', 'dd-mm-yyyy')
    ET.SubElement(formats, Q + 'numFmt', numFmtId='167', formatCode=RUPEE.format(d=''))
    ET.SubElement(formats, Q + 'numFmt', numFmtId='168', formatCode=';;;')
    formats.set('count', str(len(formats)))
    xfs = root.find(Q + 'cellXfs')

    def like(index, number=None, horizontal=None):
        xf = copy.deepcopy(xfs[index])
        if number is not None:
            xf.set('numFmtId', str(number)); xf.set('applyNumberFormat', '1')
        if horizontal:
            align = xf.find(Q + 'alignment')
            if align is None:
                align = ET.Element(Q + 'alignment', vertical='center')
                xf.insert(0, align)
            align.set('horizontal', horizontal); xf.set('applyAlignment', '1')
        xfs.append(xf)
    like(18, 49, 'left')                             # phone: always text, never 9.8E+09
    like(11, 167)
    like(look.S_KPI_MONEY, 167)
    like(look.S_SHOW_MONEY, 167)
    like(18, 0, 'right')
    like(4)
    xfs[-1].find(Q + 'protection').set('locked', '1')
    like(look.S_NOTE, 168)
    like(look.S_SECTION, None, 'left')
    xfs[-1].find(Q + 'alignment').set('wrapText', '1')
    xfs.set('count', str(len(xfs)))
    for font in root.find(Q + 'fonts'):
        name = font.find(Q + 'name')
        if name is not None:
            name.set('val', 'Nirmala UI')            # Windows' own font with Hindi and Telugu; other systems choose theirs
    return _xml(root)


class Workbook(look.Workbook):
    """sheet_polish's workbook with rupees, day-month-year dates, taller rows and chart titles read from cells."""
    def __init__(self, title, accent, language='en'):
        super().__init__(title, locale='in', accent=accent)

    def save(self, path):
        super().save(path)
        with zipfile.ZipFile(path) as archive:
            files = {name: archive.read(name) for name in archive.namelist()}
        files['xl/styles.xml'] = _styles(files['xl/styles.xml'])
        for name, data in files.items():
            found = re.fullmatch(r'xl/worksheets/sheet(\d+)\.xml', name)
            if found:
                data = data.replace(b'<sheetFormatPr defaultRowHeight="15"', b'<sheetFormatPr defaultRowHeight="19" customHeight="1"')
                for c in self.sheets[int(found[1]) - 1].get('hidden_cols') or ():
                    data = data.replace(b'<col min="%d" max="%d" ' % (c + 1, c + 1), b'<col min="%d" max="%d" hidden="1" ' % (c + 1, c + 1))
                files[name] = data
        charts = [c for s in self.sheets for c in s.get('charts') or []]
        for number, chart in enumerate(charts, 1):
            name = f'xl/charts/chart{number}.xml'
            files[name] = _chart_words(files[name].decode() if isinstance(files[name], bytes) else files[name], chart)
        _write_zip(path, files)


def _chart_words(xml, chart):
    C, A = '{http://schemas.openxmlformats.org/drawingml/2006/chart}', '{http://schemas.openxmlformats.org/drawingml/2006/main}'
    root = ET.fromstring(xml)

    def linked(tx, source, words_):
        tx[:] = []
        ref = ET.SubElement(tx, C + 'strRef')
        ET.SubElement(ref, C + 'f').text = source
        cache = ET.SubElement(ref, C + 'strCache')
        ET.SubElement(cache, C + 'ptCount', val='1')
        ET.SubElement(ET.SubElement(cache, C + 'pt', idx='0'), C + 'v').text = words_
    if chart.get('title_cell'):
        title = root.find('.//' + C + 'title')
        linked(title.find(C + 'tx'), chart['title_cell'], chart['title'])
        overlay = title.find(C + 'overlay')          # order in the standard: tx, layout, overlay, spPr, txPr
        size = ET.fromstring(f'<c:txPr xmlns:c="{C[1:-1]}" xmlns:a="{A[1:-1]}"><a:bodyPr/><a:lstStyle/><a:p><a:pPr><a:defRPr sz="1200" b="1"/></a:pPr>'
                             '<a:endParaRPr lang="en-US"/></a:p></c:txPr>')
        title.insert(list(title).index(overlay) + 1, size)
    for series, source in zip(root.iter(C + 'ser'), chart.get('series_cells') or []):
        linked(series.find(C + 'tx'), source, series.find(C + 'tx/' + C + 'v').text)
    ET.register_namespace('c', C[1:-1])
    ET.register_namespace('a', A[1:-1])
    return ET.tostring(root, encoding='unicode')


# ---- 3. a book -------------------------------------------------------------------------------------
class Column:
    def __init__(self, name, kind, arg='', formula=None, sample=None, help=''):
        self.name, self.kind, self.arg, self.formula, self.sample, self.help = name, kind, arg, formula, sample, help


KINDS = {'text', 'phone', 'date', 'num', 'money', 'rate', 'pct', 'list', 'ref', 'whole', 'note', 'month'}


def columns(text):
    """'Name | kind arg ~ sample' per line; a formula: 'Name | =kind formula'. '?' after a name + text = its help line."""
    out = []
    for line in text.strip().splitlines():
        name, rest = (part.strip() for part in line.split(' | ', 1))
        if rest.startswith('='):
            kind, formula = rest[1:].split(' ', 1)
            out.append(Column(name, kind, formula=formula.strip()))
        else:
            rest, _, sample = rest.partition(' ~ ')
            kind, _, arg = rest.strip().partition(' ')
            out.append(Column(name, kind, arg.strip(), sample=sample.strip() or None))
        if out[-1].kind not in KINDS:
            raise ValueError(f'{name}: unknown kind {out[-1].kind}')
    return out


class Tab:
    def __init__(self, name, kind, about, cols='', rows=None, **more):
        self.name, self.kind, self.about, self.more = name, kind, about, more
        self.columns = columns(cols) if cols else []
        self.rows = rows or {'log': LOG_ROWS, 'list': LIST_ROWS}.get(kind, 0)

    @property
    def last(self):
        return self.rows + 1

    def index(self, name):
        for i, column in enumerate(self.columns):
            if column.name == name:
                return i
        raise KeyError(f'{self.name}: no column {name}')

    def area(self, name, outside=True):
        letter = _col(self.index(name))
        return (f"'{self.name}'!" if outside else '') + f'${letter}$2:${letter}${self.last}'


def log(name, about, cols, rows=LOG_ROWS, **more):
    return Tab(name, 'log', about, cols, rows, **more)


def people(name, about, cols, rows=LIST_ROWS, **more):
    return Tab(name, 'list', about, cols, rows, **more)


def months(name, about, source, formula, kind='money', red=None, rows=LIST_ROWS, since=None, until=None):
    """One row per name of a list tab, one column per month of the year. since, until: date columns of that list (joined, left):
    a month outside them is empty, never red."""
    return Tab(name, 'months', about, rows=rows, source=source, formula=formula, value=kind, red=red, since=since, until=until)


def by_month(about, *cols):
    """Tab 'By Month': 12 rows and a total. cols: (label, kind, formula with MS and ME, or {other label})."""
    tab = Tab('By Month', 'by_month', about, rows=13)
    tab.more['cols'] = cols
    return tab


def slip(name, about, number_from, title, lines, items=None, foot='Thank you', pick=3):
    """A page to print or to photograph: choose a number, everything else is looked up.
    number_from: 'Tab.Column'; lines: (label, kind, column); items: (tab, key column, [columns])."""
    wrong = [line[1] for line in lines if line[1] not in ('text', 'num', 'money', 'rate', 'date')]
    if wrong:                                      # any other word would print 0 on the page, a phone number too
        raise ValueError(f'{name}: a slip line cannot be {wrong}')
    return Tab(name, 'slip', about, source=number_from, title=title, lines=lines, items=items, foot=foot, pick=pick)


BUILT_IN = ('Start Here', 'Dashboard', 'Settings', 'Example', 'Instructions', 'Words')


class Book:
    """One workbook: tabs, menus, dashboard, words. today fixes the year and the example dates."""
    def __init__(self, spec, today=None, free=False):
        self.spec, self.today, self.free = spec, today or dt.date.today(), free
        self.key, self.title, self.accent = spec['key'], spec['title'], spec.get('accent', '#0F766E')
        self.tabs = [copy.copy(tab) for tab in spec['tabs']]          # the rows of a free edition never change the full one
        for tab in self.tabs:
            tab.rows = ROOM.get(self.key, {}).get(tab.name, tab.rows)
        _add_checks(self)
        if free:
            for tab in self.tabs:
                if tab.kind in ('log', 'list', 'months'):
                    tab.rows = min(tab.rows, 30)
        self.lists = dict(spec.get('lists') or {})
        self.settings = list(spec.get('settings') or [])          # (label, kind, value)
        self.first_month = spec.get('first_month', 4)
        self.year = self.today.year if self.today.month >= self.first_month else self.today.year - 1
        self.order, self.rows, self.made, self.trees = [], {}, {}, {}
        for month in MONTHS:
            self.word(month)
        self.pools = spec.get('pools') or {}

    # words
    def word(self, text):
        """The cell of the Words tab that shows this text in the chosen language."""
        if text not in self.rows:
            self.rows[text] = len(self.order) + 2
            self.order.append(text)
        return f"'Words'!$A${self.rows[text]}"

    def three(self, text):
        self.word(text)
        return f"'Words'!$B${self.rows[text]}:${_col(len(LANGUAGES))}${self.rows[text]}"

    def each(self, text):
        """The cells of a word that really differ (UPI is the same in every language)."""
        self.word(text)
        seen, out = set(), []
        for letter, (code, _name) in zip('BCDEFGH', LANGUAGES):
            value = translate(text, code)
            if value and value not in seen:
                seen.add(value)
                out.append(f"'Words'!${letter}${self.rows[text]}")
        return out

    def tab(self, name):
        for tab in self.tabs:
            if tab.name == name:
                return tab
        raise KeyError(f'{self.key}: no tab {name}')

    # lists and settings
    def list_letter(self, name):
        return _col(list(self.lists).index(name) + 1)

    def list_area(self, name):
        letter = self.list_letter(name)
        return f"'Settings'!${letter}${FIRST_SLOT}:${letter}${FIRST_SLOT + SLOTS - 1}"

    def slot(self, word):
        for name, options in self.lists.items():
            if word in options:
                return f"'Settings'!${self.list_letter(name)}${FIRST_SLOT + options.index(word)}"
        return None

    def setting(self, label):
        names = [s[0] for s in self.settings]
        return f"'Settings'!$B${EXTRA_ROW + names.index(label)}"

    # formulas
    def formula(self, text, tab=None, row=None, place=None, span=None, names=None):
        """Expand the small language. place: {column: cell} for a copy of the row elsewhere (Example tab)."""
        def is_word(m):
            cell, word = m[1], m[2]
            slot = self.slot(word)
            other = f'COUNTIF({self.three(word)},{cell})>0'
            return f'IF({cell}="",FALSE,' + (f'OR({cell}={slot},{other})' if slot else other) + ')'

        def look_up(m):
            tab_ = self.tab(m[3])
            key = tab_.columns[0].name
            found = f"INDEX([{m[3]}.{m[4]}],MATCH({m[2]},[{m[3]}.{key}],0))"
            return f'IFERROR({found}&"","")' if m[1] == 'LOOKT' else f'IFERROR(N({found}),0)'

        def month_sum(m):
            parts = [p.strip() for p in m[1].split('|')]
            low, high = span or ('MS', 'ME')
            more = ''.join(',' + p for p in parts[2:])
            return f'SUMIFS({parts[0]},{parts[1]},">="&{low},{parts[1]},"<"&{high}{more})'

        def month_count(m):
            parts = [p.strip() for p in m[1].split('|')]
            low, high = span or ('MS', 'ME')
            more = ''.join(',' + p for p in parts[1:])
            return f'COUNTIFS({parts[0]},">="&{low},{parts[0]},"<"&{high}{more})'
        out = text
        out = re.sub(r'\b(LOOKT|LOOK)\(([^|()]+)\|([^|()]+)\|([^|()]+)\)', look_up, out)
        out = re.sub(r'\bMSUM\(([^()]+)\)', month_sum, out)
        out = re.sub(r'\bMCOUNT\(([^()]+)\)', month_count, out)
        out = re.sub(r'\bIS\(([^|()]+)\|([^|()]+)\)', is_word, out)
        out = re.sub(r'\bMNUM\(([^()]+)\)', lambda m: self.month_number(m[1]), out)
        out = re.sub(r'\bW\(([^()]+)\)', lambda m: self.word(m[1]), out)
        out = re.sub(r'\bSET\(([^()]+)\)', lambda m: 'N(' + self.setting(m[1]) + ')', out)
        out = re.sub(r"\[([^\].]+)\.([^\]]+)\]", lambda m: self.tab(m[1]).area(m[2]), out)
        if tab is not None or place is not None:
            def cell(m):
                name, number = m[1].rstrip('#'), m[1].endswith('#')
                if name == 'ROW':
                    return str(row)
                if names and name in names:
                    ref = names[name]
                elif place is not None:
                    ref = place[name]
                else:
                    ref = f'${_col(tab.index(name))}{row}'
                return f'N({ref})' if number else ref
            out = re.sub(r'\{([^{}]+)\}', cell, out)
        if span:
            out = re.sub(r'\bMS\b', span[0], out)
            out = re.sub(r'\bME\b', span[1], out)
        out = re.sub(r'\bSTART\b', f"'Settings'!$B${START_ROW}", out)
        out = re.sub(r'\bSHOWN\b', f"'Settings'!$B${SHOWN_ROW}", out)
        return re.sub(r'\bWARN\b', "N('Settings'!$B$6)", out)

    def month_number(self, cell):
        """1-12 for a month name in any language."""
        out = '1'
        for letter in reversed('BCDEFGH'[:len(LANGUAGES)]):
            out = f"IFERROR(MATCH({cell},'Words'!${letter}$2:${letter}$13,0),{out})"
        return out

    def guarded(self, tab, column, row, place=None):
        """A calculated cell stays empty until the first column of its row is filled."""
        first = tab.columns[0]
        if column.formula.startswith('^'):           # the same name as in the same row of another tab
            other, name = column.formula[1:].split('.')
            source = self.tab(other)
            cell = f"'{other}'!${_col(source.index(name))}{row}"
            return f'IF({cell}="","",{cell})'
        ref = place[first.name] if place else f'$A{row}'
        body = self.formula(column.formula, tab, row, place)
        return f'IF({ref}="","",{body})'


# ---- 4. writing -------------------------------------------------------------------------------------
INPUT = {'text': 18, 'note': 18, 'phone': STYLE['phone'], 'date': 21, 'num': STYLE['number_input'], 'money': 20, 'rate': 20, 'pct': STYLE['number_input'],
         'list': 18, 'ref': 18, 'month': 18}
CALC = {'text': look.S_CALC_TEXT, 'money': 11, 'rate': 11, 'date': 12, 'num': look.S_INT, 'whole': look.S_INT, 'pct': look.S_PCT}
SHOW = {'money': look.S_SHOW_MONEY, 'rate': look.S_SHOW_MONEY, 'date': look.S_SHOW_DATE}
WIDTH = {'date': 13, 'money': 15, 'rate': 13, 'num': 10, 'whole': 10, 'pct': 10, 'phone': 16, 'note': 30, 'text': 20, 'list': 16, 'ref': 20, 'month': 14}
HELP = {'text': 'Type it in your own words.', 'note': 'Anything you want to remember.', 'phone': 'Type the phone number.',
        'date': 'Type a real date, like 24-12-2026.', 'num': 'Type a number.', 'money': 'Type the amount in rupees.',
        'rate': 'Type the rate in rupees.', 'pct': 'Type the percent, like 5.', 'list': 'Choose from the menu. You can change the words on the Settings tab.',
        'ref': 'Choose the name from the menu.', 'month': 'Choose the month.'}

COMMON_HELP = {'Old Balance': 'What was still open before this book began. A minus number lowers it, for a gift or a half month.'}


def _head_width(book, names, wide):
    """A heading may take two lines; its longest word must fit on one."""
    texts = [translate(names, code) or names for code, _ in LANGUAGES]
    longest = max(visual(w) for t in texts for w in t.split())
    width = max(wide, longest + 3.5)
    while max(lines_needed(t, width) for t in texts) > 2:
        width += 1
    return round(width, 1)


def _column_width(book, tab, column):
    """Room for the heading, for every menu word in every language and for the invented words of the example."""
    words_ = [WIDTH[column.kind]]
    if column.kind == 'list':
        words_ += [visual(translate(w, code) or w) + 3 for w in book.lists[column.arg] for code, _ in LANGUAGES]
    elif column.kind in ('text', 'note', 'ref') and not column.formula:
        words_ += [visual(row.get(column.name) or '') + 3 for row in samples(book, tab)]
    return _head_width(book, column.name, min(36, max(words_)))


def _header(wb, book, sheet, names_and_calc):
    for c, (name, calculated) in enumerate(names_and_calc):
        sheet['cells'][1, c] = (None, look.S_CALC_HEADER if calculated else S_HEADER, book.word(name))
    sheet['heights'] = {**(sheet.get('heights') or {}), 1: 44}


def _table(wb, book, tab):
    widths = [_column_width(book, tab, c) for c in tab.columns]
    sheet = wb.add_sheet(tab.name, widths=widths, freeze=True)
    _header(wb, book, sheet, [(c.name, bool(c.formula)) for c in tab.columns])
    sheet['filter'] = f'A1:{_col(len(tab.columns) - 1)}{tab.last}'
    sheet['hidden_cols'] = [c for c, column in enumerate(tab.columns) if column.name in HELPERS]
    for row in range(2, tab.last + 1):
        for c, column in enumerate(tab.columns):
            if column.formula:
                sheet['cells'][row, c] = (None, CALC[column.kind], book.guarded(tab, column, row))
            else:
                sheet['cells'][row, c] = (None, INPUT[column.kind], None)
    menus, limits = [], []
    for c, column in enumerate(tab.columns):
        area = f'{_col(c)}2:{_col(c)}{tab.last}'
        if column.formula:
            continue
        if column.kind == 'list':
            menus.append((area, book.list_area(column.arg)))
        elif column.kind == 'ref':
            other = book.tab(column.arg)
            menus.append((area, other.area(other.columns[0].name)))
        elif column.kind == 'month':
            menus.append((area, "'Words'!$A$2:$A$13"))
        elif column.kind == 'pct':
            limits.append((area, 0, 100))
    sheet['formula_validations'], sheet['number_limits'] = menus, limits
    sheet['conditions'] = _repair_colours(book, tab) + [(f'{_col(tab.index(name))}2:{_col(tab.index(name))}{tab.last}', book.formula(rule, tab, 2), *more)
                           for name, rule, *more in tab.more.get('colours', ())]
    return sheet


def _months_tab(wb, book, tab):
    source = book.tab(tab.more['source'])
    first = source.columns[0]
    widths = [_head_width(book, first.name, 20)] + [13.5] * 12 + [15]
    sheet = wb.add_sheet(tab.name, widths=widths, freeze=True)
    sheet['heights'] = {1: 44}
    sheet['cells'][1, 0] = (None, look.S_CALC_HEADER, book.word(first.name))
    for k in range(12):
        sheet['cells'][1, k + 1] = (None, look.S_CALC_HEADER, book.formula(f"INDEX('Words'!$A$2:$A$13,MONTH(EDATE(START,{k})))"))
    sheet['cells'][1, 13] = (None, look.S_CALC_HEADER, book.word('Whole year'))
    style = STYLE['rupee_calc'] if tab.more['value'] == 'money' else CALC[tab.more['value']]
    dates = [f"'{source.name}'!${_col(source.index(tab.more[w]))}" if tab.more.get(w) else None for w in ('since', 'until')]
    tab.rows = min(tab.rows, source.rows)
    for row in range(2, tab.rows + 2):
        name = f"'{source.name}'!$A${row}"
        sheet['cells'][row, 0] = (None, look.S_CALC_TEXT, f'IF({name}="","",{name})')
        for k in range(12):
            span = (book.formula(f'EDATE(START,{k})'), book.formula(f'EDATE(START,{k + 1})'))
            body = book.formula(tab.more['formula'], None, row, {}, span, names={'NAME': f'$A{row}'}).replace('MONTHNO', f'{k + 1}')
            if tab.more.get('red'):                  # nothing to pay before joining, after leaving, or in a month still to come
                away = [f'{span[0]}>TODAY()'] + ([f'{span[1]}<=N({dates[0]}{row})'] if dates[0] else []) + ([f'AND(N({dates[1]}{row})>0,{span[0]}>N({dates[1]}{row}))'] if dates[1] else [])
                body = f'IF(AND({body}=0,OR({",".join(away)})),"",{body})'
            sheet['cells'][row, k + 1] = (None, style, f'IF($A{row}="","",{body})')
        sheet['cells'][row, 13] = (None, style, f'IF($A{row}="","",SUM($B{row}:$M{row}))')
    if tab.more.get('red'):                          # a month that has begun and is still at zero
        sheet['conditions'] = [(f'{_col(k + 1)}2:{_col(k + 1)}{tab.rows + 1}', f'AND($A2<>"",{_col(k + 1)}2<>"",N({_col(k + 1)}2)<=0,N({_col(k + 1)}${tab.rows + 3})=1)', 0) for k in range(12)]
        for k in range(12):
            sheet['cells'][tab.rows + 3, k + 1] = (None, look.S_NOTE, f'IF({book.formula(f"EDATE(START,{k})")}<=TODAY(),1,0)')
        sheet['cells'][tab.rows + 3, 0] = (None, look.S_NOTE, book.word('Month has begun (1 = yes)'))
    return sheet


def _by_month(wb, book, tab):
    cols = tab.more['cols']
    widths = [21] + [_head_width(book, label, 16) for label, _k, _f in cols]
    sheet = wb.add_sheet(tab.name, widths=widths, freeze=True)
    _header(wb, book, sheet, [('Month', True)] + [(label, True) for label, _k, _f in cols])
    letters = {label: _col(i + 1) for i, (label, _k, _f) in enumerate(cols)}
    for k in range(12):
        row = k + 2
        sheet['cells'][row, 0] = (None, look.S_CALC_TEXT, book.formula(f"INDEX('Words'!$A$2:$A$13,MONTH(EDATE(START,{k})))"))
        span = (book.formula(f'EDATE(START,{k})'), book.formula(f'EDATE(START,{k + 1})'))
        for c, (label, kind, formula) in enumerate(cols, 1):
            place = {name: f'${letter}{row}' for name, letter in letters.items()}
            sheet['cells'][row, c] = (None, STYLE['rupee_calc'] if kind == 'money' else CALC[kind], book.formula(formula, None, row, place, span))
    sheet['cells'][14, 0] = (None, look.S_SHOW_BOLD, book.word('Whole year'))
    for c, (label, kind, _f) in enumerate(cols, 1):
        sheet['cells'][14, c] = (None, CALC[kind], f'SUM({_col(c)}2:{_col(c)}13)')
        if label in tab.more.get('minus', ()) or '-' in _f:
            sheet.setdefault('conditions', []).append((f'{_col(c)}2:{_col(c)}14', f'N({_col(c)}2)<0', 0))
    return sheet


def _slip(wb, book, tab):
    source_tab, column = tab.more['source'].split('.')
    source = book.tab(source_tab)
    key = source.area(column)
    sheet = wb.add_sheet(tab.name, widths=[26, 22, 14, 16, 18], freeze=True)
    cells = sheet['cells']
    cells[1, 0] = (None, look.S_BAND, f"IF('Settings'!$B$7=\"\",{book.word(tab.more['title'])},'Settings'!$B$7)")
    for c in range(1, 5):
        cells[1, c] = (None, look.S_BAND, None)
    cells[2, 0] = (None, look.S_NOTE, book.word('Choose the number in the yellow cell. Print the page or send a photo of it.'))
    cells[3, 0] = (None, look.S_SECTION, book.word(tab.more['title']))
    for c in range(1, 5):
        cells[3, c] = (None, look.S_SECTION, None)
    cells[4, 0] = (None, S_BOLD, book.word(column))
    cells[4, 1] = (None, look.S_CHOICE, None)
    sheet['formula_validations'] = [('B4', key)]
    row = 5
    for label, kind, name in tab.more['lines']:
        cells[row, 0] = (None, S_BOLD, book.word(label))
        if name.startswith('='):
            body = book.formula(name[1:], None, row, {}, names={'NUMBER': '$B$4'})
        else:
            body = f"INDEX({source.area(name)},MATCH($B$4,{key},0))"
            body = f'N({body})' if kind != 'text' else f'{body}&""'
        style = {'money': STYLE['rupee_show'], 'rate': look.S_SHOW_MONEY, 'date': look.S_SHOW_DATE}.get(kind, look.S_SHOW_TEXT)
        cells[row, 1] = (None, style, f'IF($B$4="","",IFERROR({body},""))')
        row += 1
    if tab.more.get('items'):
        name, key_column, shown = tab.more['items']
        lines = book.tab(name)
        row += 1
        head = row
        cells[head, 0] = (None, look.S_CALC_HEADER, book.word(shown[0]))
        for c, item in enumerate(shown[1:], 1):
            cells[head, c] = (None, look.S_CALC_HEADER, book.word(item))
        for k in range(12):
            row += 1
            for c, item in enumerate(shown):
                kind = lines.columns[lines.index(item)].kind
                body = f'INDEX({lines.area(item)},MATCH($B$4&"-{k + 1}",{lines.area(key_column)},0))'
                body += '&""' if kind in ('text', 'ref', 'list', 'note') else ''
                cells[row, c] = (None, {'money': look.S_SHOW_MONEY, 'rate': look.S_SHOW_MONEY}.get(kind, look.S_SHOW_TEXT), f'IF($B$4="","",IFERROR({body},""))')
        row += 1
    row += 1
    cells[row, 0] = (None, look.S_NOTE, book.word(tab.more['foot']))
    sheet['merges'] = ['A1:E1', 'A2:E2', 'A3:E3', f'A{row}:E{row}']
    sheet['heights'] = {1: 34, 2: 34}
    sheet['gridlines'] = False
    return sheet


def _settings(wb, book):
    count = len(book.lists)
    labels = ['Language', 'Name of your shop or group', 'Month shown on the Dashboard'] + [label for label, _k, _v in book.settings]
    widths = [max(38, round(max(visual(translate(t, code) or t) for t in labels for code, _ in LANGUAGES) * 1.08 + 3, 1)), 22] + [22] * max(2, count)
    for i, name in enumerate(book.lists):
        texts = [translate(w, code) or w for w in [name] + list(book.lists[name]) for code, _ in LANGUAGES]
        widths[i + 1] = max(widths[i + 1], round(max(map(visual, texts)) + 3, 1))
    sheet = wb.add_sheet('Settings', widths=widths, freeze=True)
    cells = sheet['cells']
    cells[1, 0] = (None, look.S_BAND, book.word('Settings'))
    for c in range(1, count + 1):
        cells[1, c] = (None, look.S_BAND, None)
    cells[2, 0] = (None, look.S_NOTE, book.word('Change the yellow cells first. Every heading, menu and total follows this tab.'))
    rows = [(3, 'Language'), (4, 'Year in which your book starts'), (5, 'First month of your year'), (6, 'Warn me this many days before'),
            (7, 'Name of your shop or group')]
    for row, label in rows:
        cells[row, 0] = (None, S_BOLD, book.word(label))
    cells[3, 1] = ('English', look.S_CHOICE, None)
    cells[3, 2] = ('भाषा / భాష / Language', look.S_NOTE, None)
    cells[4, 1] = (book.year, look.S_CHOICE, None)
    cells[5, 1] = (None, look.S_CHOICE, f"'Words'!$A${book.first_month + 1}")          # follows the language until somebody chooses another month
    cells[6, 1] = (book.spec.get('warn', 3), look.S_CHOICE, None)
    cells[7, 1] = (None, look.S_CHOICE, None)
    limits = [('B4', 1901, 2199), ('B6', 0, 365)]
    for i, (label, kind, value) in enumerate(book.settings):
        cells[EXTRA_ROW + i, 0] = (None, S_BOLD, book.word(label))
        cells[EXTRA_ROW + i, 1] = (value, look.S_CHOICE, None)
        if kind == 'pct':
            limits.append((f'B{EXTRA_ROW + i}', 0, 100))
    cells[START_ROW, 0] = (None, S_BOLD, book.word('Your year starts on'))
    first = book.month_number('$B$5')
    year = 'IF(N($B$4)<1901,2027,INT(N($B$4)))'
    cells[START_ROW, 1] = (None, 12, f'DATE({year},{first},1)')
    cells[SHOWN_ROW, 0] = (None, S_BOLD, book.word('Month shown on the Dashboard'))
    shown = book.month_number("'Dashboard'!$B$3")
    cells[SHOWN_ROW, 1] = (None, 12, f'DATE({year}+IF({shown}<{first},1,0),{shown},1)')
    cells[FIRST_SLOT - 1, 0] = (None, S_HEADER, book.word('Your menu words'))
    for i, (name, options) in enumerate(book.lists.items(), 1):
        cells[FIRST_SLOT - 1, i] = (None, S_HEADER, book.word(name))
        for k in range(SLOTS):
            cells[FIRST_SLOT + k, i] = (None, 18, book.word(options[k])) if k < len(options) else (None, 18, None)
    for k in range(SLOTS):
        cells[FIRST_SLOT + k, 0] = (k + 1, look.S_NOTE, None)
    sheet['validations'] = [('B3', [name for _code, name in LANGUAGES])]
    sheet['formula_validations'] = [('B5', "'Words'!$A$2:$A$13")]
    sheet['number_limits'] = limits
    sheet['merges'] = [f'A2:{_col(max(1, count))}2']
    sheet['heights'] = {1: 32, 2: 36, FIRST_SLOT - 1: 24}
    return sheet


def _words_tab(wb, book):
    sheet = wb.add_sheet('Words', widths=[44] * (len(LANGUAGES) + 1), freeze=True)
    cells = sheet['cells']
    for c, name in enumerate(['Shown now'] + [n for _c, n in LANGUAGES]):
        cells[1, c] = (name, look.S_CALC_HEADER if not c else S_HEADER, None)
    chosen = "'Settings'!$B$3"
    for text in book.order:
        row = book.rows[text]
        shown = f'$B{row}'
        for c, (_code, name) in enumerate(LANGUAGES[1:], 2):
            shown = f'IF({chosen}="{name}",IF(${_col(c)}{row}="",$B{row},${_col(c)}{row}),{shown})'
        cells[row, 0] = (None, look.S_CALC_TEXT, shown)
        for c, (code, _name) in enumerate(LANGUAGES, 1):
            cells[row, c] = (translate(text, code) or None, 18, None)
    return sheet


# ---- 5. dashboard --------------------------------------------------------------------------------------
NUMBERS = ('money', 'num', 'rate', 'pct')


def _named(book, tab):
    """The first column of this tab is a name or number that other tabs look up: it may stand there only once."""
    return tab.kind in ('log', 'list') and not tab.columns[0].formula and (tab.kind == 'list' or bool(_rows_that_name(book, tab)))


def _rows_that_name(book, tab):
    return [(t, c) for t in book.tabs if t.kind in ('log', 'list') for c in t.columns if c.kind == 'ref' and not c.formula and c.arg == tab.name]


def _add_checks(book):
    """Two hidden columns in every list of names: is the name there twice, and how many rows of other tabs use it."""
    for tab in book.tabs:
        if not _named(book, tab):
            continue
        name, same = tab.columns[0].name, f'COUNTIF([{tab.name}.{tab.columns[0].name}],{{{tab.columns[0].name}}})'
        used = '+'.join(f'COUNTIF([{t.name}.{c.name}],{{{name}}})' for t, c in _rows_that_name(book, tab))
        tab.columns = tab.columns + [Column('Twice', 'num', formula=f'IF({same}>1,1,0)')] + ([Column('Used', 'num', formula=f'({used})/MAX(1,{same})')] if used else [])


def _repair_colours(book, tab):
    """Red cells: a word where a number or a date belongs ("500/-"), a name written twice."""
    out = []
    for c, column in enumerate(tab.columns):
        cell, area = f'{_col(c)}2', f'{_col(c)}2:{_col(c)}{tab.last}'
        if not column.formula and column.kind in NUMBERS + ('date',):
            out.append((area, f'ISTEXT(${cell})', 0))
    if _named(book, tab):
        out.append((f'A2:A{tab.last}', f'AND($A2<>"",COUNTIF($A$2:$A${tab.last},$A2)>1)', 0))
    return out


def _to_repair(book):
    """The number of cells to repair: words in number cells, names written twice, names that are not in their list."""
    parts = []
    for tab in book.tabs:
        if tab.kind not in ('log', 'list'):
            continue
        for column in tab.columns:
            if not column.formula and column.kind in NUMBERS:
                parts.append(f'COUNTA({tab.area(column.name)})-COUNT({tab.area(column.name)})')
            elif not column.formula and column.kind == 'ref':
                parts.append(f'COUNTA({tab.area(column.name)})')
        names = [c.name for c in tab.columns]
        if 'Twice' in names:
            parts.append(f'SUM({tab.area("Twice")})')
        if 'Used' in names:
            parts[-1] += f'-ROUND(SUM({tab.area("Used")}),0)'
    return '+'.join(parts)


def _wrong_dates(book, tab, name):
    """Outside the year, not a real date (24.12.2026), or no date in a row that is filled."""
    area = tab.area(name)
    other = next((c for c in tab.columns if not c.formula and c.name != name), None)
    empty = f'+COUNTIFS({area},"",{tab.area(other.name)},"<>")' if other else ''
    return f'COUNTIF({area},"<"&{book.formula("START")})+COUNTIF({area},">="&{book.formula("EDATE(START,12)")})+COUNTA({area})-COUNT({area}){empty}'


def dashboard_layout(book):
    """Rows of the parts, shared by the writer, the pictures and the tests."""
    top = book.spec['dashboard'].get('top')
    row = 13
    out = {'top': row, 'check': 10}
    row += (TOP + 3) if top else 0
    out['months'] = row
    row += 16
    out['group'] = row
    return out


def _dashboard(wb, book):
    spec, at = book.spec['dashboard'], dashboard_layout(book)
    sheet = wb.add_sheet('Dashboard', widths=[25, 20, 17, 17, 17, 17, 3], freeze=True)
    cells, merges, conditions = sheet['cells'], [], []

    def put(row, c, style, formula=None, value=None):
        cells[row, c] = (value, style, formula)

    def section(row, text):
        put(row, 0, look.S_SECTION, book.word(text))
        for c in range(1, 6):
            put(row, c, look.S_SECTION)
        merges.append(f'A{row}:F{row}')
    put(1, 0, look.S_BAND, book.word(book.title))
    put(2, 0, look.S_NOTE, book.word('Choose the month in the yellow cell. Everything else fills in by itself.'))
    for c in range(1, 6):
        put(1, c, look.S_BAND)
    merges += ['A1:F1', 'A2:F2']
    put(3, 0, S_BOLD, book.word('Month'))
    put(3, 1, look.S_CHOICE, "INDEX('Words'!$A$2:$A$13,MONTH(TODAY()))")       # this month, until somebody chooses another one
    put(3, 2, look.S_SHOW_BOLD, f'YEAR({book.formula("SHOWN")})')
    span = (book.formula('SHOWN'), book.formula('EDATE(SHOWN,1)'))
    kinds = {'money': STYLE['rupee_big'], 'num': look.S_KPI_NUM, 'pct': look.S_KPI_PCT if hasattr(look, 'S_KPI_PCT') else look.S_KPI_NUM, 'text': look.S_KPI_TEXT}
    for i, (label, kind, formula, *warn) in enumerate(spec['cards'][:6]):
        row, c = 5 + 2 * (i // 3) + (i // 3), 2 * (i % 3)
        put(row, c, look.S_KPI_LABEL, book.word(label)); put(row, c + 1, look.S_KPI_LABEL)
        put(row + 1, c, kinds[kind], book.formula(formula, span=span)); put(row + 1, c + 1, kinds[kind])
        merges += [f'{_col(c)}{row}:{_col(c + 1)}{row}', f'{_col(c)}{row + 1}:{_col(c + 1)}{row + 1}']
        if warn:
            conditions.append((f'{_col(c)}{row + 1}', f'N({_col(c)}{row + 1})>0', 0 if warn[0] == 'red' else 1))
    dated = [(t, next(c.name for c in t.columns if c.kind == 'date' and not c.formula)) for t in book.tabs
             if t.kind == 'log' and any(c.kind == 'date' and not c.formula for c in t.columns) and not t.more.get('undated')]
    outside = '+'.join(_wrong_dates(book, t, n) for t, n in dated)
    if dated:
        put(at['check'], 0, look.S_NOTE, book.word('Rows with a wrong or missing date (should be 0)'))
        for c in range(1, 4):
            put(at['check'], c, look.S_NOTE)
        put(at['check'], 4, look.S_INT, outside)
        merges.append(f'A{at["check"]}:D{at["check"]}')
        conditions.append((f'E{at["check"]}', f'N(E{at["check"]})>0', 0))
    row = at['check'] + 1
    put(row, 0, look.S_NOTE, book.word('Cells to repair: a word in a money cell, a name written twice or not in your list (should be 0)'))
    for c in range(1, 4):
        put(row, c, look.S_NOTE)
    put(row, 4, look.S_INT, _to_repair(book))
    merges.append(f'A{row}:D{row}')
    conditions.append((f'E{row}', f'N(E{row})>0', 0))
    top = spec.get('top')
    if top:                                          # (title, tab, order column, 'large'|'small', [shown columns])
        title, name, order, way, shown = top
        tab, row = book.tab(name), at['top']
        section(row, title)
        for c, item in enumerate(shown):
            put(row + 1, c, look.S_CALC_HEADER, book.word(item))
        area = tab.area(order)
        for k in range(TOP):
            r = row + 2 + k
            found = f'MATCH({"LARGE" if way == "large" else "SMALL"}({area},{k + 1}),{area},0)'
            for c, item in enumerate(shown):
                kind = tab.columns[tab.index(item)].kind
                text_ = kind in ('text', 'phone', 'list', 'ref', 'note')
                body = f'INDEX({tab.area(item)},{found})' + ('&""' if text_ else '')
                put(r, c, STYLE['rupee_calc'] if kind == 'money' else CALC.get(kind, look.S_CALC_TEXT), f'IFERROR({body},"")')
        sheet['heights'] = {row + 1: 40}
    row = at['months']
    by = next(t for t in book.tabs if t.kind == 'by_month')
    shown = spec['months']
    section(row, 'The year by month')
    put(row + 1, 0, look.S_CALC_HEADER, book.word('Month'))
    labels = [label for label, _k, _f in by.more['cols']]
    for c, label in enumerate(shown, 1):
        put(row + 1, c, look.S_CALC_HEADER, book.word(label))
    for k in range(13):
        put(row + 2 + k, 0, look.S_CALC_TEXT if k < 12 else look.S_SHOW_BOLD, f"'By Month'!$A${k + 2}")
        for c, label in enumerate(shown, 1):
            kind = by.more['cols'][labels.index(label)][1]
            put(row + 2 + k, c, STYLE['rupee_calc'] if kind == 'money' else CALC[kind], f"'By Month'!${_col(labels.index(label) + 1)}${k + 2}")
            if k == 0:
                conditions.append((f'{_col(c)}{row + 2}:{_col(c)}{row + 14}', f'N({_col(c)}{row + 2})<0', 0))
    first, last = row + 2, row + 13
    name = "'Dashboard'!"
    in_chart = spec.get('chart') or shown[:2]
    title = spec.get('chart_title') or 'The year by month'
    charts = [{'title': title, 'title_cell': book.word(title), 'categories': f'{name}$A${first}:$A${last}',
               'series': [(label, f'{name}${_col(shown.index(label) + 1)}${first}:${_col(shown.index(label) + 1)}${last}') for label in in_chart],
               'series_cells': [book.word(label) for label in in_chart], 'col': 7, 'row': 2, 'to_col': 15, 'to_row': 17}]
    group = spec.get('group')
    if group:                                        # (title, tab, column, amount column, date column)
        title, name_, column, amount, date = group
        tab, row = book.tab(name_), at['group']
        c_ = tab.columns[tab.index(column)]
        section(row, title)
        for c, text in enumerate((column, amount if amount else 'Count', 'Share', 'Order')):
            if c < 3:
                put(row + 1, c, look.S_CALC_HEADER, book.word(text))
                put(row + 8, c, look.S_CALC_HEADER, book.word(text))
        full = row + 9
        options = book.lists[c_.arg] if c_.kind == 'list' else [None] * 40
        end = full + (SLOTS if c_.kind == 'list' else 40) - 1
        year = f',{tab.area(date)},">="&{book.formula("START")},{tab.area(date)},"<"&{book.formula("EDATE(START,12)")})' if date else ')'
        money = tab.columns[tab.index(amount)].kind == 'money' if amount else False
        style = STYLE['rupee_calc'] if money else look.S_INT

        def total(what):
            return (f'SUMIFS({tab.area(amount)},{tab.area(column)},{what}' if amount else f'COUNTIFS({tab.area(column)},{what}') + year
        for k in range(end - full + 1):
            r = full + k
            if c_.kind == 'list':
                label = f"'Settings'!${book.list_letter(c_.arg)}${FIRST_SLOT + k}"
                extra = ''.join(f'+IF({w}=$A{r},0,{total(w)})' for w in book.each(options[k])) if k < len(options) else ''
            else:
                other = book.tab(c_.arg)
                label, extra = f"'{other.name}'!$A${k + 2}", ''
            put(r, 0, look.S_CALC_TEXT, f'IF({label}="","",{label})')
            put(r, 1, style, f'IF($A{r}="","",{total(f"$A{r}")}{extra})')
            put(r, 2, look.S_PCT, f'IF(OR($A{r}="",SUM($B${full}:$B${end})<=0),"",N($B{r})/SUM($B${full}:$B${end}))')
            put(r, 3, STYLE['hidden'], f'IF(N($B{r})<=0,"",$B{r}-{k + 1}/10000000)')
        order = f'$D${full}:$D${end}'
        for k in range(5):
            r = row + 2 + k
            for c, letter in enumerate('ABC'):
                put(r, c, (look.S_CALC_TEXT, style, look.S_PCT)[c], f'IFERROR(INDEX(${letter}${full}:${letter}${end},MATCH(LARGE({order},{k + 1}),{order},0)),"")')
        charts.append({'title': title, 'title_cell': book.word(title), 'categories': f'{name}$A${row + 2}:$A${row + 6}', 'values': f'{name}$B${row + 2}:$B${row + 6}',
                       'series': [(title, f'{name}$B${row + 2}:$B${row + 6}')], 'series_cells': [book.word(title)], 'bars': True, 'col': 7, 'row': 18, 'to_col': 15, 'to_row': 33})
    sheet.update(merges=merges, conditions=conditions, charts=charts, gridlines=False)
    sheet['formula_validations'] = [('B3', "'Words'!$A$2:$A$13")]
    sheet['heights'] = {**(sheet.get('heights') or {}), 1: 36, 2: 34, 5: 34, 6: 32, 8: 34, 9: 32, at['check']: 22, at['check'] + 1: 34, at['months'] + 1: 40}
    if group:
        sheet['heights'].update({at['group'] + 1: 40, at['group'] + 8: 40})
    return sheet


# ---- 6. start, instructions, example ---------------------------------------------------------------------
GENERAL_STEPS = ['Open the Settings tab. Choose your language, the year and the first month.',
                 'Look at the Example tab. Its rows are invented and never enter your totals.']
PHONE_STEPS = ['Only a phone? Install the free Google Sheets app and open this file with it.',
               'To send a page on WhatsApp, take a screenshot of the Dashboard or of the printed page.',
               'Save one copy in another place every month.']
GOOD_TO_KNOW = ['Type only the number: 500, not 500/-. The sheet writes the rupee sign.', 'Two people with the same name? Add a second word, like Ravi Shop and Ravi Home.',
                'Pale blue cells: you type. Grey cells: they fill in by themselves.',
                'You can change the language on any day. Your old rows still count.',
                'Next year: save a new copy, clear your rows and change the year on the Settings tab.',
                'Locked cells have no password: Review > Unprotect Sheet.',
                'This workbook only keeps your own records. It gives no tax, legal or money advice.']


def _text_rows(sheet, book, lines, width):
    heights = {}
    for row, (text, style) in enumerate(lines, 1):
        if not text:
            continue
        sheet['cells'][row, 0] = (None, style, text if text.startswith("'") else book.word(text))
        if not text.startswith("'"):
            need = max(lines_needed(translate(text, code) or text, width) for code, _ in LANGUAGES)
            heights[row] = 36 if style == look.S_BAND else 8 + 17 * need
    sheet['heights'] = heights


def _start(wb, book):
    sheet = wb.add_sheet('Start Here', widths=[92], freeze=True)
    S = look
    lines = [(book.title, S.S_BAND), (book.spec['who'], S.S_NOTE), ('Language: choose it on the Settings tab  ·  भाषा: Settings टैब पर चुनें  ·  భాష: Settings ట్యాబ్‌లో ఎంచుకోండి', None), ('', 0),
             ('How to start', S.S_SECTION)]
    steps = GENERAL_STEPS + list(book.spec['steps'])
    PARA = STYLE['para']
    lines += [(step, PARA) for step in steps]
    lines += [('', 0), ('The tabs of this workbook', S.S_SECTION)]
    for tab in book.tabs:
        lines.append((('tab', tab.name, tab.about), PARA))
    lines += [('', 0), ('On a phone', S.S_SECTION)] + [(t, PARA) for t in PHONE_STEPS]
    lines += [('', 0), ('Good to know', S.S_SECTION)] + [(t, PARA) for t in GOOD_TO_KNOW]
    heights, number = {}, 0
    for row, (text, style) in enumerate(lines, 1):
        if not text:
            continue
        if isinstance(text, tuple):
            _, name, about = text
            sheet['cells'][row, 0] = (None, PARA, f'"{name}: "&{book.word(about)}')
            shown = [f'{name}: ' + (translate(about, code) or about) for code, _ in LANGUAGES]
        elif style is None:
            sheet['cells'][row, 0] = (text, PARA, None)
            shown = [text + ' ' * 9]
        else:
            if text in steps:
                number += 1
                sheet['cells'][row, 0] = (None, PARA, f'"{number}. "&{book.word(text)}')
            else:
                sheet['cells'][row, 0] = (None, style, book.word(text))
            shown = [translate(text, code) or text for code, _ in LANGUAGES]
        heights[row] = 38 if style == look.S_BAND else 8 + 17 * max(lines_needed(t, 88) for t in shown)
    sheet['heights'], sheet['gridlines'] = heights, False
    return sheet


def _instructions(wb, book):
    sheet = wb.add_sheet('Instructions', widths=[34, 25, 74], freeze=True)
    cells, heights = sheet['cells'], {1: 34}
    cells[1, 0] = (None, look.S_BAND, book.word('What every column does'))
    cells[1, 1] = (None, look.S_BAND, None); cells[1, 2] = (None, look.S_BAND, None)
    row = 2
    for tab in book.tabs:
        row += 1
        cells[row, 0] = (tab.name, look.S_SECTION, None)
        cells[row, 1] = (None, look.S_SECTION, None)
        cells[row, 2] = (None, STYLE['section_para'], book.word(tab.about))
        heights[row] = 8 + 21 * max(lines_needed(translate(tab.about, code) or tab.about, 54) for code, _ in LANGUAGES)
        rows = [(c.name, bool(c.formula), c.help or book.spec.get('help', {}).get(c.name) or COMMON_HELP.get(c.name) or ('Fills in by itself.' if c.formula else HELP[c.kind])) for c in tab.columns if c.name not in HELPERS]
        for name, calculated, help_ in rows:
            row += 1
            cells[row, 0] = (None, look.S_SHOW_BOLD, book.word(name))
            cells[row, 1] = (None, look.S_SHOW_TEXT, book.word('Fills in by itself' if calculated else 'You type'))
            cells[row, 2] = (None, STYLE['para'], book.word(help_))
            heights[row] = 6 + 17 * max(lines_needed(translate(help_, code) or help_, 70) for code, _ in LANGUAGES)
        row += 1
    sheet['merges'], sheet['heights'], sheet['gridlines'] = ['A1:C1'], heights, False
    return sheet


def example_tab_of(book):
    return book.tab(book.spec.get('example') or next(t.name for t in book.tabs if t.kind == 'log'))


def _own_cells_only(book, tab, column):
    if not column.formula:
        return True
    text = column.formula
    if re.search(r'\[|LOOK|MSUM|MCOUNT', text):
        return False
    return all(_own_cells_only(book, tab, tab.columns[tab.index(n.rstrip('#'))]) for n in re.findall(r'\{([^{}]+)\}', text) if n.rstrip('#') != 'ROW')


def _example(wb, book):
    tab = example_tab_of(book)
    shown = [c for c in tab.columns if _own_cells_only(book, tab, c) and c.name not in HELPERS]
    rows = samples(book, tab)[:14]
    sheet = wb.add_sheet('Example', widths=[_column_width(book, tab, c) for c in shown], freeze=True)
    cells = sheet['cells']
    last = max(3, len(shown) - 1)
    cells[1, 0] = (None, look.S_BAND, f'{book.word("Example")}&": {tab.name}"')
    cells[2, 0] = (None, look.S_NOTE, book.word('Look at the Example tab. Its rows are invented and never enter your totals.'))
    order = {c.name: i for i, c in enumerate(shown)}
    fixed = f'DATE({book.today.year},{book.today.month},{book.today.day})'
    for c, column in enumerate(shown):
        cells[3, c] = (None, look.S_CALC_HEADER if column.formula else S_HEADER, book.word(column.name))
        for k, row in enumerate(rows):
            r = k + 4
            if column.formula:
                place = {n: f'${_col(i)}{r}' for n, i in order.items()}
                cells[r, c] = (None, CALC[column.kind], book.guarded(tab, column, r, place).replace('TODAY()', fixed))
                continue
            value = row.get(column.name)
            if column.kind in ('list', 'month') and value:
                cells[r, c] = (None, look.S_SHOW_TEXT, book.word(value))
                continue
            value = (value - dt.date(1899, 12, 30)).days if isinstance(value, dt.date) else value
            cells[r, c] = (value, SHOW.get(column.kind, look.S_SHOW_TEXT), None)
    sheet['merges'] = [f'A1:{_col(last)}1', f'A2:{_col(last)}2']
    sheet['heights'] = {1: 32, 2: 34, 3: 44}
    return sheet


# ---- 7. invented rows ----------------------------------------------------------------------------------
PEOPLE = ('Ravi Kumar', 'Lakshmi Devi', 'Imran Shaik', 'Sunita Sharma', 'Venkatesh Rao', 'Mary Joseph', 'Anil Verma', 'Padma Reddy', 'Farida Begum', 'Suresh Naidu',
          'Kavita Joshi', 'Ramesh Babu', 'Deepa Nair', 'Arjun Singh', 'Sita Mahalakshmi', 'Gopal Das', 'Nandini Rao', 'Yusuf Ali', 'Bhavani Prasad', 'Meena Kumari')


def samples(book, tab, count=None):
    """Believable invented rows [{column: value}], always the same for the same day. Menu words are English here."""
    key = tab.name, count
    if key not in book.made:                         # a tab that looks up another one asks for the same rows many times
        book.made[key] = _make_samples(book, tab, count)
    return [dict(row) for row in book.made[key]]


def _make_samples(book, tab, count):
    rng = random.Random(zlib.crc32(f'{book.key}|{tab.name}'.encode()))
    count = count or tab.more.get('sample', 12 if tab.kind == 'list' else 60)
    count = min(count, tab.rows)
    start = dt.date(book.year, book.first_month, 1)
    days = max(30, (book.today - start).days)
    out, seen = [], {}
    if tab.more.get('sample_rows'):                  # rows that must fit another tab exactly (rents, fees)
        return tab.more['sample_rows'](book, rng)[:tab.rows]
    for k in range(count):
        row, typed = {}, [c for c in tab.columns if not c.formula]
        for column in sorted(typed, key=lambda c: (c.sample or '').startswith('for ')):      # a text that follows a menu word comes after it
            row[column.name] = _sample(book, tab, column, k, count, row, rng, start, days, seen)
        out.append({c.name: row[c.name] for c in typed})
    return out


# What an invented row says for each menu word of the column before it ("text ~ for Expense Type"), so that rows make sense.
FITS = {
    'Rent': 'Rent for the month', 'Building rent': 'Rent for the building', 'Electricity': 'Current bill', 'Staff': ['Helper pay', 'Half day helper'], 'Helper': ['Helper pay', 'Half day helper'],
    'Transport': ['Auto for goods', 'Goods van'], 'Shop repair': ['Shutter repair', 'New bulb'], 'Tea and small costs': ['Tea', 'Paper and pens'], 'Goods for the shop': ['New stock', 'Packing covers'],
    'Tools': ['Drill bits', 'Screwdriver set'], 'Books and copies': ['Test papers', 'Board pens'], 'Advertising': ['Pamphlets', 'Banner'], 'Teachers': 'Teacher pay', 'Bus': ['Bus diesel', 'Bus service'],
    'Repair': ['Plumber', 'Electrician'], 'Functions': ['Sports day prizes', 'Annual day stage'], 'Food': ['Vegetables', 'Rice bag'], 'Cook and cleaner': ['Cook pay', 'Cleaner pay'], 'Water': 'Water tanker',
    'Internet': 'Internet bill', 'Thread and lining': ['Lining cloth', 'Thread box'], 'Machine repair': ['Machine oil', 'New needle set'], 'Vegetables': ['Vegetables', 'Onions and potatoes'],
    'Rice and dal': ['Rice bag', 'Toor dal'], 'Oil and masala': ['Sunflower oil', 'Masala'], 'Gas': 'Gas cylinder', 'Boxes': 'Meal boxes', 'Delivery': 'Delivery boy', 'Products': ['Creams', 'Shampoo'],
    'Toll and parking': ['Toll', 'Parking'], 'Driver pay': 'Driver pay', 'Washing': 'Car wash', 'Tyres': 'Tyre puncture', 'Loan part': 'Loan part of the month', 'Ice and cooling': 'Ice', 'Cans': 'New can',
    'Other': [None],
    'Seeds': 'Two bags', 'Tractor': 'Ploughing', 'Workers': 'Morning work', 'Fertiliser': 'Two bags', 'Spray': 'Evening spray', 'Water and current': 'Pump bill',
    'Maths': ['Fractions', 'Triangles'], 'Science': ['Light', 'Acids and bases'], 'English': ['Tenses', 'Letter writing'],
    'Fractions': 'Page 12, sums 1 to 8', 'Triangles': 'Draw three triangles', 'Light': 'Draw the picture', 'Acids and bases': 'Read again', 'Tenses': 'Ten sentences', 'Letter writing': 'Write one letter',
    'Water leak in the parking': 'Plumber', 'Lift stops at floor 2': 'Lift company', 'Light on the stairs': 'Electrician', 'Noise at night': 'Watchman', 'Gate lock broken': 'Watchman',
    'Decoration': 'Flowers', 'Lights and sound': ['Stage lights', 'Speakers for 3 days'], 'Printing': 'Invitation cards', 'Idol': 'Idol', 'Priest': 'Morning prayer',
    'Flowers': 'Flower shop', 'Stage lights': 'Sound shop', 'Speakers for 3 days': 'Sound shop', 'Invitation cards': 'Printer', 'Morning prayer': 'Priest',
    'Vegetables and groceries': ['Rice and vegetables', 'Milk and curd', 'Fruit'], 'Petrol': 'Petrol', 'Doctor': ['Medicine', 'Check-up'], 'Clothes': ['Shirt', 'School uniform'], 'Eating out': ['Snacks', 'Family dinner'],
    'School': ['Notebook and pens', 'Bus card'],
}


def _sample(book, tab, column, k, count, row, rng, start, days, seen):
    how, kind = column.sample or '', column.kind
    if how.startswith('for '):
        fits = {**FITS, **book.pools.get('fits', {})}.get(row.get(how[4:]))
        return fits[rng.randrange(len(fits))] if isinstance(fits, list) else fits
    if how.startswith('py:'):
        return eval(how[3:], {'k': k, 'row': row, 'rng': rng, 'dt': dt, 'today': book.today, 'start': start, 'days': days, 'pool': book.pools, 'PEOPLE': PEOPLE,
                              'round': round, 'book': book, 'rows': lambda name: samples(book, book.tab(name))})
    if how.startswith('some'):                       # 'some30:200-900/10' = in 30 of 100 rows
        share, _, how = how[4:].partition(':')
        if rng.random() > float(share or 50) / 100:
            return None
    if how == 'none':
        return None
    if how.startswith('@'):
        pool = book.pools[how[1:].rstrip('!')]
        return pool[k % len(pool)] if tab.kind == 'list' or how.endswith('!') else pool[rng.randrange(len(pool))]
    if how.startswith('no'):                         # running number, e.g. "no B-101"
        head, digits = re.fullmatch(r'no (.*?)(\d+)', how).groups()
        return f'{head}{int(digits) + k}' if head else int(digits) + k
    if kind == 'date':
        if how.startswith('+'):                      # days after the first date of the row
            low, high = map(int, how[1:].split('-'))
            first = next((v for v in row.values() if isinstance(v, dt.date)), book.today)
            return first + dt.timedelta(days=rng.randint(low, high))
        return start + dt.timedelta(days=int(days * (k + rng.random()) / count))
    if kind in ('num', 'money', 'rate', 'pct'):
        low, high, step = re.fullmatch(r'(\d+)-(\d+)(?:/(\d+))?', how or '1-9').groups()
        step = int(step or 1)
        return rng.randrange(int(low), int(high) + 1, step)
    if kind == 'list':
        options = book.lists[column.arg]
        if how:
            options = [o.strip() for o in how.split(',')]
        return options[rng.randrange(len(options))]
    if kind == 'ref':
        names = [s[book.tab(column.arg).columns[0].name] for s in seen.setdefault(column.arg, samples(book, book.tab(column.arg)))]
        return names[k % len(names)] if how == 'each' else names[min(len(names) - 1, int(rng.random() ** 1.4 * len(names)))]
    if kind == 'month':
        return MONTHS[(book.first_month - 1 + k * max(1, days // 30) // max(1, count)) % 12]
    if kind == 'phone':
        return f'90000 {10001 + zlib.crc32(str(row.get(tab.columns[0].name)).encode()) % 89999}'[:11]
    if kind == 'note':
        return None
    return PEOPLE[k % len(PEOPLE)]


def in_language(book, column, value, language):
    if value in (None, '') or column.kind not in ('list', 'month') or language == 'en':
        return value
    return translate(value, language) or value


def typed(book, language='en', month=None, slips=True, hold=(None, 0)):
    """[(tab, cell, value)]: the settings and the invented rows, as a person would type them.
    hold=(tab, n): the last n rows of that tab are not typed yet (the 'before' picture of a film)."""
    out = [('Settings', 'B3', dict(LANGUAGES)[language]), ('Dashboard', 'B3', translate(MONTHS[(month or book.today.month) - 1], language))]
    for i, (label, _kind, _value) in enumerate(book.settings):
        shown = book.spec.get('settings_shown', {}).get(label)
        if shown is not None:
            out.append(('Settings', f'B{EXTRA_ROW + i}', shown))
    if book.spec.get('shop'):
        out.append(('Settings', 'B7', book.spec['shop']))
    for tab in book.tabs:
        if tab.kind in ('log', 'list'):
            rows = samples(book, tab)
            for k, row in enumerate(rows[:len(rows) - hold[1]] if tab.name == hold[0] else rows):
                out += [(tab.name, f'{_col(c)}{k + 2}', in_language(book, column, row[column.name], language)) for c, column in enumerate(tab.columns) if row.get(column.name) not in (None, '')]
        elif tab.kind == 'slip' and slips:
            source, column = tab.more['source'].split('.')
            pick = [r.get(column) for r in samples(book, book.tab(source)) if r.get(column)]
            if pick:
                out.append((tab.name, 'B4', pick[min(len(pick) - 1, tab.more.get('pick', 3))]))
    return out


def open_filled(path, book, language='en', month=None, today=None, slips=True, hold=(None, 0)):
    """The finished workbook with invented rows laid over its empty cells. The file itself is not changed."""
    import sheet_picture
    out = sheet_picture.Workbook(path, today or book.today)
    out.book.trees = book.trees                      # a formula is read once, also for the other languages
    for cell in typed(book, language, month, slips, hold):
        out.type(*cell)
    out.refresh()
    return out


# ---- 8. the whole file ------------------------------------------------------------------------------------
WRITERS = {'log': _table, 'list': _table, 'months': _months_tab, 'by_month': _by_month, 'slip': _slip}


def workbook(book):
    """The unsaved workbook with all its tabs."""
    wb = Workbook(book.title, book.accent)
    _start(wb, book)
    _dashboard(wb, book)
    for tab in book.tabs:
        WRITERS[tab.kind](wb, book, tab)
    if book.spec.get('holidays'):
        _holidays(wb, book)
    _settings(wb, book)
    _example(wb, book)
    _instructions(wb, book)
    _words_tab(wb, book)
    colours = {'Start Here': '#1F2933', 'Dashboard': '#8A949E', 'Settings': '#6B7A8F', 'Example': '#D98E32', 'Instructions': '#1F2933', 'Words': '#6B7A8F', 'Holidays': '#D98E32'}
    for sheet in wb.sheets:
        kind = next((t.kind for t in book.tabs if t.name == sheet['name']), None)
        sheet['tab_color'] = colours.get(sheet['name']) or (book.accent if kind in ('log', 'list') else '#8A949E')
    return wb


def _holidays(wb, book):
    """The central government's public holidays of 2027 (holidays_2027.py, official list)."""
    import holidays_2027
    sheet = wb.add_sheet('Holidays', widths=[14, 18, 50, 40], freeze=True)
    _header(wb, book, sheet, [('Date', True), ('Day', True), ('Holiday', True), ('Notes', False)])
    days = [day for day in holidays_2027.holidays('in', 2027) if day.kind == 'day']
    for row, day in enumerate(days, 2):
        sheet['cells'][row, 0] = ((day.day - dt.date(1899, 12, 30)).days, look.S_SHOW_DATE, None)
        sheet['cells'][row, 1] = (None, look.S_SHOW_TEXT, book.word(day.day.strftime('%A')))
        sheet['cells'][row, 2] = (None, look.S_SHOW_TEXT, book.word(day.name))
        sheet['cells'][row, 3] = (None, 18, None)
    end = len(days) + 3
    sheet['cells'][end, 0] = (None, look.S_NOTE, book.word('Central government list for 2027. Your state may have other days: write them below.'))
    sheet['merges'] = [f'A{end}:D{end}']
    for row in range(end + 1, end + 16):
        sheet['cells'][row, 0] = (None, 21, None)
        for c in (1, 2, 3):
            sheet['cells'][row, c] = (None, 18, None)
    return sheet


def _csv(sheet, folder):
    values = sheet.get('values') or {}
    name = ms._csv_name(sheet['name'])
    last = max(c for _r, c in sheet['cells'])
    with (folder / name).open('w', encoding='utf-8-sig', newline='') as handle:        # the mark lets Excel read Hindi and Telugu
        writer = csv.writer(handle)
        for r in range(1, max(r for r, _c in sheet['cells']) + 1):
            row = [sheet['cells'].get((r, c)) for c in range(last + 1)]
            shown = [values.get(_col(c) + str(r), '') if cell and cell[2] and r == 1 else (cell[0] if cell and cell[0] is not None else '') for c, cell in enumerate(row)]
            writer.writerow(shown)
    return name


def build(book, folder, base, guide=True, csv_copies=True):
    """Write the buyer files. Same book, same day = same bytes."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    wb = workbook(book)
    name = f'{base}.xlsx'
    with tempfile.TemporaryDirectory(prefix='india-') as temp:
        temp = Path(temp)
        wb.save(str(temp / name))
        if ms.store_values(wb, temp / name):
            wb.save(str(temp / name))
        names = [name]
        if csv_copies:
            copies = {n: (temp / n).read_bytes() for n in [_csv(s, temp) for s in wb.sheets]}
            names.append(f'{base}-csv-tabs.zip')
            _write_zip(temp / names[-1], copies)
        for n in names:
            shutil.copyfile(temp / n, folder / n)
    if guide:
        import india_guide
        names += india_guide.write(folder, book, name)
    return names
