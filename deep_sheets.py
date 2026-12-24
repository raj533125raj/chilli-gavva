"""T1-B: the deep spreadsheet builder. A draft names its tabs and columns; this module makes a workbook that works for a year.

build_sheets(folder, spec) -> (files, how-to steps). The draft's tab and column names stay exactly as they are. Added are
calculated columns (from what the columns mean), drop-downs, tabs that read each other, Settings, a Dashboard, a filled
example, column help, CSV copies and an illustrated PDF guide. The file itself is written by the money_sheets engine.

No amount is typed into a working tab. Every formula uses only functions of docs/SHEET-IMPORT-SAFETY.md.
"""
from __future__ import annotations

import datetime as dt
import random
import re
import zlib

import money_sheets as ms
import sheet_guide
import sheet_polish as look
import sheet_presets
from product_builder import S_BOLD, S_DATE, S_HEADER, S_MONEY, S_WRAP, _col

ROWS, SLOTS, EXAMPLES = 300, 15, 14
LIST_TOP = 11                                        # first word of every list on the Settings tab
RESERVED = {'start here', 'instructions', 'dashboard', 'settings', 'example', 'examples', 'lists'}
SUMMARY = re.compile(r'(?i)summary|totals?\b|overview|\bprofit\b|report|annual|by month|by category|breakdown|\bresults?\b|progress')
VOID = re.compile(r'(?i)^(?:cancel|declin|reject|void)')            # a row with this status is closed, but it is never "paid"
MIRROR = re.compile(r'(?i)progress|payoff order|renewal calendar|summary|totals?\b|overview|report')
NOTES = re.compile(r'(?i)\bnotes?\b|comments?|remarks?|reason|details')
MONEY_WORDS = re.compile(r'(?i)\b(?:amounts?|costs?|prices?|totals?|balance|fees?|budget|planned|actual|spent|saved|target|income|revenue|'
                         r'minimum payment|left(?: to \w+)?|remaining|difference|deposit paid|value|salary|per year|profit|net|owed|paid)$')
NUMBER_WORDS = re.compile(r'(?i)\b(?:quantity|qty|in stock|on hand|stock|reorder (?:level|point)|hours?|minutes|units|count|weight|seats|guests|adults|'
                          r'children|views|likes|clicks|times|days|score|minimum stock|interest(?: rate)?|apr|interest rate %)$')
YES_NO = re.compile(r'(?i)\?$|^(?:done|receipt kept|receipt|used this month|moved to pot|kept|autopay|auto-?renews?|confirmed|returned|signed|'
                    r'thank you sent|reminder sent|warranty)$')
IN_WORDS = re.compile(r'(?i)income|received|revenue|\bsales?\b|earned|contribut|deposits?\b|added|invoiced?|restock|\bsaved\b')
OUT_WORDS = re.compile(r'(?i)expens|spending|spent|\bbills?\b|costs?\b|fees?\b|shipping|withdraw|\bused\b|purchase|repair|\bpaid\b|taken')


def q(name):
    return "'" + name.replace("'", "''") + "'"


def text(value):
    return '"' + str(value).replace('"', '""') + '"'


def singular(name):
    word = re.sub(r'(?i)\s+(?:name|no\.?|number|id)$', '', name.strip()).lower()
    if word.endswith('ies'):
        return word[:-3] + 'y'
    return word[:-1] if word.endswith('s') and not word.endswith('ss') else word


class Column:
    """One column: what it means (role), what is typed or calculated in it, and one help line."""
    def __init__(self, name, role, kind=ms.TEXT, formula=None, words=None, help='', added=False):
        self.name, self.role, self.kind, self.formula = name, role, kind, formula
        self.words, self.source, self.help, self.added = words, None, help, added
        self.total, self.limits, self.finished, self.void, self.tag = None, None, None, None, ''
        self.sample = None                           # a builder's own made-up value: sample(k, row, year)


class Tab:
    def __init__(self, name, columns, kind='log', rows=ROWS):
        self.name, self.columns, self.kind, self.rows = name, columns, kind, rows
        self.links, self.conditions, self.main = {}, [], None

    @property
    def top(self):
        return self.rows + 1

    def get(self, *roles):
        return next((c for role in roles for c in self.columns if c.role == role), None)

    def tagged(self, *tags):
        return next((c for tag in tags for c in self.columns if c.tag == tag), None)

    def at(self, column, row):
        return f'{_col(self.columns.index(column))}{row}'

    def range(self, column, outside=True):
        letter = _col(self.columns.index(column))
        return (q(self.name) + '!' if outside else '') + f'${letter}$2:${letter}${self.top}'


# ---- 1. what the columns mean ----------------------------------------------------------------
def _tag(name):
    """What a money or number column is for."""
    low = name.lower()
    for tag, pattern in (('rate', r'interest|\bapr\b'), ('target', r'target|goal amount'), ('minimum', r'minimum payment'), ('reorder', r'reorder|minimum stock'),
                         ('stock', r'in stock|on hand|^stock$|opening stock'), ('quantity', r'quantity|qty|units|hours|seats|guests|adults|children'),
                         ('left', r'\bleft\b|remaining|still to'), ('difference', r'difference|variance'),
                         ('net', r'^(?:net|profit|net profit|left over)\b|\bprofit$'), ('percent', r'progress|% used|percent'),
                         ('year_cost', r'(?:cost|total|amount) per year|yearly cost|annual cost'),
                         ('fee', r'\bfees?\b'), ('planned', r'planned|budget|estimate|quote'),
                         ('actual', r'actual|spent|\bpaid(?: amount)?$'), ('saved', r'saved|current amount'),
                         ('balance', r'balance|owed'), ('price', r'price|\brate\b|per hour|unit cost|each'),
                         ('cost', r'cost|shipping|material|expense'), ('total', r'^total$|line total'), ('amount', r'.')):
        if re.search(pattern, low):
            return tag


def _column(raw, sheet_name, preset, first):
    name, kind = str(raw['name']), raw.get('type') or 'text'
    low, options = name.lower().strip(), [str(o) for o in raw.get('options') or []]
    if re.search(r'\bdue day\b|day of (?:the )?month', low):
        made = Column(name, 'dueday', ms.NUMBER, help='Type the day of the month, 1 to 31.')
        made.limits = (1, 31)
        return made
    if low in ('month', 'month and year') and first:
        return Column(name, 'date', ms.DATE, help='Type any date of that month.')
    if low == 'quarter':
        return Column(name, 'quarter', words=['Quarter 1', 'Quarter 2', 'Quarter 3', 'Quarter 4'], help='Choose the quarter.')
    if re.search(r'\bstatus\b|\bstage\b|\brsvp\b', low):
        words, finished = sheet_presets.status_words(f'{sheet_name} {name}', preset, options)
        made = Column(name, 'status', words=words, help=f'Choose from the menu. "{finished}" counts as finished.')
        made.finished = finished
        void = next((w for w in words if VOID.search(w)), None)
        if void and void != finished:
            made.void, made.help = void, made.help + f' "{void}" closes the row too: keep that word.'
        return made
    if YES_NO.search(low) and not (low.startswith('paid') and kind == 'money') and not options:
        return Column(name, 'yesno', words=['Yes', 'No'], help='Choose Yes or No.')
    if re.fullmatch(r'categor(?:y|ies)', low):
        return Column(name, 'category', words=options or list(preset['categories']), help='Choose a category. Change the list on the Settings tab.')
    if re.match(r'(?:paid|pay|sent|moved) (?:from|with|via|to)\b', low) and not options:
        kind, options = 'text', sheet_presets.menu(name, preset) or []
    if options:
        return Column(name, 'list', words=options, help='Choose from the menu. Change the list on the Settings tab.')
    if not first and (kind != 'date' or re.search(r'\bby\b', low)):
        words = None if MONEY_WORDS.search(low) or NUMBER_WORDS.search(low) else sheet_presets.menu(name, preset)
        if words:
            return Column(name, 'cycle' if words[0] == 'Monthly' and 'Yearly' in words else 'list', words=words,
                          help='Choose from the menu. Change the list on the Settings tab.')
    if kind == 'date' or re.search(r'\bdate\b|\bdeadline\b|\brenews on\b', low):
        role = ('renewal' if 'renew' in low else 'due' if re.search(r'\bdue\b|deadline|follow-?up|target|next|return by|publish', low) else 'date')
        return Column(name, role, ms.DATE, help='Type a real date, for example 2027-03-15.')
    if NUMBER_WORDS.search(low) or kind == 'number':
        made = Column(name, 'number', ms.NUMBER, help='Type the yearly rate, for example 18.' if re.search(r'interest|\bapr\b', low) else 'Type a number.')
    elif MONEY_WORDS.search(low) or kind == 'money':
        made = Column(name, 'money', ms.MONEY, help='Type the amount, only the number.')
    else:
        return Column(name, 'notes' if NOTES.search(low) else 'text', help='Your own words.' if NOTES.search(low) else 'Type the name.')
    made.tag = _tag(name)
    return made


def read_tabs(spec, preset):
    tabs = []
    for sheet in spec.get('sheets') or []:
        name = str(sheet.get('name') or '').strip()
        if not name or name.lower() in RESERVED or not sheet.get('columns'):
            continue
        tab = Tab(name, [_column(c, name, preset, i == 0) for i, c in enumerate(sheet['columns'])])
        tab.raw = sheet
        first, typed = tab.columns[0], [c for c in tab.columns[1:] if c.role not in ('money', 'number', 'notes', 'status')]
        if not typed and first.role == 'date' and first.name.lower().startswith('month') and SUMMARY.search(name):
            tab.kind, tab.rows = 'month', 13
        elif not typed and first.role == 'quarter':
            tab.kind, tab.rows = 'quarter', 5
        elif not typed and first.role == 'category':
            tab.kind, tab.rows = 'category', SLOTS + 1
        tabs.append(tab)
    if not any(t.kind == 'log' for t in tabs):       # nothing to add up from: then these tabs are typed by the buyer
        for tab in tabs:
            tab.kind, tab.rows = 'log', ROWS
    return tabs


