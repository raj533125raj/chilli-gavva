"""safety_shapes.py - do the services still answer in the form our code reads?

  look(part, answer)     what is wrong with this answer, in words ('' = nothing)
  guard(part, answer)    the same for an answer that is used right now; a changed form is kept, so that the part waits
  held(service)          why nothing may be written to this service at the moment ('' = go on)
  daily()                once a day: ask every service one harmless question

Only names of fields that our own code reads are kept, never a value and never a name we do not know. A changed form stops only its own part.
The next answer in the old form, or a repaired FORMS table, lets the part go on by itself.
Fields: 'must' = our code can not work without it (one or two empty rows may just be odd). 'always' = not even one row without it.
'seen' = not promised by the service's own page, but once it was there twice, it must stay.
Pages read on 30 December 2026: https://gumroad.com/api , the open answers of api.github.com and openrouter.ai; the others from our own code.
"""
import datetime as dt
import json
import os
from pathlib import Path
import re
import sqlite3
import urllib.parse

DAYS = 3                 # a changed form older than this counts no more: the next answer decides anew
FEW = 3                  # an empty field in fewer rows than this may be one odd row
PAGES = re.compile(r'next|cursor|bookmark|has_more|page_(?:key|token|url)', re.I)
TABLE = ('CREATE TABLE IF NOT EXISTS safety_shapes(part TEXT PRIMARY KEY, seen TEXT NOT NULL DEFAULT "{}", problem TEXT NOT NULL DEFAULT "", '
         'at TEXT NOT NULL DEFAULT "", looked TEXT NOT NULL DEFAULT "", told TEXT NOT NULL DEFAULT "")')
_TIME = re.compile(r'\d{4}-\d\d-\d\d[T ]\d\d:\d\d(:\d\d(\.\d+)?)?(Z|[+-]\d\d:?\d\d)$')
TYPES = {'text': lambda v: isinstance(v, str) and bool(v), 'number': lambda v: type(v) is int, 'yes/no': lambda v: type(v) is bool,
         'list': lambda v: isinstance(v, list), 'group': lambda v: isinstance(v, dict), 'time': lambda v: isinstance(v, str) and bool(_TIME.match(v))}
# part: (service, name for the owner, where the rows are ('' = the answer itself), {field: (type, rule)}, page field)
FORMS = {
    'gumroad sales': ('gumroad', 'Gumroad sales', 'sales', {
        'id': ('text', 'must'), 'product_id': ('text', 'must'), 'created_at': ('time', 'must'), 'price': ('number', 'must'), 'currency': ('text', 'must'),
        'refunded': ('yes/no', 'seen'), 'chargedback': ('yes/no', 'seen'), 'disputed': ('yes/no', 'seen'), 'dispute_won': ('yes/no', 'seen')}, 'next_page_key'),
    'gumroad products': ('gumroad', 'Gumroad products', 'products', {
        'id': ('text', 'must'), 'name': ('text', 'must'), 'published': ('yes/no', 'must'), 'short_url|url': ('text', 'must'), 'price': ('number', 'must'),
        'deleted': ('yes/no', 'seen')}, 'next_page_key'),
    'gumroad product': ('gumroad', 'Gumroad product', 'product', {
        'id': ('text', 'must'), 'name': ('text', 'must'), 'published': ('yes/no', 'must'), 'short_url|url': ('text', 'must'), 'price': ('number', 'must')}, ''),
    'pinterest boards': ('pinterest', 'Pinterest boards', 'items', {'id': ('text', 'always'), 'name': ('text', 'always')}, 'bookmark'),
    'github pulls': ('github', 'GitHub repairs', '', {
        'number': ('number', 'must'), 'title': ('text', 'must'), 'state': ('text', 'must'), 'user.login': ('text', 'must'), 'head.sha': ('text', 'must'),
        'head.ref': ('text', 'must'), 'base.ref': ('text', 'must')}, ''),
    'github runs': ('github', 'GitHub runs', 'workflow_runs', {
        'id': ('number', 'must'), 'status': ('text', 'must'), 'path': ('text', 'must'), 'head_sha': ('text', 'must'), 'created_at': ('time', 'must')}, ''),
    'cloudflare worker': ('cloudflare', 'Alarm clock settings', 'result', {'bindings': ('list', 'must')}, ''),
    'telegram me': ('telegram', 'Telegram', 'result', {'id': ('number', 'must'), 'username': ('text', 'must')}, ''),
    'groq models': ('groq', 'Groq AI', 'data', {'id': ('text', 'must')}, ''),
    'gemini models': ('gemini', 'Gemini AI', 'models', {'name': ('text', 'must')}, ''),
    'openrouter models': ('openrouter', 'OpenRouter AI', 'data', {'id': ('text', 'must')}, ''),
}


