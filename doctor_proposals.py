"""W6-J: when the same step fails twice the same way within 24 hours, the Doctor writes ONE /todo proposal
with 1-2 fix notes. Notes come from the local recipe book (doctor_recipes.pick, read only) and, when the
recipe book has nothing, the robot's runbook (docs/robot-fix-runbook.md, read only).

Nothing is applied here: no code, no config, no secret, no retry. The owner decides; 'todo done doctor N'
closes a proposal. This module never calls doctor_recipes.apply (that is the separate, existing safe path).
"""
import datetime as dt
import re
import sqlite3
from contextlib import closing
from pathlib import Path

RUNBOOK = Path(__file__).resolve().parent / 'docs' / 'robot-fix-runbook.md'
REPEATS = 2
WINDOW = dt.timedelta(hours=24)
MAX_NOTES = 2
MIN_RUNBOOK_SCORE = 4
STOP = frozenset('the and for with that this from into not are was were has have had but its your you our can will'.split())


def _words(text):
    return {w for w in re.findall(r'[a-z0-9_]+', str(text).lower()) if len(w) > 2 and w not in STOP}


def runbook_sections(path=RUNBOOK):
    """Level-2 runbook headings with their bodies; a missing or unreadable file gives none."""
    try:
        lines = Path(path).read_text(encoding='utf-8').splitlines()
    except OSError:
        return []
    out, title, body = [], None, []
    for line in lines:
        if line.startswith('## '):
            if title is not None:
                out.append({'title': title, 'body': '\n'.join(body)})
            title, body = line[3:].strip(), []
        elif title is not None:
            body.append(line)
    if title is not None:
        out.append({'title': title, 'body': '\n'.join(body)})
    return out


def runbook_titles(error_text, path=RUNBOOK, limit=MAX_NOTES):
    """Titles of runbook sections that share words with the error; a title match counts three times."""
    wanted = _words(error_text)
    scored = []
    for sec in runbook_sections(path):
        score = 3 * len(wanted & _words(sec['title'])) + len(wanted & _words(sec['body']))
        if score >= MIN_RUNBOOK_SCORE:
            scored.append((-score, sec['title']))
    return [title for _, title in sorted(scored)[:limit]]


def notes(facts, path=RUNBOOK):
    """1-2 fix-note titles: recipe-book picks first (read only), then runbook sections for the same error."""
    titles = []
    try:
        import doctor_recipes
        titles = [r['title'] for r in doctor_recipes.pick(dict(facts))]
    except Exception:
        titles = []
    error_text = f"{facts.get('error_class', '')} {facts.get('error_message', '')}"
    for title in runbook_titles(error_text, path):
        if len(titles) >= MAX_NOTES:
            break
        if title not in titles:
            titles.append(title)
    return titles[:MAX_NOTES]


def signature(step, error):
    first = next((line for line in str(error or '').splitlines() if line.strip()), '')
    return f"{str(step).strip().lower()[:60]}|{re.sub(r'[0-9]+', '#', first.strip().lower())[:160]}"


def _connect(db_path=None):
    import guardrails
    return closing(db_path if isinstance(db_path, sqlite3.Connection) else guardrails.connect(db_path))


def schema(conn):
    conn.execute('CREATE TABLE IF NOT EXISTS doctor_failures(signature TEXT PRIMARY KEY, step TEXT NOT NULL, '
                 'count INTEGER NOT NULL, first_ts TEXT NOT NULL, last_ts TEXT NOT NULL)')
    conn.execute('CREATE TABLE IF NOT EXISTS doctor_proposals(id INTEGER PRIMARY KEY AUTOINCREMENT, '
                 'signature TEXT UNIQUE NOT NULL, step TEXT NOT NULL, recipes TEXT NOT NULL, '
                 "status TEXT NOT NULL DEFAULT 'open', ts TEXT NOT NULL)")


def note_failure(facts, db_path=None, now=None):
    """Count one failure. The second identical failure within 24 hours opens ONE proposal per signature."""
    now = now or dt.datetime.now(dt.timezone.utc)
    stamp = now.isoformat(timespec='seconds')
    step = str(facts.get('step') or 'unknown step')
    sig = signature(step, f"{facts.get('error_class', '')} {facts.get('error_message', '')}")
    with _connect(db_path) as conn, conn:
        schema(conn)
        row = conn.execute('SELECT count, last_ts FROM doctor_failures WHERE signature=?', (sig,)).fetchone()
        recent = bool(row) and now - dt.datetime.fromisoformat(row[1]) <= WINDOW
        count = (row[0] + 1) if recent else 1
        conn.execute('INSERT INTO doctor_failures VALUES(?,?,?,?,?) ON CONFLICT(signature) DO UPDATE SET '
                     'count=excluded.count, first_ts=CASE WHEN ? THEN doctor_failures.first_ts ELSE excluded.first_ts END, '
                     'last_ts=excluded.last_ts',
                     (sig, step, count, stamp, stamp, recent))
        if count < REPEATS:
            return {'count': count, 'proposal_id': None}
        known = conn.execute('SELECT id FROM doctor_proposals WHERE signature=?', (sig,)).fetchone()
        if known:
            return {'count': count, 'proposal_id': known[0]}
        cur = conn.execute('INSERT INTO doctor_proposals(signature,step,recipes,status,ts) VALUES(?,?,?,?,?)',
                           (sig, step, '\n'.join(notes(facts)), 'open', stamp))
        return {'count': count, 'proposal_id': cur.lastrowid}


def open_rows(db_path=None):
    with _connect(db_path) as conn:
        schema(conn)
        rows = conn.execute("SELECT id, step, recipes FROM doctor_proposals WHERE status='open' ORDER BY id").fetchall()
    return [{'id': pid, 'step': step, 'recipes': [r for r in recipes.split('\n') if r]} for pid, step, recipes in rows]


def close(proposal_id, db_path=None):
    with _connect(db_path) as conn, conn:
        schema(conn)
        cur = conn.execute("UPDATE doctor_proposals SET status='done' WHERE id=? AND status='open'", (int(proposal_id),))
        return cur.rowcount == 1


def todo_text(row):
    recipes = ' / '.join(row['recipes']) if row['recipes'] else 'notes ledu'
    return f"fix notes: {recipes}"