def link_tabs(tabs, preset):
    """T1-D-1: a name used in two tabs is chosen from its main tab. Returns the extra list tabs."""
    logs = [t for t in tabs if t.kind == 'log']
    homes = {}
    for tab in logs:
        first = tab.columns[0]
        if first.role == 'text':
            homes.setdefault(singular(first.name), []).append(tab)
    for key, owners in homes.items():
        plain = [t for t in owners if not MIRROR.search(t.name)] or owners
        homes[key] = next((t for t in plain if key in singular(t.name)), plain[0])
    shared, extra = {}, []
    for tab in logs:
        for column in tab.columns:
            if column.role == 'text':
                shared.setdefault(singular(column.name), []).append((tab, column))
    for key, uses in shared.items():
        if key in homes or len({t.name for t, _ in uses}) < 2 or len(extra) == 2 or key in ('item', 'link', 'description', 'place'):
            continue
        name = uses[0][1].name
        if f'{name} list'.lower() in {t.name.lower() for t in tabs}:
            continue
        home = Tab(f'{name} List'[:31], [Column(name, 'text', help='Type every name once. The other tabs offer it in a menu.'),
                                        Column('Contact', 'text', help='Your own words.'), Column('Notes', 'notes', help='Your own words.')])
        home.raw = {}
        extra.append(home)
        homes[key] = home
    for tab in logs:
        for column in tab.columns:
            home = homes.get(singular(column.name)) if column.role == 'text' else None
            if home is None or home is tab:
                continue
            column.role, column.source, tab.links[home.name] = 'entity', home, column
            column.help = f'Choose from the menu. The names come from the {home.name} tab.'
        first = tab.columns[0]
        linked = [c for c in tab.columns if c.role == 'entity']
        if MIRROR.search(tab.name) and linked and (first is linked[0] or first.name.lower() == 'month'):
            tab.kind = 'mirror'
    for home in {id(t): t for t in homes.values()}.values():
        home.main = singular(home.columns[0].name)
    return extra


# ---- 2. calculated columns -------------------------------------------------------------------
YEAR, START, WARN, SHOWN = (f"'Settings'!$B${n}" for n in (3, 6, 5, 7))


def _filled(tab, r):
    return f'{tab.at(tab.columns[0], r)}=""'


def _n(tab, column, r):
    return f'N({tab.at(column, r)})' if column else '0'


def _finished(tab, r):
    """An expression that is TRUE when this row needs no more attention."""
    status = tab.get('status')
    if status:
        plain = f'{tab.at(status, r)}={status.word}'
        return f'OR({plain},{tab.at(status, r)}={text(status.void)})' if status.void else plain
    if tab.tagged('target') and 'left' in tab.made:
        return f'AND({_n(tab, tab.tagged("target"), r)}>0,N({tab.at(tab.made["left"], r)})<=0)'
    yes = next((c for c in tab.columns if c.role == 'yesno' and re.search(r'(?i)done|paid|complete|returned', c.name)), None)
    if yes:
        return f'{tab.at(yes, r)}="Yes"'
    due, paid = tab.tagged('planned', 'amount'), tab.tagged('actual')
    if due and paid and due is not paid:
        return f'AND({_n(tab, paid, r)}>0,{_n(tab, paid, r)}>={_n(tab, due, r)})'
    return None


def _sum_links(tab, tabs, want):
    """[(log tab, its name column, amount column)] of logs that name rows of this main tab."""
    out = []
    for other in tabs:
        column = other.links.get(tab.name) if other.kind == 'log' else None
        amounts = [c for c in other.columns if c.role == ('money' if want == 'money' else 'number') and not c.formula
                   and c.tag not in ('left', 'percent', 'reorder', 'price', 'rate')] if column else []
        if column:
            out.append((other, column, amounts[0] if amounts else None))
    return out


def _once(tab, r, formula):
    """Totals of a name that was typed twice are counted for its first row only."""
    a = _col(0)
    return f'IF({_filled(tab, r)},"",IF(COUNTIF(${a}$2:{a}{r},{a}{r})>1,0,{formula}))'


def _direction(tab, column):
    words = f'{tab.name} {column.name if column else ""}'
    return -1 if re.search(r'(?i)withdraw|\bused\b|taken|spent|order|sale', words) and not re.search(r'(?i)restock|deposit|added', words) else 1


def calculations(tab, tabs):
    """[(tag, words that match a draft column, new name, kind, formula, help)] in order of importance."""
    out, get = [], tab.tagged
    add = lambda *item: out.append(item)
    keyed = lambda formula: (lambda r: f'IF({_filled(tab, r)},"",{formula(r)})')
    due, renewal, cycle = tab.get('due'), tab.get('renewal'), tab.get('cycle')
    target, saved, balance, planned, actual = get('target'), get('saved'), get('balance'), get('planned'), get('actual')
    stock, reorder, quantity, price, amount = get('stock'), get('reorder'), get('quantity'), get('price'), get('amount')
    if planned and not target:
        actual = actual or saved
    money_links = _sum_links(tab, tabs, 'money')
    link_sum = lambda other, name, amount_column, r: (f'SUMIF({other.range(name)},{tab.at(tab.columns[0], r)},{other.range(amount_column)})')
    if target:
        moves = [(o, n, a) for o, n, a in money_links if a]
        now = lambda r: _once(tab, r, _n(tab, saved, r) + ''.join(('+' if _direction(o, a) > 0 else '-') + link_sum(o, n, a, r) for o, n, a in moves))
        if moves:
            add('saved_now', None, 'Saved Now', ms.MONEY, now, ('Start amount plus ' if saved else 'All ') + ' and '.join(o.name for o, _, _ in moves) + '.')
        base = (lambda r: f'N({tab.at(tab.made["saved_now"], r)})') if moves else (lambda r: _n(tab, saved, r))
        if moves or saved:
            add('left', r'left|remaining|still', 'Still To Save', ms.MONEY, keyed(lambda r: f'MAX(0,{_n(tab, target, r)}-{base(r)})'), 'Target minus what is saved.')
            add('percent', r'progress|percent|%', 'Progress', ms.PCT,
                keyed(lambda r: f'IF({_n(tab, target, r)}<=0,"",{base(r)}/{_n(tab, target, r)})'), 'Saved share of the target.')
    elif balance and not (planned or actual) and any(a for _, _, a in money_links):
        moves = [(o, n, a) for o, n, a in money_links if a]
        add('paid_now', None, 'Paid So Far', ms.MONEY, lambda r: _once(tab, r, '+'.join(link_sum(o, n, a, r) for o, n, a in moves)),
            'Adds up ' + ' and '.join(o.name for o, _, _ in moves) + '.')
        add('left', r'left|remaining', 'Balance Left', ms.MONEY, keyed(lambda r: f'{_n(tab, balance, r)}-N({tab.at(tab.made["paid_now"], r)})'),
            'Start balance minus the payments you logged.')
        add('percent', r'progress|percent|%', 'Progress', ms.PCT, keyed(
            lambda r: f'IF({_n(tab, balance, r)}<=0,"",N({tab.at(tab.made["paid_now"], r)})/{_n(tab, balance, r)})'), 'Paid share of the start balance.')
    elif stock:
        moves = []
        for other, name, number in _sum_links(tab, tabs, 'number'):
            moves.append((other, name, number, _direction(other, number)))
        if moves:
            def now(r):
                parts = _n(tab, stock, r)
                for other, name, number, sign in moves:
                    parts += ('+' if sign > 0 else '-') + (link_sum(other, name, number, r) if number else
                                                           f'COUNTIF({other.range(name)},{tab.at(tab.columns[0], r)})')
                return _once(tab, r, parts)
            counted = [o.name for o, _, n, _ in moves if not n]
            add('stock_now', None, 'Stock Now', ms.WHOLE, now, 'Start stock, plus and minus ' + ' and '.join(o.name for o, *_ in moves) + '.'
                + (f' Each row of {counted[0]} counts as one piece.' if counted else ''))
        base = (lambda r: f'N({tab.at(tab.made["stock_now"], r)})') if moves else (lambda r: _n(tab, stock, r))
        if reorder:
            add('low', r'low|reorder\?', 'Low Stock?', ms.TEXT, keyed(
                lambda r: f'IF(AND({_n(tab, reorder, r)}>0,{base(r)}<={_n(tab, reorder, r)}),"BUY AGAIN","")'), 'Says BUY AGAIN at or under your reorder level.')
    elif planned and actual:
        add('difference', r'difference|variance|left|remaining|balance', 'Difference', ms.MONEY,
            keyed(lambda r: f'{_n(tab, planned, r)}-{_n(tab, actual, r)}'), f'{planned.name} minus {actual.name}.')
        add('percent', r'used|percent|%', '% Used', ms.PCT, keyed(
            lambda r: f'IF({_n(tab, planned, r)}<=0,"",{_n(tab, actual, r)}/{_n(tab, planned, r)})'), f'{actual.name} as a share of {planned.name}.')
    elif amount and actual:
        add('left', r'left|remaining|balance|difference', 'Left To Pay', ms.MONEY,
            keyed(lambda r: f'{_n(tab, amount, r)}-{_n(tab, actual, r)}'), f'{amount.name} minus {actual.name}.')
    if quantity and price:
        add('line_total', r'^(?:line )?total$|total (?:cost|price|amount)', 'Line Total', ms.MONEY,
            keyed(lambda r: f'{_n(tab, quantity, r)}*{_n(tab, price, r)}'), f'{quantity.name} times {price.name}.')
    costs = [c for c in tab.columns if c.role == 'money' and c.tag in ('fee', 'cost')]
    income = price or amount or get('total')
    if income and costs and income not in costs and not quantity and not cycle:
        add('net', r'\bprofit|\bnet\b|left', 'Profit Each' if tab.main else 'Left After Costs', ms.MONEY,
            keyed(lambda r: _n(tab, income, r) + ''.join('-' + _n(tab, c, r) for c in costs)), f'{income.name} minus ' + ' and '.join(c.name for c in costs) + '.')
        if tab.main:
            add('percent', r'margin|percent|%', 'Margin', ms.PCT, keyed(
                lambda r: f'IF({_n(tab, income, r)}<=0,"",N({tab.at(tab.made["net"], r)})/{_n(tab, income, r)})'), 'Profit as a share of the price.')
    if cycle:
        cost = next((c for c in tab.columns if c.role == 'money'), None)
        times = lambda r: ('IF({0}="",0,IF({0}="Weekly",52,IF({0}="Monthly",12,IF({0}="Quarterly",4,1))))'.format(tab.at(cycle, r)))
        if cost:
            add('year_cost', r'per year|yearly|annual', 'Cost Per Year', ms.MONEY, keyed(lambda r: f'{_n(tab, cost, r)}*{times(r)}'),
                f'{cost.name} times the number of payments in a year.')
        if renewal:
            months = lambda r: 'IF({0}="Monthly",1,IF({0}="Quarterly",3,12))'.format(tab.at(cycle, r))
            def upcoming(r):
                day = tab.at(renewal, r)
                gone = f'(YEAR(TODAY())-YEAR({day}))*12+MONTH(TODAY())-MONTH({day})'
                steps = f'ROUNDUP(MAX(0,{gone})/{months(r)},0)*{months(r)}'
                weekly = f'{day}+ROUNDUP((TODAY()-{day})/7,0)*7'
                return (f'IF(NOT(ISNUMBER({day})),"",IF({day}>=TODAY(),{day},IF({tab.at(cycle, r)}="One time","",IF({tab.at(cycle, r)}="Weekly",{weekly},'
                        f'IF(EDATE({day},{steps})>=TODAY(),EDATE({day},{steps}),EDATE({day},{steps}+{months(r)}))))))')
            add('pay_month', None, 'Renewal Month', ms.WHOLE, keyed(lambda r: f'IF(ISNUMBER({tab.at(renewal, r)}),MONTH({tab.at(renewal, r)}),"")'),
                'The month number of the renewal date, 1 to 12. The year table uses it.')
            add('next', r'next renewal', 'Next Renewal', ms.DATE, keyed(upcoming), 'The next date after today that fits the billing cycle.')
    when = due or renewal
    if when:
        done = lambda r: _finished(tab, r)
        rolling = when is renewal and cycle
        moment = (lambda r: tab.at(tab.made['next'], r)) if rolling else (lambda r: tab.at(when, r))
        closed = (lambda r: f'NOT(ISNUMBER({moment(r)}))' if not done(r) else f'OR(NOT(ISNUMBER({moment(r)})),{done(r)})')
        add('days', r'days left|days until', 'Days Left', ms.WHOLE, lambda r: f'IF({closed(r)},"",{moment(r)}-TODAY())',
            f'Days until {when.name}. Empty when the row is finished.')
        add('alert', r'overdue|alert|reminder', 'Overdue?', ms.TEXT, lambda r: (
            f'IF({closed(r)},"",IF({moment(r)}<TODAY(),"OVERDUE",IF({moment(r)}-TODAY()<=N({WARN}),"SOON","")))'), 'OVERDUE is red, SOON uses the warning days of the Settings tab.')
    status = tab.get('status')
    owed = amount or planned
    if status and owed and not (balance or target or cycle) and not actual and re.search(r'(?i)paid|received|billed', status.finished):
        add('open', r'open|outstanding|unpaid', 'Open Amount', ms.MONEY, keyed(lambda r: f'IF({_finished(tab, r)},0,{_n(tab, owed, r)})'),
            f'{owed.name} until the status is {status.finished}.')
    if tab.main and not (target or balance or stock):
        for other, name, value in money_links[:2]:
            if value:
                add(f'sum {other.name}', None, f'{other.name} Total', ms.MONEY, lambda r, o=other, n=name, v=value: _once(tab, r, link_sum(o, n, v, r)),
                    f'Adds up {value.name} of the {other.name} tab.')
            else:
                add(f'count {other.name}', None, f'{other.name} Count', ms.WHOLE, lambda r, o=other, n=name: _once(
                    tab, r, f'COUNTIF({o.range(n)},{tab.at(tab.columns[0], r)})'), f'Counts the rows of the {other.name} tab.')
    if tab.get('date') and not tab.main:
        wish = (tab.raw or {}).get('balance') or {}
        names = {c.name: c for c in tab.columns}
        plus = names.get(wish.get('in')) or amount or next((c for c in tab.columns if c.role == 'money'), None)
        minus = names.get(wish.get('out'))
        if plus and plus.role == 'money':
            letter = _col(tab.columns.index(plus))
            total = lambda r: f'SUM({letter}$2:{letter}{r})' + (f'-SUM({_col(tab.columns.index(minus))}$2:{_col(tab.columns.index(minus))}{r})' if minus else '')
            add('running', r'^(?:running )?(?:balance|total)$', 'Running Balance' if minus else 'Running Total', ms.MONEY,
                lambda r: f'IF({tab.at(plus, r)}{"&" + tab.at(minus, r) if minus else ""}="","",{total(r)})',
                f'{plus.name}' + (f' minus {minus.name}' if minus else '') + ', added up from the first row.')
    if len(out) < 2 and not any(c.name.lower() in ('month', 'no.') for c in tab.columns):
        day = tab.get('date', 'due')
        if day:
            add('month', None, 'Month', ms.MONTH, lambda r: f'IF(ISNUMBER({tab.at(day, r)}),{tab.at(day, r)},"")', f'The month of {day.name}: filter by it to see one month.')
        else:
            add('number', None, 'No.', ms.WHOLE, keyed(lambda r: f'COUNTA($A$2:$A{r})'), 'Counts your rows.')
    return out


