"""brain_board.py - the 84 talk to each other: short messages about one piece of work, at most three rounds, then the manager decides.

Kinds: handover, question, answer, objection, pass, fail. The robot writes them where the work really happens (stage gate, council, checker, test
buyers, second reader), so nobody has to remember to talk. An open objection goes into the next question to the maker (open_for). agent_board.py
keeps its own job: it queues the real repair of a draft or a pack.
"""
import datetime as dt

import brain_trace

KINDS = ('handover', 'question', 'answer', 'objection', 'pass', 'fail')
ROUNDS = 3
KEEP_DAYS = 30
# who checks -> who has to answer (the maker). Only these pairs may start a talk.
PAIRS = {('critic', 'writer'), ('why_us', 'writer'), ('checker', 'writer'), ('last_gate', 'writer'), ('ranker', 'niches'), ('truth', 'pdf'), ('layout_check', 'layout'),
         ('pictures_check', 'packer'), ('lister', 'title'), ('compliance', 'description'), ('buyer_parent', 'layout'), ('buyer_books', 'sheet'), ('buyer_phone', 'layout'), ('updater', 'pdf')}


def connect(db_path=None):
    conn = brain_trace.connect(db_path)
    conn.execute('CREATE TABLE IF NOT EXISTS brain_posts(id INTEGER PRIMARY KEY, ts TEXT, item TEXT, who TEXT, whom TEXT, kind TEXT, round INTEGER, text TEXT)')
    conn.execute('CREATE INDEX IF NOT EXISTS brain_posts_item ON brain_posts(item, who, whom)')
    return conn


def _safe(text):
    """Other people's words are quoted data: no private value, no order to an AI, one line."""
    import injection_guard
    import secret_guard
    text = ' '.join(secret_guard.scrub_text(str(text or '')).split())[:240]
    try:
        return '(text with an order in it was left out)' if injection_guard.scan_text(text) else text
    except Exception:
        return ''


def _talk(conn, item, who, whom):
    """(rounds so far, is it open?) of the newest talk of these two about this item."""
    rows = conn.execute('SELECT kind, round FROM brain_posts WHERE item=? AND ((who=? AND whom=?) OR (who=? AND whom=?)) ORDER BY id DESC LIMIT 1',
                        (str(item), who, whom, whom, who)).fetchall()
    return (rows[0][1], rows[0][0] in ('question', 'objection', 'answer')) if rows else (0, False)


def checked(who, whom, item, ok, text='', db_path=None, now=None):
    """The checker's word about the maker's work. No: an objection (at most ROUNDS, then the manager decides). Yes after a no: a pass.
    A first yes is not written down: there was nothing to talk about. Never raises. Returns the kind that was written, or ''."""
    if item is None or (who, whom) not in PAIRS:
        return ''
    try:
        conn = connect(db_path)
    except Exception:
        return ''
    try:
        with conn:
            number, is_open = _talk(conn, item, who, whom)
            if ok and not is_open:
                return ''
            stamp = brain_trace.stamp(now)
            put = lambda a, b, kind, n, words: conn.execute('INSERT INTO brain_posts(ts,item,who,whom,kind,round,text) VALUES(?,?,?,?,?,?,?)', (stamp, str(item), a, b, kind, n, _safe(words)))
            if ok:
                put(who, whom, 'pass', number, text or 'good now')
                return 'pass'
            if number >= ROUNDS and is_open:
                put(who, whom, 'fail', number, f'Manager: {ROUNDS} rounds without a yes, parked. Last reason: {text}')
                return 'fail'
            number = number + 1 if is_open else 1
            put(who, whom, 'objection', number, text or 'not good enough')
            return 'objection'
    except Exception as exc:
        print(f'board post skipped: {type(exc).__name__}', flush=True)
        return ''
    finally:
        conn.close()


def say(who, whom, item, kind, text, db_path=None, now=None):
    """A free message inside a talk: an answer, a question or a handover."""
    if kind not in KINDS:
        raise ValueError('unknown kind')
    conn = connect(db_path)
    try:
        with conn:
            number, _ = _talk(conn, item, whom, who)
            conn.execute('INSERT INTO brain_posts(ts,item,who,whom,kind,round,text) VALUES(?,?,?,?,?,?,?)', (brain_trace.stamp(now), str(item), who, whom, kind, max(1, number), _safe(text)))
    finally:
        conn.close()


def open_for(whom, item, db_path=None):
    """Objections the maker has not answered yet: [(from, text)], newest first, at most three."""
    rows = brain_trace._ask('SELECT who, kind, text FROM brain_posts WHERE item=? AND (whom=? OR who=?) ORDER BY id DESC LIMIT 12', (str(item), whom, whom), db_path)
    found, closed = [], set()
    for who, kind, text in rows:
        if kind in ('pass', 'fail'):
            closed.add(who)
        elif kind in ('objection', 'question') and who not in closed and who != whom:
            found.append((who, text)); closed.add(who)
    return found[:3]


def talk(item, db_path=None):
    return brain_trace._ask('SELECT ts, who, whom, kind, round, text FROM brain_posts WHERE item=? ORDER BY id', (str(item),), db_path)


def pairs(db_path=None, now=None, days=30):
    """{(checker, maker): talks} of the last days: who really talks."""
    since = brain_trace.stamp(brain_trace.utc(now) - dt.timedelta(days=days))
    return {(a, b): n for a, b, n in brain_trace._ask("SELECT who, whom, COUNT(DISTINCT item) FROM brain_posts WHERE kind='objection' AND ts>=? GROUP BY who, whom", (since,), db_path)}


def tidy(db_path=None, now=None):
    """Daily: talks nobody answered for a week are closed by the manager, old ones go."""
    now, conn = brain_trace.utc(now), connect(db_path)
    try:
        with conn:
            week = brain_trace.stamp(now - dt.timedelta(days=7))
            for item, who, whom, number in conn.execute("SELECT item, who, whom, round FROM brain_posts WHERE id IN (SELECT MAX(id) FROM brain_posts GROUP BY item, "
                                                        "CASE WHEN who<whom THEN who||whom ELSE whom||who END) AND kind IN ('objection','question') AND ts<?", (week,)).fetchall():
                conn.execute("INSERT INTO brain_posts(ts,item,who,whom,kind,round,text) VALUES(?,?,?,?,'fail',?,?)", (brain_trace.stamp(now), item, who, whom, number, 'Manager: no answer for a week, parked'))
            conn.execute('DELETE FROM brain_posts WHERE ts<?', (brain_trace.stamp(now - dt.timedelta(days=KEEP_DAYS)),))
    finally:
        conn.close()
    brain_trace.note('board', True, db_path=db_path, now=now)
