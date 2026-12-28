"""brain_trace.py - the diary of the AI team: one short row per step (who, which work, which AI, seconds, tries, pass or fail, why).

Never a prompt, an answer or a private value: the reason is one word from REASONS. Rows live KEEP_DAYS, then one line per day, role and
model stays. Writing never raises and never stops the work. `with role('critic', 57):` names who is working; the AI router adds the rest.
"""
import contextlib
import contextvars
import datetime as dt
import json
import os
import re
import sqlite3
import time

import guardrails

KEEP_DAYS = 30
MAX_ROWS = 40000
_ROLE = contextvars.ContextVar('brain_role', default=('', None))
# reason code: words that lead to it (first hit wins). Free text goes in, only the code is saved.
REASONS = (
    ('ai_silent', r'ai answer unavailable|no ai|ai (?:is )?down|waiting.ai|no answer'),
    ('quota', r'quota|rate.?limit|too many requests|allocation'), ('timeout', r'time.?out|timed out'),
    ('invalid_model', r'invalid.model|model .*(?:retired|not found|unavailable)'), ('network', r'network|connection'),
    ('bad_answer', r'response.parse|empty.response|invalid json|not json'),
    ('false_claim', r'claim|promise|guarantee|not in files|unsupported'), ('copy', r'duplicate|too similar|copy of|already (?:have|made|exists)|repeat'),
    ('buyer_unclear', r'buyer|audience|persona'), ('thin', r'too short|thin|depth|detail|few pages|lacks'),
    ('format', r'format|cannot (?:be )?buil[dt]|not buildable'), ('title', r'title'), ('price', r'price|usd'), ('tags', r'tags?\b'),
    ('missing_part', r'missing|section'), ('score_low', r'score|below|conviction'), ('layout', r'layout|margin|overlap|cut off|font'),
    ('refused_action', r'not allowed|refused|forbidden'), ('unknown_error', r'error|exception|failed'))
CODES = tuple(code for code, _ in REASONS) + ('other', 'too_large', 'capacity', 'authentication')


def code(reason):
    """One word of CODES for any free text ('' stays '')."""
    text = ' '.join(str(reason or '').split()).lower()
    if not text or text in CODES:
        return text
    return next((name for name, words in REASONS if re.search(words, text)), 'other')


def connect(db_path=None):
    conn = sqlite3.connect(guardrails._effective_db(db_path), timeout=5)
    conn.execute('CREATE TABLE IF NOT EXISTS brain_trace(id INTEGER PRIMARY KEY, ts TEXT NOT NULL, run TEXT, role TEXT NOT NULL, item TEXT, '
                 'company TEXT, model TEXT, seconds REAL, tries INTEGER, ok INTEGER NOT NULL, reason TEXT)')
    conn.execute('CREATE TABLE IF NOT EXISTS brain_trace_days(day TEXT, role TEXT, company TEXT, model TEXT, steps INTEGER, ok INTEGER, '
                 'seconds REAL, PRIMARY KEY(day, role, company, model))')
    conn.execute('CREATE TABLE IF NOT EXISTS brain_state(key TEXT PRIMARY KEY, value TEXT NOT NULL, ts TEXT NOT NULL)')
    return conn