def calculate_columns(tab, tabs):
    tab.made = {}
    plan = calculations(tab, tabs)
    inputs = {id(c) for c in (tab.tagged('balance') if tab.main or not (tab.tagged('planned') and tab.tagged('actual')) else None,
                              tab.tagged('target'), tab.tagged('saved')) if c}
    waiting = []
    for item in plan:                                # a draft column that means a result is filled in, not doubled
        tag, pattern, name, kind, formula, help_line = item
        column = next((c for c in tab.columns[1:] if pattern and not c.formula and id(c) not in inputs and c.role != 'notes'
                       and not (tag == 'left' and c.tag in ('planned', 'amount')) and re.search(pattern, c.name.lower())), None)
        if column is not None and column.role in ('money', 'number', 'text', 'yesno', 'list'):
            column.role, column.kind, column.formula, column.help, column.words, column.source = 'calc', kind, formula, help_line, None, None
            tab.made[tag] = column
        else:
            waiting.append(item)
    for tag, _pattern, name, kind, formula, help_line in waiting[:6]:
        if name.lower() in {c.name.lower() for c in tab.columns}:
            continue
        column = Column(name, 'calc', kind, formula, help=help_line, added=True)
        tab.columns.append(column)
        tab.made[tag] = column
    known = set(tab.made)
    if 'alert' in known:
        letter = _col(tab.columns.index(tab.made['alert']))
        cells = f'{letter}2:{letter}{tab.top}'
        tab.conditions += [(cells, f'{letter}2="OVERDUE"', 0), (cells, f'{letter}2="SOON"', 1)]
    if 'low' in known:
        letter = _col(tab.columns.index(tab.made['low']))
        tab.conditions.append((f'{letter}2:{letter}{tab.top}', f'{letter}2="BUY AGAIN"', 0))
    for tag in ('difference', 'net'):
        if tag in known:
            letter = _col(tab.columns.index(tab.made[tag]))
            tab.conditions.append((f'{letter}2:{letter}{tab.top}', f'AND(ISNUMBER({letter}2),{letter}2<0)', 0))
    if tab.main:
        tab.conditions.append((f'A2:A{tab.top}', f'AND(A2<>"",COUNTIF($A$2:$A${tab.top},A2)>1)', 0))
        tab.columns[0].help += ' A name typed twice turns red; totals count it once.'


# ---- 3. measures: what can be added up by month, category or name -----------------------------
class Measure:
    def __init__(self, tab, column, date, words, done=None):
        self.tab, self.column, self.date, self.words, self.done = tab, column, date, words, done
        self.money = column is not None and column.kind == ms.MONEY
        label = column.name if column else tab.name
        plain = re.sub(r'(?i)\s*\b(?:amount|total)\b\s*', ' ', label).strip()
        weak = ('', 'cost', 'price', 'sale', 'used', 'added', 'due', 'deposit', 'payment', 'line')
        self.label = plain if column and plain.lower() not in weak else re.sub(r'(?i)\s+(?:log|list|tracker)$', '', tab.name)
        if done:
            self.label = f'{self.label} {done.finished}'

    def criteria(self, *pairs):
        pairs = list(pairs) + ([(self.tab.range(self.done), self.done.word)] if self.done else [])
        return ''.join(f',{a},{b}' for a, b in pairs)

    def between(self, start, end, *pairs):
        if self.date is None:                        # a bill with only a due day counts in every month
            months = f'MAX(0,(YEAR({end})-YEAR({start}))*12+MONTH({end})-MONTH({start}))'
            return f'{self.whole(*pairs)}*{months}'
        day = self.tab.range(self.date)
        if self.column is None:
            return 'COUNTIFS(' + self.criteria((day, f'">="&{start}'), (day, f'"<"&{end}'), *pairs)[1:] + ')'
        return f'SUMIFS({self.tab.range(self.column)}' + self.criteria((day, f'">="&{start}'), (day, f'"<"&{end}'), *pairs) + ')'

    def whole(self, *pairs):
        rules = self.criteria(*pairs)
        if self.column is None:
            return f'COUNTIFS({rules[1:]})' if rules else f'COUNTA({self.tab.range(self.tab.columns[0])})'
        return f'SUMIFS({self.tab.range(self.column)}{rules})' if rules else f'SUM({self.tab.range(self.column)})'

    @property
    def sign(self):
        own = self.column.name if self.column else ''
        if OUT_WORDS.search(own) and not IN_WORDS.search(own):
            return -1
        if IN_WORDS.search(own):
            return 1
        return 1 if IN_WORDS.search(self.tab.name) and not re.search(r'(?i)expens', self.tab.name) else -1 if OUT_WORDS.search(self.tab.name) else 0


class CycleMeasure(Measure):
    """What the subscriptions cost in one month: monthly ones always, quarterly and yearly ones in their renewal months."""
    def between(self, start, end, *pairs):
        tab = self.tab
        cycle, cost, month = tab.range(tab.get('cycle')), tab.range(self.column), tab.range(tab.made['pay_month'])
        once = f'SUMIFS({cost},{cycle},"One time",{tab.range(self.date)},">="&{start},{tab.range(self.date)},"<"&{end})'
        if end == f'EDATE({start},12)':
            return f'SUMIFS({tab.range(tab.made["year_cost"])},{cycle},"<>One time")+{once}'
        number = f'MONTH({start})'
        steps = [number] + [f'({number}+{k}-12*INT(({number}+{k - 1})/12))' for k in (3, 6, 9)]
        return (f'SUMIFS({cost},{cycle},"Monthly")+SUMIFS({cost},{cycle},"Weekly")*52/12+SUMIFS({cost},{cycle},"Yearly",{month},{number})+'
                + '+'.join(f'SUMIFS({cost},{cycle},"Quarterly",{month},{step})' for step in steps) + '+' + once)


