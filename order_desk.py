"""U2-G/J: the private shelf of custom orders, and what the owner should not forget.

Only what an order needs is saved, in the private database: the client's text without e-mail addresses (they would also stop the
robot's daily save), the states, and Telegram's own number of a file the client sent. The file itself is never saved; it is fetched
again when the order is built. 60 days after 'paid', or at once with forget(), the order is deleted; a line of plain counts stays.

States: asked -> open -> building -> ready -> sent -> paid, or refused / stopped.
"""
import datetime as dt
import json
import re
import sqlite3
from pathlib import Path

import guardrails

KEEP_DAYS, NUDGE_DAYS = 60, 2
OPEN = ('asked', 'open', 'building', 'ready', 'sent')
HOURS = {'small': 2, 'medium': 4, 'large': 8}                 # the owner's own time: talking, looking, sending
EMAIL = 'name@example.com'


def connect(db_path=None):
    conn = guardrails.connect(db_path)
    conn.execute('PRAGMA secure_delete=ON')
    conn.execute('CREATE TABLE IF NOT EXISTS custom_orders (id INTEGER PRIMARY KEY AUTOINCREMENT, state TEXT NOT NULL, touched TEXT NOT NULL, data TEXT NOT NULL)')
    conn.execute('CREATE TABLE IF NOT EXISTS custom_order_counts (id INTEGER PRIMARY KEY, service TEXT, state TEXT, seconds REAL, changes INTEGER, agreed REAL, got REAL, sign TEXT)')
    conn.commit()
    return conn


def _exists(db_path):
    """No table and no file are made just by looking."""
    path = Path(db_path or guardrails.DB_PATH)
    if not path.is_file():
        return False
    conn = sqlite3.connect(f'file:{path}?mode=ro', uri=True)
    try:
        return bool(conn.execute("SELECT 1 FROM sqlite_master WHERE name='custom_orders'").fetchone())
    except sqlite3.Error:
        return False
    finally:
        conn.close()