def utc(now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    return now.replace(tzinfo=dt.timezone.utc) if now.tzinfo is None else now.astimezone(dt.timezone.utc)


def stamp(now=None):
    return utc(now).isoformat(timespec='seconds')


@contextlib.contextmanager
def role(name, item=None):
    """Everything inside belongs to this role (and piece of work)."""
    token = _ROLE.set((str(name), item))
    try:
        yield
    finally:
        _ROLE.reset(token)


def current():
    return _ROLE.get()


def _word(value, size=80):
    value = str(value or '')
    return value if re.fullmatch(r'[\w@./: -]{0,%d}' % size, value) else 'other'


def note(name=None, ok=True, item=None, reason='', company='', model='', seconds=0.0, tries=1, db_path=None, now=None):
    """Write one step. Returns True when it was saved; a diary that cannot be written never stops the work."""
    who, piece = _ROLE.get()
    try:
        conn = connect(db_path)
        try:
            with conn:
                conn.execute('INSERT INTO brain_trace(ts,run,role,item,company,model,seconds,tries,ok,reason) VALUES(?,?,?,?,?,?,?,?,?,?)',
                             (stamp(now), _word(os.environ.get('GITHUB_RUN_ID'), 20), _word(name or who or 'unnamed', 60),
                              _word(piece if item is None else item, 40), _word(company, 40), _word(model), round(float(seconds), 2),
                              int(tries), int(bool(ok)), '' if ok else code(reason) or 'other'))
        finally:
            conn.close()
        return True
    except (sqlite3.Error, OSError, ValueError, TypeError):
        return False


@contextlib.contextmanager
def step(name, item=None, db_path=None):
    """Time one step: `with step('spec writer', 57) as s: ...; s.update(ok=False, reason='too short')`. An error is a fail and goes on."""
    row, start = {'ok': True, 'reason': ''}, time.monotonic()
    try:
        with role(name, item):
            yield row
    except Exception as exc:
        row.update(ok=False, reason='no answer' if type(exc).__name__ == 'AIUnavailable' else type(exc).__name__ + ' error')
        raise
    finally:
        if not row.get('skip'):
            note(name, row['ok'], row.get('item', item), row['reason'], seconds=time.monotonic() - start, db_path=db_path)


def tidy(db_path=None, now=None):
    """Rows older than KEEP_DAYS become one line a day per role and model."""
    limit = (utc(now) - dt.timedelta(days=KEEP_DAYS)).date().isoformat()
    conn = connect(db_path)
    try:
        with conn:
            conn.execute("INSERT INTO brain_trace_days SELECT substr(ts,1,10),role,COALESCE(company,''),COALESCE(model,''),COUNT(*),SUM(ok),SUM(seconds) "
                         'FROM brain_trace WHERE ts<? GROUP BY 1,2,3,4 ON CONFLICT(day,role,company,model) DO UPDATE SET '
                         'steps=steps+excluded.steps, ok=ok+excluded.ok, seconds=seconds+excluded.seconds', (limit,))
            gone = conn.execute('DELETE FROM brain_trace WHERE ts<?', (limit,)).rowcount
            conn.execute('DELETE FROM brain_trace WHERE id<=(SELECT MAX(id) FROM brain_trace)-?', (MAX_ROWS,))
        return gone
    finally:
        conn.close()


def _ask(sql, args, db_path):
    conn = connect(db_path)
    try:
        return conn.execute(sql, args).fetchall()
    except sqlite3.OperationalError as exc:
        if 'no such table' not in str(exc):
            raise
        return []                      # that part of the robot has not worked yet
    finally:
        conn.close()


def _since(days, now):
    return stamp(utc(now) - dt.timedelta(days=days))


def failing(db_path=None, now=None, days=7, least=5):
    """[(role, fails, steps, most common reason)] - the role that fails most often first."""
    rows = _ask('SELECT role, SUM(1-ok), COUNT(*) FROM brain_trace WHERE ts>=? GROUP BY role HAVING COUNT(*)>=? AND SUM(1-ok)>0 '
                'ORDER BY 1.0*SUM(1-ok)/COUNT(*) DESC, role', (_since(days, now), least), db_path)
    return [(who, fails, steps, _ask('SELECT reason FROM brain_trace WHERE role=? AND ok=0 AND ts>=? GROUP BY reason ORDER BY COUNT(*) DESC, reason LIMIT 1',
                                     (who, _since(days, now)), db_path)[0][0]) for who, fails, steps in rows]


def slowest(db_path=None, now=None, days=7, limit=5):
    """[(role, seconds for one step, steps)]"""
    return [(r, round(s, 2), n) for r, s, n in _ask('SELECT role, AVG(seconds), COUNT(*) FROM brain_trace WHERE ts>=? GROUP BY role '
            'HAVING AVG(seconds)>0 ORDER BY 2 DESC LIMIT ?', (_since(days, now), limit), db_path)]


def journey(item, db_path=None):
    """What one piece of work went through: [(ts, role, ok, reason, company, seconds)]"""
    return _ask('SELECT ts, role, ok, reason, company, seconds FROM brain_trace WHERE item=? ORDER BY id', (str(item),), db_path)


def best_ai(name, db_path=None, now=None, days=30, least=5):
    """[(company, model, passed, steps)] for one role, best first."""
    return _ask("SELECT company, model, SUM(ok), COUNT(*) FROM brain_trace WHERE role=? AND company<>'' AND ts>=? GROUP BY company, model "
                'HAVING COUNT(*)>=? ORDER BY 1.0*SUM(ok)/COUNT(*) DESC, COUNT(*) DESC', (name, _since(days, now), least), db_path)


def last(name, db_path=None):
    """Time of the last step of a role, or ''."""
    return _ask('SELECT MAX(ts) FROM brain_trace WHERE role=?', (name,), db_path)[0][0] or ''


def why(item, db_path=None):
    """One line for /why and the Doctor: where this piece of work stopped, '' when nothing failed last."""
    rows = journey(item, db_path)
    if not rows or rows[-1][2]:
        return ''
    ts, who, _ok, reason, company, _s = rows[-1]
    return f"{who}: {reason}{' (' + company + ')' if company else ''}, {ts[:10]}"


def story(item, db_path=None):
    """The journey of one product for the owner: at most five lines."""
    rows = [r for r in journey(item, db_path) if not r[4]] or journey(item, db_path)
    if not rows:
        return f'#{item} gurinchi diary lo inka em ledu.\nNext: /cubes'
    fails, steps = [r for r in rows if not r[2]], ' → '.join(f"{r[1]} {'✅' if r[2] else '❌'}" for r in rows[-8:])
    seconds = sum(r[5] or 0 for r in journey(item, db_path))
    return '\n'.join([f'#{item}: {len(rows)} steps, {len(fails)} sarlu aagindi, AI time {round(seconds)} s.', steps,
                      f'Last ga aagindi: {fails[-1][1]} ({fails[-1][3]}), {fails[-1][0][:10]}.' if fails else 'Ekkada aagaledu.', f'Next: /view {item}'])


def save(key, value, db_path=None, now=None):
    conn = connect(db_path)
    try:
        with conn:
            conn.execute('INSERT OR REPLACE INTO brain_state VALUES(?,?,?)', (key, json.dumps(value, ensure_ascii=False, sort_keys=True), stamp(now)))
    finally:
        conn.close()


def load(key, db_path=None, now=None, max_days=None, default=None):
    """The saved value, or default when it is missing or older than max_days (an old result is not a measurement any more)."""
    row = _ask('SELECT value, ts FROM brain_state WHERE key=?', (key,), db_path)
    if not row or (max_days is not None and row[0][1] < _since(max_days, now)):
        return default
    return json.loads(row[0][0])