def _words(value):
    stop = {'amount', 'total', 'totals', 'log', 'list', 'the', 'monthly', 'month', 'tracker', 'per', 'of'}
    found = {singular(w) for w in re.findall(r'[a-z]+', value.lower())} - stop
    return {'spend' if w.startswith(('spent', 'spend')) else 'receive' if w.startswith('receiv') else 'invoice' if w.startswith('invoic') else w for w in found}


def measures(tabs):
    out = []
    for tab in tabs:
        if tab.kind != 'log':
            continue
        date = tab.get('date') or tab.get('due') or tab.get('renewal')
        if date is None and tab.get('dueday') is None:
            continue
        for column in tab.columns:
            if column.role == 'money' and not column.formula and column.tag not in ('target', 'balance', 'minimum', 'left', 'percent') \
                    and not (tab.get('cycle') or column.tag == 'saved' and tab.main or column.tag == 'actual' and tab.get('dueday')):
                out.append(Measure(tab, column, date, _words(column.name) | _words(tab.name)))
        line = tab.made.get('line_total')
        if line:
            out = [m for m in out if not (m.tab is tab and m.column.tag == 'price')] + [Measure(tab, line, date, _words(tab.name))]
        if 'pay_month' in tab.made and 'year_cost' in tab.made:
            out.append(CycleMeasure(tab, next(c for c in tab.columns if c.role == 'money'), date, _words(tab.name)))
        if not any(m.tab is tab for m in out) and date is not None:
            out.append(Measure(tab, None, date, _words(tab.name)))
    return out


def best_measure(name, found):
    """The measure a summary column means, or None. "Paid Amount" of a log with a Paid status counts only finished rows."""
    want = _words(name)
    best, score = None, 0
    for m in found:
        points = 3 * len(want & _words(m.tab.name)) + 2 * len(want & (_words(m.column.name) if m.column else set()))
        if points > score:
            best, score = m, points
    if re.search(r'(?i)\b(?:paid|received|collected)\b', name) and (best is None or best.tab.get('status')):
        for m in ([best] if best else []) + found:
            status = m.tab.get('status')
            if m.column and status and re.search(r'(?i)paid|received|billed', status.finished):
                return Measure(m.tab, m.column, m.date, m.words, status)
    return best


# ---- 4. tabs that are calculated ---------------------------------------------------------------
def fill_summary(tab, found, tabs, spec):
    """T1-B-3: Month, Quarter and Category tabs read the log tabs."""
    key, last = tab.columns[0], tab.top
    if tab.kind == 'month':
        key.formula, key.kind = (lambda r: f'EDATE({START},{r - 2})'), ms.MONTH
        span = lambda r: (f'$A{r}', f'EDATE($A{r},1)')
        key.help = 'The twelve months of the year on the Settings tab.'
    elif tab.kind == 'quarter':
        key.formula = lambda r: f'"Quarter {r - 1}"'
        span = lambda r: (f'EDATE({START},{3 * (r - 2)})', f'EDATE({START},{3 * (r - 1)})')
        key.help = 'The four quarters of the year on the Settings tab.'
    else:
        slot = key.source
        key.formula = lambda r: f'IF({slot(r - 2)}="","",{slot(r - 2)})'
        monthly = re.search(r'(?i)month', tab.name)
        span = lambda r: (SHOWN, f'EDATE({SHOWN},1)') if monthly else (START, f'EDATE({START},12)')
        key.help = 'Your categories from the Settings tab.'
    key.role, key.words = 'calc', None
    key.total = lambda r: '"Whole year"' if tab.kind != 'category' else '"Total"'
    when = ' for the month chosen on the Dashboard' if tab.kind == 'category' and re.search(r'(?i)month', tab.name) else ''

    def pairs(m, r):
        if tab.kind != 'category':
            return []
        column = m.tab.get('category')
        return [(m.tab.range(column), f'$A{r}')] if column else None
    usable = [m for m in found if m.column and (tab.kind != 'category' or m.tab.get('category'))]
    matched, nets = [], []
    planned = tab.tagged('planned')
    if tab.kind != 'category' and any(m.column.tag == 'planned' for m in usable):
        planned = None                               # the plan is written in a log: the month adds it up, nobody types it twice
    for column in list(tab.columns[1:]):
        if column.role == 'notes' or column.role == 'status':
            continue
        if column.tag in ('balance', 'net', 'difference', 'left', 'percent') or re.search(r'(?i)balance|profit|difference|\bleft\b|remaining|\bnet\b', column.name):
            nets.append(column)
            continue
        m = None if column is planned else best_measure(column.name, usable)
        if m is None and tab.kind == 'category' and column is not planned and usable:
            m = usable[0]
        if m is None:
            if column.role in ('money', 'number'):
                column.help = 'Type your own amount for this row.'
                column.total = lambda r, c=column: f'SUM({tab.at(c, 2)}:{tab.at(c, r - 1)})'
            matched.append((column, None))
            continue
        column.kind = m.column.kind if m.column else ms.WHOLE
        column.formula = lambda r, m=m: f'IF($A{r}="","",{m.between(*span(r), *(pairs(m, r) or []))})'
        column.total = lambda r, c=column: f'SUM({tab.at(c, 2)}:{tab.at(c, r - 1)})'
        column.role, column.help = 'calc', (f'Adds up {m.column.name if m.column else "the rows"} of the {m.tab.name} tab{when}.'
                                             + (f' The month comes from {m.date.name}.' if m.date and m.date.role != 'date' and tab.kind != 'category' else ''))
        matched.append((column, m))
    if tab.kind == 'month':
        for column, m in matched:
            if m is None and column.role == 'money':
                found.append(Measure(tab, column, key, _words(column.name)))
    used = {(m.tab.name, m.column.name) for _, m in matched if m}
    if tab.kind != 'category' and nets:              # costs the draft forgot still belong into the result
        for m in usable:
            if m.sign < 0 and m.column.tag != 'actual' and (m.tab.name, m.column.name) not in used and len(tab.columns) < 9 and any(u and u.tab is m.tab for _, u in matched):
                extra = Column(m.column.name, 'calc', m.column.kind, lambda r, m=m: f'IF($A{r}="","",{m.between(*span(r))})', added=True,
                               help=f'Adds up {m.column.name} of the {m.tab.name} tab.')
                extra.total = lambda r, c=extra: f'SUM({tab.at(c, 2)}:{tab.at(c, r - 1)})'
                tab.columns.append(extra)
                matched.append((extra, m))
    numbers = [c for c, _ in matched if c.role in ('calc', 'money', 'number')]
    for column in nets:
        if len(numbers) < 2:
            column.role = 'money' if column.role != 'text' else 'text'
            continue
        first, rest = numbers[0], numbers[1:]
        column.kind, column.role = ms.MONEY, 'calc'
        column.formula = lambda r: f'IF($A{r}="","",N({tab.at(first, r)})' + ''.join(f'-N({tab.at(c, r)})' for c in rest) + ')'
        column.total = lambda r: f'N({tab.at(first, r)})' + ''.join(f'-N({tab.at(c, r)})' for c in rest)
        column.help = f'{first.name} minus ' + ' and '.join(c.name for c in rest) + '.'
        letter = _col(tab.columns.index(column))
        tab.conditions.append((f'{letter}2:{letter}{last}', f'AND(ISNUMBER({letter}2),{letter}2<0)', 0))
    if planned is not None and tab.kind == 'category' and not nets and len(numbers) >= 2:
        actual = next(c for c in numbers if c is not planned)
        extra = Column('Difference', 'calc', ms.MONEY, lambda r: f'IF($A{r}="","",N({tab.at(planned, r)})-N({tab.at(actual, r)}))', added=True,
                       help=f'{planned.name} minus {actual.name}.')
        extra.total = extra.formula
        tab.columns.append(extra)
    for column in tab.columns:
        if column.role == 'status':
            column.role, column.words = 'notes', None
            column.help = 'Your own words.'