def moment(now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    if isinstance(now, (int, float)):
        now = dt.datetime.fromtimestamp(now, dt.timezone.utc)
    return now if now.tzinfo else now.replace(tzinfo=dt.timezone.utc)


def private(text):
    """The text without e-mail addresses, keys and passwords: these are never saved."""
    import secret_guard
    text = secret_guard.EMAIL.sub(EMAIL, str(text))
    return secret_guard.scrub_text(text)


# ---- orders ------------------------------------------------------------------------------------------------------
def add(text, db_path=None, now=None, service='', part_of=0):
    """A new order from a client's message. Returns its number."""
    stamp = moment(now).isoformat()
    data = {'text': private(text), 'service': service, 'part_of': part_of, 'answers': [], 'changes': [], 'skipped': [], 'looked': [], 'hints': [], 'file': '', 'file_name': '', 'had_file': False, 'logo': '',
            'created': stamp, 'sent': '', 'paid': '', 'thanked': False, 'seconds': 0, 'agreed': 0, 'got': 0, 'sign': '', 'reminded': {}}
    with connect(db_path) as conn:
        return conn.execute('INSERT INTO custom_orders (state, touched, data) VALUES (?,?,?)', ('asked', stamp, json.dumps(data, ensure_ascii=False))).lastrowid


def _row(row):
    return dict(json.loads(row[3]), id=row[0], state=row[1], touched=row[2])


def get(number, db_path=None):
    if not _exists(db_path):
        return None
    with connect(db_path) as conn:
        row = conn.execute('SELECT id, state, touched, data FROM custom_orders WHERE id=?', (number,)).fetchone()
    return _row(row) if row else None


def every(db_path=None):
    if not _exists(db_path):
        return []
    with connect(db_path) as conn:
        return [_row(r) for r in conn.execute('SELECT id, state, touched, data FROM custom_orders ORDER BY id')]


def save(rec, db_path=None, now=None, touch=True):
    data = {k: v for k, v in rec.items() if k not in ('id', 'state', 'touched')}
    if touch:
        rec['touched'] = moment(now).isoformat()
        data['reminded'] = rec['reminded'] = {}
    with connect(db_path) as conn:
        conn.execute('UPDATE custom_orders SET state=?, touched=?, data=? WHERE id=?', (rec['state'], rec['touched'], json.dumps(data, ensure_ascii=False), rec['id']))
    return rec


def source(rec):
    """Everything the client wrote. The numbers in front of his answers are taken off: '1. Excel' is no list of columns."""
    answers = [re.sub(r'(?m)^\s*\d+\s*[.):-]\s*', '', a) for a in rec['answers']]
    return '\n'.join([rec['text']] + answers + rec['changes'])


def read(rec, table=None):
    """The order as it stands now: message, answers, then every change."""
    import order_build
    import order_change
    import order_read
    day = dt.datetime.fromisoformat(rec['created']).date()
    answers = [re.sub(r'(?m)^\s*\d+\s*[.):-]\s*', '', a) for a in rec['answers']]
    text = '\n'.join([rec['text']] + [order_change.ONLY.sub('', a) for a in answers])
    order = order_read.read(text, day, rec['service'])
    if order['refused']:
        return order
    if table and order['service'] == 'sheet':
        order_build.use_table(order, table)
        order['questions'] = [q for q in order['questions'] if not re.match('Do you have an old list|What do you want to keep track of|Which columns do you need', q)]
    if order['service'] == 'sheet':
        order_change.start_small(order, answers)
    if order['service']:
        for hint in rec.get('hints') or ():
            order_change.apply(order, 'add a column ' + hint, day)
        for change in rec['changes']:
            order_change.apply(order, change, day)
    if rec['answers']:                                        # he answered: what is still open is built with our ideas
        order['asked'], order['questions'] = order['questions'], [q for q in order['questions'] if _needed(order, q)]
    order['skipped'], order['looked'] = list(rec['skipped']), list(rec['looked'])
    return order


def ai_answer(rec):
    """He asked for work without AI and we told him how we work: 'yes', 'no' or '' (he did not say)."""
    said = ''
    for text in rec['answers']:
        if re.search(r"(?i)\b(?:do(?:es)? not|don't|doesn't) (?:mind|matter)|no problem|(?:is|that's|it's) (?:ok(?:ay)?|fine)(?! \w+ not)", text):
            said = 'yes'
        elif re.search(r"(?i)\bnot (?:ok(?:ay)?|fine|good|for me)|isn't (?:ok(?:ay)?|fine)|rather not|(?:do not|don't) want|no,? thank|no,? sorry|without (?:any )?ai|(?:only|want) a human|^\W*no\W*$", text):
            said = 'no'
        elif re.search(r'(?i)\b(?:yes|yeah|ok(?:ay)?|sure|go ahead|your choice)\b', text):
            said = 'yes'
    return said


def _needed(order, question):
    """A question that must have an answer before anything can be built."""
    if order['service'] == 'resume':
        person = order['spec']['person']
        return not person['name'] and 'full name' in question or not person['sections'] and question.startswith(('Where did you work', 'Which school'))
    return order['service'] == 'sheet' and not order['spec']['tabs'] or order['service'] == 'planner' and not order['spec']['pages'] and question.startswith('What is the planner') or not order['service']


def ready_to_build(order):
    if not order['service'] or order['refused']:
        return False
    if order['service'] == 'resume':
        return bool(order['spec']['person']['name'] and order['spec']['person']['sections'])
    return bool(order['spec'].get('tabs') if order['service'] == 'sheet' else order['spec'].get('pages'))


# ---- the end of an order -----------------------------------------------------------------------------------------
def _count(conn, rec):
    conn.execute('INSERT OR REPLACE INTO custom_order_counts VALUES (?,?,?,?,?,?,?,?)',
                 (rec['id'], rec.get('kind') or rec['service'], rec['state'], rec['seconds'], len(rec['changes']), rec['agreed'], rec['got'], rec['sign']))


def forget(number, db_path=None):
    """Deletes everything about the client. Counts and amounts stay, without a word of his."""
    rec = get(number, db_path)
    if not rec:
        return False
    with connect(db_path) as conn:
        _count(conn, rec)
        conn.execute('DELETE FROM custom_orders WHERE id=?', (number,))
    return True


def money_counts(db_path=None, since='', until='9999'):
    """Orders that were paid on these days, for /money (it always asked for this, but nobody answered)."""
    import gumroad_autolist as auto
    if not _exists(db_path):
        return None
    days = [auto.local_day(dt.datetime.fromisoformat(r['paid'])) for r in every(db_path) if r['state'] == 'paid' and r['paid']]
    return sum(since <= day <= until for day in days)


def clean(db_path=None, now=None):
    """60 days after 'paid' (or after the last word of a stopped or refused order) the client's data goes. Returns the numbers."""
    now, gone = moment(now), []
    for rec in every(db_path):
        end = rec['paid'] if rec['state'] == 'paid' else rec['touched'] if rec['state'] in ('stopped', 'refused') else ''
        if end and now - dt.datetime.fromisoformat(end) >= dt.timedelta(days=KEEP_DAYS) and forget(rec['id'], db_path):
            gone.append(rec['id'])
    return gone


# ---- private numbers ------------------------------------------------------------------------------------------------
def numbers(db_path=None):
    """{service: {'orders','paid','seconds','changes','agreed': {sign: n},'got': {sign: n}}}. For the owner's chat only."""
    if not _exists(db_path):
        return {}
    with connect(db_path) as conn:
        rows = [dict(zip(('id', 'service', 'state', 'seconds', 'changes', 'agreed', 'got', 'sign'), r)) for r in conn.execute('SELECT * FROM custom_order_counts')]
    rows += [dict(r, service=r.get('kind') or r['service'], changes=len(r['changes'])) for r in every(db_path) if r['state'] != 'refused']
    out = {}
    for row in rows:
        if row['state'] == 'refused':
            continue
        mine = out.setdefault(row['service'] or 'other', {'orders': 0, 'paid': 0, 'seconds': 0, 'changes': 0, 'agreed': {}, 'got': {}})
        mine['orders'] += 1
        mine['paid'] += row['state'] == 'paid'
        mine['seconds'] += row['seconds'] or 0
        mine['changes'] += row['changes'] or 0
        for key in ('agreed', 'got'):
            if row[key]:
                mine[key][row['sign']] = mine[key].get(row['sign'], 0) + row[key]
    return out


def price_helper(order, rate):
    """(low, high) from the owner's own hourly rate and the size of the order; a rush costs a little more. No rate -> None."""
    if not rate:
        return None
    hours = HOURS[order['size']] * (1.25 if order['flags']['rush'] else 1)
    nice = lambda v: round(v) if v < 100 else round(v / 5) * 5
    return nice(rate * hours * .8), nice(rate * hours * 1.2)


# ---- once per robot run, and the evening card ----------------------------------------------------------------------------
def due(db_path=None, now=None):
    """[(number, kind)] of what the owner forgot: no answer for two days, ready but not sent, sent and paid but no thank-you."""
    now, out = moment(now), []
    for rec in every(db_path):
        still = now - dt.datetime.fromisoformat(rec['touched'])
        kind = {'asked': 'answer', 'open': 'build', 'building': 'build', 'ready': 'send', 'sent': 'paid?'}.get(rec['state'])
        if rec['state'] == 'paid' and not rec['thanked']:
            kind = 'thanks'
        wait = {'answer': NUDGE_DAYS, 'build': 1, 'send': .5, 'paid?': 4, 'thanks': .5}.get(kind)
        if kind and still >= dt.timedelta(days=wait) and kind not in rec['reminded'] and (kind != 'thanks' or still <= dt.timedelta(days=14)):
            out.append((rec['id'], kind))
    return out


SAYS = {'answer': 'Order {n}: client 2 rojulu reply ivvaledu. /order {n} nudge', 'build': 'Order {n}: files inka build cheyaledu. /order {n} build', 'send': 'Order {n}: files ready, client ki pampaledu. /order {n}',
        'paid?': 'Order {n}: pampi 4 rojulu ayyindi. Payment vachinda? /order {n} paid', 'thanks': 'Order {n}: thank you cheppaledu. /order {n} thanks'}


def run(db_path=None, now=None):
    """Reminders for the owner only (each one once), and the 60-day cleaning. Returns the lines it sent."""
    clean(db_path, now)
    found = due(db_path, now)[:3]
    if not found:
        return []
    lines = [SAYS[kind].format(n=n) for n, kind in found]
    import notify
    first = '/order ' + str(found[0][0]) + {'answer': ' nudge', 'build': ' build', 'send': '', 'paid?': ' paid', 'thanks': ' thanks'}[found[0][1]]
    if not notify.send('\n'.join(lines) + f'\nNext: {first}', db_path=db_path, now=now):
        return []
    for number, kind in found:
        rec = get(number, db_path)
        rec['reminded'][kind] = moment(now).isoformat()
        save(rec, db_path, now, touch=False)
    return lines


def _tonight(db_path=None):
    states = [r['state'] for r in every(db_path)]
    count = lambda *names: sum(states.count(n) for n in names)
    parts = [(count('asked'), 'answer kosam'), (count('open', 'building'), 'build cheyali'), (count('ready'), 'pampali'), (count('sent'), 'payment kosam')]
    return ', '.join(f'{n} {words}' for n, words in parts if n)


def evening_line(db_path=None, now=None):
    """'' or one short line. The same line is not told twice."""
    import gumroad_autolist as auto
    line = _tonight(db_path)
    return f'Custom orders: {line}. /orders' if line and line != auto.get('order_desk_told', '', db_path) else ''


def mark_reported(db_path=None):
    import gumroad_autolist as auto
    auto.put('order_desk_told', _tonight(db_path), db_path)