def _utc(now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    return now.replace(tzinfo=dt.timezone.utc) if now.tzinfo is None else now.astimezone(dt.timezone.utc)


def _get(row, path):
    """(there, value). 'a|b' = one of the two is enough."""
    if '|' in path:
        found = [_get(row, one) for one in path.split('|')]
        return next((pair for pair in found if pair[1] is not None), found[0])
    for name in path.split('.'):
        if not isinstance(row, dict) or name not in row:
            return False, None
        row = row[name]
    return True, row


def look(part, answer, seen=None, first=True):
    """The problems of this answer as a list of (field, words). seen = {field: how many looks had it}."""
    _service, _name, place, fields, page = FORMS[part]
    seen = seen or {}
    if place and not isinstance(answer, dict):
        return [('', 'not a group')]
    if place and place not in answer:
        return [(place, 'gone')]
    rows = answer[place] if place else answer
    if isinstance(rows, dict) and part not in ('gumroad sales', 'gumroad products', 'pinterest boards', 'github pulls', 'github runs') and not part.endswith('models'):
        rows = [rows]
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        return [(place or 'list', 'other type')]
    found = []
    for field, (kind, rule) in fields.items():
        if not rows:
            break
        values = [_get(row, field) for row in rows]
        gone = sum(not there or value is None for there, value in values)
        wrong = sum(there and value is not None and not TYPES[kind](value) for there, value in values)
        known = seen.get(field, 0) >= 2
        if wrong * 2 >= len(rows):
            found.append((field, 'other type'))
        elif gone == len(rows) and (known or rule == 'always' or rule == 'must' and gone >= FEW) or rule == 'must' and gone * 2 >= len(rows) and gone >= FEW:
            found.append((field, 'gone'))
    if page:
        there, value = _get(answer, page)
        if there and value not in (None, '') and not isinstance(value, str):
            found.append((page, 'other type'))
        elif not value:
            # More pages under another name: what follows would never be read.
            if any(PAGES.search(name) and name != page and more for name, more in answer.items()):
                found.append((page, 'other name'))
            elif first and rows and part == 'gumroad products' and seen.get(page, 0) >= 2:
                found.append((page, 'gone'))
    return found


# ---- memory -----------------------------------------------------------------------------------------------------------------
def _memory(db_path):
    """The robot's database, or '' where there is none to learn in: a tool, or the one all tests share (a broken answer of one test is no news for the next)."""
    import guardrails
    path, shared = str(db_path or guardrails.DB_PATH), getattr(guardrails, '_TEST_DATABASE', None)
    return '' if not Path(path).is_file() or shared and Path(path).parent == Path(shared.name) else path


def rows(db_path=None):
    path = Path(_memory(db_path) or '-')
    if not path.is_file():
        return {}
    try:
        conn = sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True, timeout=2)
        try:
            found = conn.execute('SELECT part,seen,problem,at,looked,told FROM safety_shapes').fetchall()
        finally:
            conn.close()
        return {row[0]: dict(zip(('seen', 'problem', 'at', 'looked', 'told'), (json.loads(row[1]),) + row[2:])) for row in found if row[0] in FORMS}
    except (sqlite3.Error, ValueError):
        return {}


def _write(part, db_path, **values):
    """True when it is kept. A busy database is no reason to stop a sale."""
    try:
        import guardrails
        db_path = _memory(db_path)
        if not db_path:
            return False
        conn = guardrails.connect(db_path)
        try:
            with conn:
                conn.execute(TABLE)
                conn.execute('INSERT OR IGNORE INTO safety_shapes(part) VALUES(?)', (part,))
                for name, value in values.items():
                    conn.execute(f'UPDATE safety_shapes SET {name}=? WHERE part=?', (value, part))
        finally:
            conn.close()
        return True
    except sqlite3.Error:
        return False


def guard(part, answer, db_path=None, now=None, first=True):
    """Words when this answer may not be used, else ''. Learns the fields of a good answer once a day."""
    old = rows(db_path).get(part, {'seen': {}, 'problem': '', 'at': '', 'looked': '', 'told': ''})
    now = _utc(now)
    found = look(part, answer, old['seen'], first)
    if found:
        words = ', '.join(f'{field} {what}'.strip() for field, what in found[:4])
        if words != old['problem']:
            _write(part, db_path, problem=words, at=now.isoformat(), told='')
        return f'{FORMS[part][1]}: answer form maarindi ({words})'
    place = FORMS[part][2]
    data = answer.get(place) if place else answer
    data = [data] if isinstance(data, dict) else data
    if not data:
        return ''                              # an empty list proves nothing
    if old['problem']:
        _write(part, db_path, problem='', at=now.isoformat(), told='back' if old['told'] == 'said' else '')
    if first and old['looked'] != now.date().isoformat():
        seen = dict(old['seen'])
        for field in FORMS[part][3]:
            if any(_get(row, field)[1] is not None for row in data):
                seen[field] = min(seen.get(field, 0) + 1, 9)
        page = FORMS[part][4]
        if page:
            seen[page] = min(seen.get(page, 0) + 1, 9) if answer.get(page) else 0
        _write(part, db_path, seen=json.dumps(seen), looked=now.date().isoformat())
    return ''