def fill_mirror(tab, tabs):
    """A result tab about the same names (Goal Progress, Payoff Order): it reads the main tab, nothing is typed twice."""
    key = tab.columns[0] if tab.columns[0].role == 'entity' else next(c for c in tab.columns if c.role == 'entity')
    home = key.source
    here = lambda r: f'{q(home.name)}!$A{r}'
    coming = home.made.get('next')
    if coming and 'calendar' in tab.name.lower():    # sorted by date: every row looks up the next one
        dates = home.range(coming)
        letter = _col(home.columns.index(coming))
        day = lambda r: f'{q(home.name)}!${letter}{r}'
        order = Column('Order', 'calc', ms.WHOLE, lambda r: (f'IF(ISNUMBER({day(r)}),COUNTIF({dates},"<"&{day(r)})+COUNTIF({q(home.name)}!${letter}$2:'
                                                             f'${letter}{r},{day(r)}),"")'), help='Helper: the place of each row when sorted by date.', added=True)
        take = lambda c, r: f'INDEX({home.range(c)},MATCH({r - 1},{tab.range(order, False)},0))'
        for column in tab.columns:
            low = column.name.lower()
            source = (home.columns[0] if column is key else coming if low == 'month' or 'renewal' in low or column.role in ('date', 'due') else
                      home.made.get('alert') if column.role == 'status' else next((c for c in home.columns if c.name.lower() == low), None))
            if source is None:
                continue
            column.kind = ms.MONTH if low == 'month' else source.kind
            if column.role == 'status':
                column.formula = lambda r, c=source: f'IFERROR(IF({take(c, r)}="","Later",{take(c, r)}),"")'
                column.help = 'SOON follows the warning days of the Settings tab.'
            else:
                column.formula = lambda r, c=source: f'IFERROR({take(c, r)},"")'
                column.help = f'{source.name} from the {home.name} tab, the nearest date first.'
            column.role, column.words, column.source = 'calc', None, None
        tab.columns.append(order)
        return
    key.formula, key.role, key.source, key.help = (lambda r: f'IF({here(r)}="","",{here(r)})'), 'calc', None, f'The names of the {home.name} tab.'
    pull = lambda c: (lambda r: f'IF({here(r)}="","",{q(home.name)}!{home.at(c, r)})')
    result = home.made.get('left') or home.made.get('open')
    for column in tab.columns:
        if column is key or column.role == 'notes':
            continue
        low = column.name.lower()
        source, words = None, ''
        if low in ('order', 'rank', 'payoff order') and result:
            letter = _col(home.columns.index(result))
            values = f'{q(home.name)}!${letter}$2:${letter}${home.top}'
            cell = f'{q(home.name)}!{letter}'
            column.formula = lambda r: (f'IF(OR({here(r)}="",N({cell}{r})<=0),"",COUNTIFS({values},">0",{values},"<"&N({cell}{r}))+1'
                                        + (f'+COUNTIF({q(home.name)}!${letter}$2:{letter}{r},{cell}{r})-1)'))
            column.kind, column.role, column.help = ms.WHOLE, 'calc', 'Number 1 is the smallest open amount. Finished rows stay empty.'
            continue
        if low == 'month' and (home.made.get('next') or home.get('due', 'renewal', 'date')):
            day = home.made.get('next') or home.get('due', 'renewal', 'date')
            column.formula = lambda r, d=day: f'IF(ISNUMBER({q(home.name)}!{home.at(d, r)}),{q(home.name)}!{home.at(d, r)},"")'
            column.kind, column.role, column.help = ms.MONTH, 'calc', f'The month of {day.name}.'
            continue
        if 'renewal' in low and home.made.get('next'):
            source = home.made['next']
        elif column.role == 'status' and home.made.get('percent') and 'saved_now' in home.made or column.role == 'status' and home.made.get('left'):
            left = home.made['left']
            column.formula = lambda r, c=left: f'IF({here(r)}="","",IF(N({q(home.name)}!{home.at(c, r)})<=0,"Reached","Open"))'
            column.kind, column.role, column.words, column.help = ms.TEXT, 'calc', None, 'Reached as soon as nothing is left.'
            continue
        elif column.tag in ('saved', 'actual') and (home.made.get('saved_now') or home.made.get('paid_now')):
            source = home.made.get('saved_now') or home.made.get('paid_now')
        elif column.tag in ('left', 'balance') and home.made.get('left'):
            source = home.made['left']
        else:
            source = next((c for c in home.columns if c.name.lower() == low or c.tag and c.tag == column.tag and c.tag != 'amount'
                           or c.role == column.role and c.role == 'status'), None)
        if source is not None:
            column.formula, column.kind, column.help, words = pull(source), source.kind, f'{source.name} from the {home.name} tab.', None
            column.role, column.words, column.source = 'calc', None, None


# ---- 5. the finished design --------------------------------------------------------------------
class Lists:
    """The word lists of the Settings tab."""
    def __init__(self):
        self.items = []                              # [name, words, finished]

    def add(self, name, words, finished=None):
        for i, (_, known, done) in enumerate(self.items):
            if known == words and done == finished:
                return i
        taken = {item[0].lower() for item in self.items}
        label = next(n for n in [name] + [f'{name} {k}' for k in range(2, 30)] if n.lower() not in taken)
        self.items.append([label, list(words)[:SLOTS], finished])
        return len(self.items) - 1

    @staticmethod
    def range(i):
        return f"'Settings'!${_col(i + 1)}${LIST_TOP}:${_col(i + 1)}${LIST_TOP + SLOTS - 1}"

    @staticmethod
    def slot(i):
        return lambda k: f"'Settings'!${_col(i + 1)}${LIST_TOP + k}"

    @staticmethod
    def finished(i):
        return f"'Settings'!${_col(i + 1)}${LIST_TOP - 1}"


def clean_title(title):
    """The product name inside its own files: without the file type at the end."""
    title = re.sub(r'(?i)[\s,|·-]+(?:xlsx|excel|google sheets|spreadsheet file)(?:\s*(?:and|&|\+|/|,)\s*(?:xlsx|excel|google sheets))*\s*$', '', str(title)).strip() or str(title)
    return re.sub(r'(?i)\s+spreadsheet$', '', title) if len(title) > 52 else title      # a long name must fit its line


def whole_sentences(words, limit=230):
    """Never a sentence that stops in the middle of a word."""
    words = ' '.join(str(words).split())
    if len(words) <= limit and words[-1:] in '.!?':
        return words
    ends = [m.end() for m in re.finditer(r'[.!?](?=\s|$)', words[:limit])]
    return words[:ends[-1]] if ends else words[:limit].rsplit(' ', 1)[0].rstrip(',;:-') + '.'


def start_steps(book):
    typed = ', '.join([t.name for t in book['tabs'] if t.kind == 'log'][:4])
    return ['1. Save your own copy of this file.', '2. Open Settings: check the year, then change the lists to your own words.',
            f'3. Type your records in the pale blue cells: {typed}.', '4. Open the Dashboard' + (', choose a month' if book['dashboard']['table'] else '') + ' and read your numbers.']


def default_year(spec, today=None):
    listing = spec.get('listing') or {}
    named = re.search(r'\b(20[2-4]\d)\b', f"{spec.get('name') or ''} {listing.get('title') or ''}")
    today = today or dt.date.today()
    return int(named[1]) if named else today.year + (today.month >= 10)


def plan(spec, today=None, adjust=None):
    """Everything about the workbook, before it is written: tabs, lists, measures, topic."""
    topic, preset = sheet_presets.pick(spec)
    tabs = read_tabs(spec, preset)
    if not tabs:
        return None
    tabs += link_tabs(tabs, preset)
    lists = Lists()
    logs = [t for t in tabs if t.kind == 'log']
    if not any(c.role == 'category' for t in logs for c in t.columns):      # a deep log can always be grouped
        dated = [t for t in logs if t.get('date', 'due', 'renewal') and any(c.role == 'money' for c in t.columns)]
        wanted = any(t.kind == 'category' for t in tabs)
        grouped = any(c.role in ('list', 'entity') for t in dated for c in t.columns)
        side = lambda t: (0 if t.tagged('actual') and wanted else 1, 0 if OUT_WORDS.search(t.name) and not IN_WORDS.search(t.name) else 1)
        target = next((t for t in dated if t.get('cycle')), None) or (min(dated, key=side) if dated and (wanted or not grouped) else None)
        if target:
            words = next((c.words for t in tabs if t.kind == 'category' for c in t.columns[:1]), None) or list(preset['categories'])
            target.columns.append(Column('Category', 'category', words=list(words), added=True,
                                         help='Choose a category. Change the list on the Settings tab.'))
    for tab in tabs:
        for column in tab.columns:
            if column.words and column.role != 'quarter':
                name = 'Status' if column.role == 'status' else 'Yes or No' if column.role == 'yesno' else column.name
                i = lists.add(name, column.words, column.finished)
                column.list, column.word = i, lists.finished(i)
                column.source = lists.slot(i) if tab.kind == 'category' and column is tab.columns[0] else lists.range(i)
    for tab in tabs:
        if tab.kind == 'log':
            tab.made = {}
    for tab in tabs:
        if tab.kind == 'log':
            calculate_columns(tab, tabs)
    found = measures(tabs)
    for tab in tabs:
        if tab.kind in ('month', 'quarter', 'category'):
            fill_summary(tab, found, tabs, spec)
        elif tab.kind == 'mirror':
            fill_mirror(tab, tabs)
    book = {'spec': spec, 'topic': topic, 'preset': preset, 'tabs': tabs, 'lists': lists, 'measures': found, 'net': 'Left',
            'year': default_year(spec, today), 'title': (spec.get('listing') or {}).get('title') or spec.get('name') or 'Workbook'}
    if adjust:                                       # a builder with its own rules (small business) changes the plan here
        adjust(book)
    return book


def _width(column):
    if column.role == 'notes':
        return 30
    base = {ms.DATE: 13, ms.MONEY: 14, ms.PCT: 11, ms.WHOLE: 11, ms.NUMBER: 11, ms.MONTH: 12}.get(column.kind, 18 if column.role != 'text' else 24)
    longest = max(len(w) for w in column.name.split())
    return max(base, longest + 4, len(column.name) // 2 + 5, 12 if len(column.name) > 12 else 0)


def engine_tab(tab):
    columns = []
    for c in tab.columns:
        made = ms.col(c.name, c.kind, _width(c), formula=c.formula)
        made['total'], made['limits'] = c.total, c.limits
        if not c.formula:
            if isinstance(c.source, Tab):
                made['source'] = c.source.range(c.source.columns[0])
            elif isinstance(c.source, str):
                made['source'] = c.source
            elif c.role == 'quarter':
                made['options'] = c.words
        columns.append(made)
    out = ms.table_tab(tab.name, columns, tab.rows, role='' if tab.kind == 'log' else 'calculated')
    out['conditions'] = tab.conditions
    return out


def settings_tab(book):
    cells = {(1, 0): ('Settings', look.S_BAND, None),
             (2, 0): ('Change the yellow and blue cells. Every menu and every summary follows this tab.', look.S_NOTE, None),
             (3, 0): ('Year', S_BOLD, None), (3, 1): (book['year'], look.S_CHOICE, None),
             (4, 0): ('First month of your year', S_BOLD, None), (4, 1): ('January', look.S_CHOICE, None),
             (5, 0): ('Warn me this many days before', S_BOLD, None), (5, 1): (14, look.S_CHOICE, None),
             (6, 0): ('Your year starts on', S_BOLD, None),
             (7, 0): ('Month shown on the Dashboard', S_BOLD, None),
             (9, 0): ('Your lists', S_HEADER, None), (10, 0): ('Counts as finished', S_BOLD, None)}
    count = len(book['lists'].items)
    months = f'${_col(count + 1)}${LIST_TOP}:${_col(count + 1)}${LIST_TOP + 11}'
    year = 'IF(N($B$3)<1901,2027,INT(N($B$3)))'
    first = f'IFERROR(MATCH($B$4,{months},0),1)'
    shown = f"IFERROR(MATCH('Dashboard'!$B$3,{months},0),1)"
    cells[6, 1] = (None, S_DATE, f'DATE({year},{first},1)')
    cells[7, 1] = (None, look.S_MONTH, f'DATE({year}+IF({shown}<{first},1,0),{shown},1)')
    sources = []
    for i, (name, words, finished) in enumerate(book['lists'].items, 1):
        cells[9, i] = (name, S_HEADER, None)
        cells[10, i] = (finished, look.S_CHOICE, None) if finished else ('', look.S_SHOW_TEXT, None)
        if finished:
            sources.append((f'{_col(i)}10', Lists.range(i - 1).split('!')[1]))
        for k in range(SLOTS):
            cells[LIST_TOP + k, i] = (words[k] if k < len(words) else None, 18, None)
    cells[9, count + 1] = ('Months', S_HEADER, None)
    cells[10, count + 1] = ('', look.S_SHOW_TEXT, None)
    for k in range(SLOTS):
        cells[LIST_TOP + k, 0] = (f'Choice {k + 1}', look.S_NOTE, None)
        if k < 12:
            cells[LIST_TOP + k, count + 1] = (ms.MONTHS[k], look.S_SHOW_TEXT, None)
    return ms.cells_tab('Settings', cells, [32] + [19] * (count + 1), 'settings', validations=[('B4', ms.MONTHS)], formula_validations=sources,
                        number_limits=[('B3', 1901, 2199), ('B5', 0, 365)], heights={1: 28},
                        merges=[f'A1:{_col(max(3, count + 1))}1', f'A2:{_col(max(3, count + 1))}2'])


# ---- 6. dashboard --------------------------------------------------------------------------------
def dashboard_facts(book):
    """The key numbers, the two answers, the month table and the group table, chosen from what this workbook really has."""
    tabs, found, preset = book['tabs'], book['measures'], book['preset']
    logs = [t for t in tabs if t.kind == 'log']
    whole = lambda tab, tag: f'SUM({tab.range(tab.made[tag])})'
    count_if = lambda tab, tag, word: f'COUNTIF({tab.range(tab.made[tag])},{text(word)})'
    year = (START, f'EDATE({START},12)')
    month = (SHOWN, f'EDATE({SHOWN},1)')
    seen, main = set(), []
    for m in sorted([m for m in found if m.money], key=lambda m: -m.sign) or found:
        if m.label.lower() not in seen:
            seen.add(m.label.lower())
            main.append(m)
    ins, outs = [m for m in main if m.sign > 0 and m.money], [m for m in main if m.sign < 0 and m.money]
    table = (ins[:1] + outs[:2] if ins and outs else main[:3])
    net = bool(ins and outs)
    if net:
        table = ins[:1] + outs[:3 - len(ins[:1])]
    kind = lambda m: look.S_KPI_MONEY if m.money else look.S_KPI_NUM
    cards, facts = [], {}

    def card(key, label, formula, style):
        facts.setdefault(key, (label, formula, style))
        if label.lower() not in {c[0].lower() for c in cards}:
            cards.append((label, formula, style))
    for m in table[:2 if net else 1]:
        card('month' if not net else m.label, f'{m.label}: this month', m.between(*month), kind(m))
    if net:
        minus = lambda span: table[0].between(*span) + ''.join('-' + m.between(*span) for m in table[1:])
        card('left_month', f'{book["net"]} this month', minus(month), look.S_KPI_MONEY)
        facts['month'] = facts['left_month']
    for tab in logs:
        if 'open' in tab.made:
            card('open', f'Still open: {tab.name}', whole(tab, 'open'), look.S_KPI_MONEY)
        if 'left' in tab.made and tab.main:
            card('left', 'Still to save' if 'percent' in tab.made and tab.tagged('target') else 'Still to pay', whole(tab, 'left'), look.S_KPI_MONEY)
        if 'saved_now' in tab.made:
            card('saved', 'Saved now', whole(tab, 'saved_now'), look.S_KPI_MONEY)
        if 'year_cost' in tab.made:
            card('per_year', 'Cost per year', whole(tab, 'year_cost'), look.S_KPI_MONEY)
        if 'low' in tab.made:
            card('low', 'Items to buy again', count_if(tab, 'low', 'BUY AGAIN'), look.S_KPI_NUM)
        if 'alert' in tab.made:
            if not tab.get('cycle'):
                card('overdue', f'Overdue: {tab.name}', count_if(tab, 'alert', 'OVERDUE'), look.S_KPI_NUM)
            card('soon', f'Due soon: {tab.name}', count_if(tab, 'alert', 'SOON'), look.S_KPI_NUM)
        status = tab.get('status')
        if status:
            facts.setdefault('open_count', (f'Open: {tab.name}', f'MAX(0,COUNTA({tab.range(tab.columns[0])})-COUNTIFS({tab.range(tab.columns[0])},"<>",'
                                            f'{tab.range(status)},{status.word}))', look.S_KPI_NUM))
    if 'open_count' in facts and not any(m.money for m in found):
        cards.insert(1, facts['open_count'])
    for i, m in enumerate(table[:2]):
        if isinstance(m, CycleMeasure):
            continue
        card('year' if i == 0 else 'second_year', f'{m.label}: whole year', m.between(*year), kind(m))
    if net and book['net'] != 'Left':                # a shop looks at the profit of the year, not at one cost line
        cards[:] = [c for c in cards if c[0] != f'{table[1].label}: whole year']
    if net:
        card('left_year', f'{book["net"]} this year', minus(year), look.S_KPI_MONEY)
        facts['left'] = facts.get('left') or facts['left_year']
    for tab in logs:
        for column in tab.columns:
            if column.tag == 'quantity' and column.role == 'number' and not any(m.tab is tab and m.money for m in found):
                card(f'sum {column.name}', f'{column.name}: total', f'SUM({tab.range(column)})', look.S_KPI_NUM)
    for tab in logs:
        card(f'rows {tab.name}', f'Entries: {tab.name}', f'COUNTA({tab.range(tab.columns[0])})', look.S_KPI_NUM)
    # groups: category first, then a linked name, then any other menu
    group = next(((Measure(t, t.made['year_cost'], None, set()), t.get('category', 'entity')) for t in logs
                  if 'year_cost' in t.made and t.get('category', 'entity')), None)
    money = any(m.money for m in found)
    for role in ('category', 'entity', 'list', 'cycle', 'status') if money else ('category', 'status', 'list', 'entity'):
        for m in ((outs + ins + main if role == 'category' else ins + outs + main) if money else found) if group is None else ():
            column = m.tab.get(role)
            if column is not None and not column.formula:
                group = (m, column)
                break
        if group:
            break
    if group is None:
        for tab in logs:
            column = tab.get('category', 'entity', 'list', 'cycle', 'status')
            if column is not None and not column.formula:
                amount = tab.made.get('year_cost') or next((c for c in tab.columns if c.kind == ms.MONEY), None)
                group = (Measure(tab, amount, None, set()), column)
                break
    return {'cards': cards[:6], 'facts': facts, 'table': table, 'net': net, 'group': group}


ANSWERS = {'top': None, 'best': None, 'left': 'How much is still left in total?', 'open': 'How much money is still open?', 'overdue': 'How many rows are late today?',
           'month': 'What is the total of the chosen month?', 'open_count': 'How many rows are still open?', 'soon': 'How many dates come up soon?',
           'year': 'What is the total of the whole year?', 'per_year': 'What does it all cost in a year?', 'low': 'How many items are low?'}


def dashboard_tab(book):
    info, cells, merges = dashboard_facts(book), {}, []
    put = lambda r, c, value, style, formula=None: cells.__setitem__((r, c), (value, style, formula))
    put(1, 0, 'Dashboard', look.S_BAND)
    put(2, 0, 'Choose a month in the yellow cell. Everything else fills in by itself.' if info['table'] else 'Everything on this page fills in by itself.', look.S_NOTE)
    put(3, 0, 'Month', S_BOLD); put(3, 1, 'January', look.S_CHOICE)
    put(3, 2, None, look.S_MONTH, SHOWN)
    merges += ['A1:F1', 'A2:F2']
    for i, (label, formula, style) in enumerate(info['cards']):
        r, c = 5 + 3 * (i // 3), 2 * (i % 3)
        put(r, c, label, look.S_KPI_LABEL); put(r, c + 1, None, look.S_KPI_LABEL)
        put(r + 1, c, None, style, formula); put(r + 1, c + 1, None, style)
        merges += [f'{_col(c)}{r}:{_col(c + 1)}{r}', f'{_col(c)}{r + 1}:{_col(c + 1)}{r + 1}']
    def section(r, words):
        put(r, 0, words, look.S_SECTION)
        for c in range(1, 6):
            put(r, c, None, look.S_SECTION)
        merges.append(f'A{r}:F{r}')
    first, total = 17, 29                             # the month table
    top, group, group_rows = (33 if info['table'] else 17), info['group'], SLOTS      # no dates at all: no table by month
    full = top + 9
    if group:
        m, column = group
        source = column.source
        if isinstance(source, Tab):
            group_rows = 50
            label = lambda k: f'{q(source.name)}!$A{k + 2}'
        else:
            label = lambda k: Lists.slot(column.list)(k)
        section(full - 2, f'All: {column.name}')
        what = f'{m.label}' if m.column else f'Rows: {m.tab.name}'
        for c, head in enumerate((column.name, what, 'Share', 'Order')):
            put(full - 1, c, head, look.S_CALC_HEADER)
        style = S_MONEY if m.money else look.S_INT
        last = full + group_rows - 1
        span = (m.tab.range(column), f'$A{{r}}')
        for k in range(group_rows):
            r = full + k
            pair = (span[0], f'$A{r}')
            value = m.between(START, f'EDATE({START},12)', pair) if m.date else m.whole(pair)
            put(r, 0, None, look.S_CALC_TEXT, f'IF({label(k)}="","",{label(k)})')
            put(r, 1, None, style, f'IF($A{r}="","",{value})')
            put(r, 2, None, look.S_PCT, f'IF(OR($A{r}="",SUM($B${full}:$B${last})<=0),"",N($B{r})/SUM($B${full}:$B${last}))')
            put(r, 3, None, look.S_NOTE, f'IF(N($B{r})<=0,"",$B{r}-ROW_{r}/10000000)'.replace(f'ROW_{r}', str(k + 1)))
        section(top - 2, f'Top 5: {column.name} ({what}, whole year)' if m.date else f'Top 5: {column.name} ({what})')
        put(top - 1, 0, column.name, look.S_CALC_HEADER); put(top - 1, 1, what, look.S_CALC_HEADER); put(top - 1, 2, 'Share', look.S_CALC_HEADER)
        order = f'$D${full}:$D${last}'
        for k in range(5):
            r = top + k
            for c, (letter, kind) in enumerate((('A', look.S_CALC_TEXT), ('B', style), ('C', look.S_PCT))):
                put(r, c, None, kind, f'IFERROR(INDEX(${letter}${full}:${letter}${last},MATCH(LARGE({order},{k + 1}),{order},0)),"")')
    # month table
    heads, styles = [], []
    if info['table']:
        section(first - 2, 'The year by month')
        heads = ['Month'] + [m.label for m in info['table']] + ([book['net']] if info['net'] else [])
        for c, head in enumerate(heads):
            put(first - 1, c, head, look.S_CALC_HEADER)
        styles = [S_MONEY if m.money else look.S_INT for m in info['table']]
        for k in range(12):
            r = first + k
            put(r, 0, None, look.S_CALC_TEXT, f'INDEX({q("Settings")}!{_months(book)},MONTH(EDATE({START},{k})))')
            for c, m in enumerate(info['table'], 1):
                put(r, c, None, styles[c - 1], m.between(f'EDATE({START},{k})', f'EDATE({START},{k + 1})'))
            if info['net']:
                put(r, len(heads) - 1, None, S_MONEY, f'$B{r}' + ''.join(f'-${_col(c)}{r}' for c in range(2, len(heads) - 1)))
        put(total, 0, 'Whole year', look.S_SHOW_BOLD)
        for c in range(1, len(heads)):
            style = S_MONEY if info['net'] and c == len(heads) - 1 else styles[c - 1]
            put(total, c, None, style, f'SUM({_col(c)}{first}:{_col(c)}{total - 1})')
    # two questions
    asked = questions(book, info, {'first': first, 'last': total - 1, 'top': top})
    section(11, 'Two quick answers')
    for r, (question, formula, style) in zip((12, 13), asked):
        put(r, 0, question, look.S_QUESTION)
        put(r, 4, None, look.S_KPI_TEXT if style is None else style, formula)
        for c in (1, 2, 3):
            put(r, c, None, look.S_QUESTION)
        put(r, 5, None, look.S_KPI_TEXT if style is None else style)
        merges += [f'A{r}:D{r}', f'E{r}:F{r}']
    name = "'Dashboard'!"
    colours = info['table'][:2]
    charts = [] if not colours else [{'title': ' and '.join(m.label for m in colours) + ' by month', 'categories': f'{name}$A${first}:$A${total - 1}',
               'series': [(m.label, f'{name}${_col(i)}${first}:${_col(i)}${total - 1}') for i, m in enumerate(colours, 1)],
               'col': 7, 'row': 2, 'to_col': 15, 'to_row': 16}]
    if group:
        charts.append({'title': f'Top 5: {group[1].name}' + (f' ({group[0].label})' if group[0].column else ''), 'categories': f'{name}$A${top}:$A${top + 4}', 'values': f'{name}$B${top}:$B${top + 4}',
                       'bars': True, 'col': 7, 'row': 17 if colours else 2, 'to_col': 15, 'to_row': 31 if colours else 16})
    conditions = [(f'{_col(len(heads) - 1)}{first}:{_col(len(heads) - 1)}{total}', f'N({_col(len(heads) - 1)}{first})<0', 0)] if info['net'] else []
    for i, (label, _f, _s) in enumerate(info['cards']):
        if label.startswith('Overdue') or label.startswith('Items to buy'):
            cell = f'{_col(2 * (i % 3))}{6 + 3 * (i // 3)}'
            conditions.append((cell, f'N({cell})>0', 0))
    book['dashboard'] = info
    book['questions'] = [a[0] for a in asked]
    return ms.cells_tab('Dashboard', cells, [20, 15, 15, 15, 15, 15, 3], 'calculated', validations=[('B3', ms.MONTHS)], merges=merges,
                        charts=charts, conditions=conditions,
                        heights={1: 30, 6: 26, 9: 26, 12: 22, 13: 22})


def _months(book):
    letter = _col(len(book['lists'].items) + 1)
    return f'${letter}${LIST_TOP}:${letter}${LIST_TOP + 11}'


def questions(book, info, rows):
    """Two questions this workbook can really answer: the topic's own first, then general ones."""
    out, facts = [], info['facts']
    table, group = info['table'], info['group']

    def resolve(kind, question):
        if kind == 'top' and group:
            if group[1].role != 'category' and singular(group[1].name) not in question.lower() or not group[0].money:
                return None
            return f'IF($A${rows["top"]}="","Nothing yet",$A${rows["top"]})', None
        if kind == 'best' and table:
            letter = _col(len(table) + 1) if info['net'] else 'B'
            values = f'${letter}${rows["first"]}:${letter}${rows["last"]}'
            return f'IF(MAX({values})<=0,"Nothing yet",INDEX($A${rows["first"]}:$A${rows["last"]},MATCH(MAX({values}),{values},0)))', None
        if kind in facts:
            return facts[kind][1], facts[kind][2]
        return None
    wanted = [(k, text_) for text_, k in book['preset']['questions']]
    wanted += [('left_month', 'How much is left this month?' if book['net'] == 'Left' else f'What is the {book["net"].lower()} this month?')]
    wanted += [('top', 'Who has the highest total?' if re.search(r'(?i)\bby$|^who|person|partner', group[1].name)
                else f'Which {singular(group[1].name)} has the highest total?')] if group else []
    wanted += [(k, t) for k, t in ANSWERS.items() if t] + [('best', 'Which month is the strongest?')]
    seen = set()
    for kind, question in wanted:
        answer = resolve(kind, question) if kind not in seen and len(out) < 2 else None
        if answer and answer[0] not in {o[1] for o in out}:
            seen.add(kind)
            out.append((question, *answer))
    return out


# ---- 7. example rows -------------------------------------------------------------------------------
def samples(book, tab, count=EXAMPLES, names=None):
    """Believable made-up rows for the typed columns of a tab: [{column name: value}]. Always the same for the same draft."""
    preset = book['preset']
    rng = random.Random(zlib.crc32(f"{book['title']}|{tab.name}".encode()))
    rows, step = [], 25 if count <= 20 else 7
    drafted = {}
    raw = (tab.raw or {})
    for i, column in enumerate(raw.get('columns') or []):
        values = [str(r[i]) for r in raw.get('rows') or [] if isinstance(r, (list, tuple)) and i < len(r) and r[i] not in (None, '')]
        drafted[column['name']] = [v for v in values if not re.search(r'(?i)\bexample\b|sample|@|https?:', v)]
    if tab.columns[0].name.lower() == 'month' and not tab.get('entity'):
        count = min(count, 12)
    for k in range(count):
        row, day = {}, dt.date(book['year'], 1, 4) + dt.timedelta(days=int(k * 150 / max(1, count)) + rng.randrange(0, 5))
        for column in tab.columns:
            if column.formula:
                continue
            value = None
            if column.sample:
                row[column.name] = column.sample(k, row, book['year'])
                continue
            if column.kind == ms.DATE:
                ahead = 150 + 20 * (k % 5) if 'target' in column.name.lower() else 14 if column.role in ('due', 'renewal') and tab.get('date') else 0
                value = dt.date(book['year'], k % 12 + 1, 1) if column.name.lower() == 'month' and not tab.get('entity') else day.replace(day=1) if column.name.lower() == 'month' else day + dt.timedelta(days=ahead)
            elif column.role == 'dueday':
                value = 1 + (k * 5) % 28
            elif column.role in ('money', 'number'):
                pay = column.role == 'money' and column.name.lower() == 'amount' and re.search(r'(?i)paycheck|salar|wage|\bincome\b', tab.name) and 'bill' not in tab.name.lower()
                low, high = sheet_presets.number_range('income' if pay else column.name, preset)
                if column.tag in ('fee',):
                    low, high = 1, 6
                value = rng.randint(int(low), int(high))
                if column.role == 'money' and high < 1000 and rng.random() < .45:
                    value += rng.choice((.5, .25, .9, .75))
                if column.tag in ('actual', 'saved'):
                    base = next((row.get(c.name) for c in tab.columns if c.tag in ('planned', 'target', 'amount') and row.get(c.name)), None)
                    if base:
                        value = round(base * rng.choice((.35, .6, .8, 1, 1, 1.05 if column.tag == 'actual' else .9)), 2)
                if column.tag == 'cost' and any(row.get(c.name) for c in tab.columns if c.tag in ('price', 'amount') and c.role == 'money'):
                    value = min(value, round(.6 * max(row.get(c.name) or 0 for c in tab.columns if c.tag in ('price', 'amount') and c.role == 'money'), 2))
            elif isinstance(column.source, Tab):
                pool = (names or {}).get(column.source.name) or entity_names(book, column.source)
                value = pool[(k * 3 + rng.randrange(2)) % len(pool)] if column is not tab.columns[0] else pool[k % len(pool)]
            elif column.role == 'status':
                words = column.words
                value = column.finished if k < count * .45 else words[(k + rng.randrange(len(words))) % len(words)]
            elif column.words:
                choices = column.words
                if column.role == 'category':        # a cost is not filed under "Product sales", and money coming in only there
                    earned = [w for w in choices if re.search(r'(?i)sales|services|income', w)]
                    choices = (earned if IN_WORDS.search(tab.name) else [w for w in choices if w not in earned] if OUT_WORDS.search(tab.name) else choices) or choices
                weights = [max(1, 6 - i) for i in range(len(choices))]
                value = 'Yes' if column.role == 'yesno' and rng.random() < .75 else rng.choices(choices, weights)[0]
            elif column is tab.columns[0] and tab.main:
                pool = entity_names(book, tab)
                value = pool[k % len(pool)]
                if 'bill' in column.name.lower():
                    value = f'{value} {day:%b}'      # the same bill comes back every month
                elif k >= len(pool):
                    value += f' {k // len(pool) + 1}'
            else:
                pool = sheet_presets.example_words(column.name, preset) or drafted.get(column.name)
                if column.role == 'notes':
                    value = pool[k % len(pool)] if pool else ''
                elif pool:
                    value = pool[k % len(pool)]
                else:
                    value = f'{column.name} {k + 1}'
            row[column.name] = value
        fits = next((c for c in tab.columns if c.role == 'category' and not c.formula), None)
        if fits:                                     # "Internet" is not filed under Groceries
            group = sheet_presets.matching_category(' '.join(str(v) for n, v in row.items() if isinstance(v, str) and n != fits.name), fits.words)
            row[fits.name] = group or ('Other' if 'Other' in fits.words else row[fits.name])
        if 'Rent' in row.values():                   # the rent is never the smallest bill
            row.update({c.name: round(row[c.name] * 6) for c in tab.columns if c.role == 'money' and 0 < (row.get(c.name) or 0) < 200})
        if row.get(tab.columns[0].name) is None and not tab.columns[0].formula:
            break
        rows.append(row)
    return rows


def entity_names(book, tab):
    column = tab.columns[0]
    pool = sheet_presets.example_words(column.name, book['preset']) or [f'{column.name} {k}' for k in range(1, 9)]
    return list(dict.fromkeys(pool))[:EXAMPLES]


def example_source(book):
    """The tab that shows the most: many typed columns and calculated ones that need no other tab."""
    logs = [t for t in book['tabs'] if t.kind == 'log' and t.raw]
    # A list of 6 names would give a short example, so a dated log is preferred.
    return max(logs, key=lambda t: (len(samples(book, t)) >= 12, len([c for c in t.columns if not c.formula or _local(t, c)]), -logs.index(t))) if logs else None


def _local(tab, column):
    """True when a formula needs only this tab (and Settings), also through the other columns it reads."""
    formula = column.formula(2).replace("'Settings'!", '#')
    if '!' in formula:
        return False
    letters = set(re.findall(r'(?<![#$A-Z])\$?([A-Z]{1,2})\$?\d+\b', re.sub(r'"[^"]*"', '', formula)))
    near = [c for i, c in enumerate(tab.columns) if _col(i) in letters and c is not column]
    return all(not c.formula or _local(tab, c) for c in near)


def example_tab(book):
    tab = example_source(book)
    names = len(entity_names(book, tab)) if tab.main and book.get('short_example') else 0
    rows = samples(book, tab, names if 8 <= names < EXAMPLES else EXAMPLES)       # no "Car loan 3" when enough names exist
    columns = [c for c in tab.columns if not c.formula or _local(tab, c)]
    shown = Tab(tab.name, columns, rows=len(rows))
    shift = 3
    cells = {(1, 0): (f'Example: {tab.name}', look.S_BAND, None),
             (2, 0): ('Sample rows: made up, never mixed with your own numbers. Look at them, then fill your own tabs.', look.S_NOTE, None)}
    order = {c.name: i for i, c in enumerate(columns)}
    letters = {_col(i): _col(order[c.name]) for i, c in enumerate(tab.columns) if c.name in order}
    fixed = f"DATE({book['year']},4,20)"

    def moved(formula):
        parts = re.split(r"('(?:[^']|'')+'![$A-Z0-9:]+|\"[^\"]*\")", formula)
        for i in range(0, len(parts), 2):
            parts[i] = re.sub(r'(\$?)\b([A-Z]{1,2})(\$?)(\d+)\b', lambda m: m[1] + letters.get(m[2], m[2]) + m[3] + str(min(int(m[4]), len(rows) + 1) + shift - 1), parts[i])
        return ''.join(parts).replace('TODAY()', fixed)
    styles = {ms.MONEY: look.S_SHOW_MONEY, ms.DATE: look.S_SHOW_DATE}
    for c, column in enumerate(columns):
        cells[shift, c] = (column.name, look.S_CALC_HEADER if column.formula else S_HEADER, None)
        for k, row in enumerate(rows):
            if column.formula:
                cells[shift + 1 + k, c] = (None, ms._STYLE[column.kind], moved(column.formula(k + 2)))
            else:
                value = row[column.name]
                value = (value - dt.date(1899, 12, 30)).days if isinstance(value, dt.date) else value
                cells[shift + 1 + k, c] = (value, styles.get(column.kind, look.S_SHOW_TEXT), None)
    conditions = []
    for sqref, formula, *kind in tab.conditions:
        letter = re.match(r'[A-Z]+', sqref)[0]
        if letter in letters:
            conditions.append((f'{letters[letter]}{shift + 1}:{letters[letter]}{shift + len(rows)}', moved(formula), *kind))
    book['example'] = (tab, rows)
    return ms.cells_tab('Example', cells, [_width(c) for c in columns], 'example', merges=[f'A1:{_col(max(3, len(columns) - 1))}1', f'A2:{_col(max(3, len(columns) - 1))}2'],
                        heights={1: 28, shift: 32}, conditions=conditions)


# ---- 8. start and help -------------------------------------------------------------------------------
def start_tab(book):
    import buyer_use
    use = buyer_use.guide(book['spec'])
    logs = [t for t in book['tabs'] if t.kind == 'log']
    results = [t.name for t in book['tabs'] if t.kind != 'log']
    lines = [(clean_title(book['title']), look.S_BAND), ('Who it is for: ' + whole_sentences(use['buyer']), look.S_NOTE), ('', 0),
             ('Start in four steps', look.S_SECTION),
             *[(step, S_WRAP) for step in start_steps(book)], ('', 0),
             ('What is in this workbook', look.S_SECTION),
             ('Dashboard: key numbers, ' + ('two charts, the year by month' if book['dashboard']['table'] else 'a chart') + ' and your top 5.', S_WRAP)]
    for tab in logs:
        lines.append((f'{tab.name}: {ROWS} ready rows. You type.', S_WRAP))
    if results:
        lines.append((f'{", ".join(results)}: filled in by formulas from the other tabs.', S_WRAP))
    lines += [('Settings: year, first month, warning days and all menu words.', S_WRAP),
              ('Example: a filled tab with made-up rows. It never enters your totals.', S_WRAP),
              ('Instructions: what every column does.', S_WRAP), ('', 0),
              ('Good to know', look.S_SECTION),
              ('Blue headers and pale blue cells: you type. Dark grey headers and grey cells: formulas.', S_WRAP),
              ('Formula cells are locked so nothing breaks. There is no password: Review > Unprotect Sheet.', S_WRAP),
              ('Next year: save a new copy, clear your rows and change the year on Settings.', S_WRAP),
              ('This workbook organises your own records. It is not financial, tax or legal advice.', look.S_NOTE)]
    steps = [s for s in (book['spec'].get('instructions') or []) if s and not re.search(r'(?i)copy of|instructions (?:page|tab)|formula|sample row|save as', str(s))]
    if steps:
        at = next(i for i, l in enumerate(lines) if l[0] == 'What is in this workbook')
        lines[at:at] = [('Tips for this topic', look.S_SECTION)] + [(str(s), S_WRAP) for s in steps[:4]] + [('', 0)]
    return ms.cells_tab('Start Here', {(r, 0): (t, s, None) for r, (t, s) in enumerate(lines, 1) if t}, [96], 'start', heights={1: 30})


def instructions_tab(book):
    cells = {(1, 0): ('Instructions: what every column does', look.S_BAND, None)}
    r = 3
    cells[2, 0] = ('Filled example', look.S_SHOW_BOLD, None)
    cells[2, 1] = ('Made up', look.S_SHOW_TEXT, None)
    cells[2, 2] = (f'The Example tab shows {len(book["example"][1])} filled rows of {book["example"][0].name}.', look.S_SHOW_TEXT, None)
    for tab in book['tabs']:
        r += 1
        cells[r, 0] = (tab.name, look.S_SECTION, None)
        cells[r, 1] = ('', look.S_SECTION, None)
        cells[r, 2] = ('You type here' if tab.kind == 'log' else 'Filled in by formulas', look.S_SECTION, None)
        for column in tab.columns:
            r += 1
            cells[r, 0] = (column.name, look.S_SHOW_BOLD, None)
            cells[r, 1] = ('Formula' if column.formula else 'You type', look.S_SHOW_TEXT, None)
            cells[r, 2] = (column.help or 'Your own words.', look.S_SHOW_TEXT, None)
        r += 1
    import next_step                                 # U6-D-1: one line about the next pack, only when the owner switched it on
    sentence, url = next_step.for_spec(dict(book['spec'], title=book['title']))
    if sentence:
        cells[r + 1, 0], cells[r + 1, 2] = ('Next', look.S_SHOW_BOLD, None), (sentence, look.S_SHOW_TEXT, None)
        cells[r + 2, 2] = (url, look.S_SHOW_TEXT, None)
    return ms.cells_tab('Instructions', cells, [28, 14, 78], 'start', merges=['A1:C1'], heights={1: 28})


def design(spec, today=None, adjust=None):
    """(book, engine design) for a draft, or (None, None) when the draft has no usable tab."""
    import pdf_themes
    book = plan(spec, today, adjust)
    if book is None:
        return None, None
    theme = pdf_themes.get_theme_for_spec(spec)
    accent = str((theme.get('tokens') or {}).get('accent') or look.ACCENT)
    board = dashboard_tab(book)
    settings, example = settings_tab(book), example_tab(book)
    tabs = [start_tab(book), board] + [engine_tab(t) for t in book['tabs']] + [settings, example, instructions_tab(book)]
    return book, {'format': 'sheets', 'base': spec['short_name'], 'title': clean_title(book['title']), 'accent': accent, 'tabs': tabs, 'files_only': True,
                  'guide': lambda folder, workbook: sheet_guide.write(folder, workbook, book, accent, theme['slug'])}


def build_sheets(folder, spec):
    """The plug point of product_builder: (files, how-to steps), or None for the simple builder."""
    import india_packs                               # V4-C-4: a draft that names the tabs of an Indian workbook gets that workbook
    ready = india_packs.build(folder, spec)
    if ready:
        return ready
    book, made = design(spec)
    if book is None or not any(t.kind == 'log' for t in book['tabs']):
        return None
    if not ms.HAS_PILLOW:                            # no pictures possible: the workbook and its CSV copies still are
        made.pop('guide')
    files = ms.build(made, folder, spec)
    logs = [t.name for t in book['tabs'] if t.kind == 'log']
    tab, rows = book['example']
    if rows:
        spec['readme_example'] = f'{tab.name} - ' + '; '.join(
            f"{name}: {'[amount]' if any(c.name == name and c.kind == ms.MONEY for c in tab.columns) else value}"
            for name, value in list(rows[0].items())[:4])
    return files, [f'Open {files[0]} in Excel, or upload it to Google Drive and open it with Google Sheets.',
                   'Read the Start Here tab and look at the Example tab.',
                   'On Settings, check the year and change the lists to your own words.',
                   f'Type your records in the pale blue cells of {", ".join(logs[:3])}; the Dashboard adds everything up.']