def held(service, db_path=None, now=None):
    for part, row in rows(db_path).items():
        if FORMS[part][0] == service and row['problem']:
            try:
                age = _utc(now) - _utc(dt.datetime.fromisoformat(row['at']))
            except ValueError:
                continue
            if dt.timedelta(0) <= age <= dt.timedelta(days=DAYS):
                return f"{FORMS[part][1]}: answer form maarindi ({row['problem']})"
    return ''


def gumroad_part(endpoint):
    """Which form belongs to this address of the shop, and whether it is the first page."""
    path, _, query = str(endpoint).partition('?')
    first = 'page_key=' not in query
    if path in ('/sales', '/products'):
        return 'gumroad ' + path[1:], first
    return ('gumroad product' if re.fullmatch(r'/products/[^/]+', path) else ''), first


# ---- once a day -------------------------------------------------------------------------------------------------------------
def questions(env):
    """{part: (address, headers)} for every service whose key is here. All of them only read."""
    repo, found = env.get('GITHUB_REPOSITORY', ''), {}
    bearer = lambda name: {'Authorization': 'Bearer ' + env.get(name, '')}
    if env.get('GUMROAD_ACCESS_TOKEN', '').strip():
        found['gumroad products'] = ('https://api.gumroad.com/v2/products', bearer('GUMROAD_ACCESS_TOKEN'))
        found['gumroad sales'] = ('https://api.gumroad.com/v2/sales', bearer('GUMROAD_ACCESS_TOKEN'))
    if env.get('PINTEREST_ACCESS_TOKEN', '').strip():
        found['pinterest boards'] = ('https://api.pinterest.com/v5/boards?page_size=25', bearer('PINTEREST_ACCESS_TOKEN'))
    if env.get('GITHUB_TOKEN', '').strip() and re.fullmatch(r'[\w.-]+/[\w.-]+', repo):
        found['github pulls'] = (f'https://api.github.com/repos/{repo}/pulls?state=all&per_page=3', bearer('GITHUB_TOKEN'))
        found['github runs'] = (f'https://api.github.com/repos/{repo}/actions/runs?per_page=3', bearer('GITHUB_TOKEN'))
    if env.get('TELEGRAM_BOT_TOKEN', '').strip():
        found['telegram me'] = ('https://api.telegram.org/bot' + env['TELEGRAM_BOT_TOKEN'] + '/getMe', {})
    if env.get('GROQ_API_KEY', '').strip():
        found['groq models'] = ('https://api.groq.com/openai/v1/models', bearer('GROQ_API_KEY'))
    if env.get('GEMINI_API_KEY', '').strip():
        found['gemini models'] = ('https://generativelanguage.googleapis.com/v1beta/models?pageSize=5', {'x-goog-api-key': env['GEMINI_API_KEY']})
    if env.get('OPENROUTER_API_KEY', '').strip():
        found['openrouter models'] = ('https://openrouter.ai/api/v1/models', {})
    if env.get('CF_API_TOKEN', '').strip() and env.get('CF_ACCOUNT_ID', '').strip():
        import deploy_worker
        account = urllib.parse.quote(env['CF_ACCOUNT_ID'], safe='')
        found['cloudflare worker'] = (f'https://api.cloudflare.com/client/v4/accounts/{account}/workers/scripts/{deploy_worker.SCRIPT}/settings', bearer('CF_API_TOKEN'))
    return found


def _ask(address, headers):
    """The answer, or None when there was none. A big list of products is a normal answer."""
    import urllib.request
    try:
        with urllib.request.urlopen(urllib.request.Request(address, headers={'User-Agent': 'robot-form-check', **headers}), timeout=4) as reply:
            return json.loads(reply.read(8 * 1024 * 1024))
    except (OSError, ValueError):
        return None


def daily(db_path=None, now=None, env=None, ask=_ask, most=99, only=None):
    """{part: '' | words} of the questions asked now. A part that was used today already needs no question."""
    env, today, found = os.environ if env is None else env, _utc(now).date().isoformat(), {}
    known = rows(db_path)
    for part, (address, headers) in questions(env).items():
        old = known.get(part, {})
        if len(found) >= most or only and FORMS[part][0] not in only or old.get('looked') == today and not old.get('problem'):
            continue
        answer = ask(address, headers)
        if answer is None:
            continue                           # no answer says nothing about the form
        found[part] = guard(part, answer, db_path, now)
        if not found[part]:
            _write(part, db_path, looked=today)          # also for an empty list
    return found


def evening_line(db_path=None, now=None):
    for part, row in rows(db_path).items():
        if row['problem'] and row['told'] != 'said':
            waits = 'Aa pani matrame aapanu; migathavi nadustunnayi.' if FORMS[part][0] in ('gumroad', 'pinterest') else 'Robot nadustondi.'
            return f'{FORMS[part][1]} answer kotthaga undi. {waits} Lead ki cheppandi.'
        if row['told'] == 'back':
            return f'{FORMS[part][1]} malli mamuluga undi. Pani modalayyindi.'
    return ''


def mark_reported(db_path=None, now=None):
    for part, row in rows(db_path).items():
        if row['problem'] and row['told'] != 'said' or row['told'] == 'back':
            _write(part, db_path, told='said' if row['problem'] else '')
            return
