"""CC-BIG-11 A-1: a card part whose text did not change for 3 days moves to /more only.

Every evening/morning card part that can repeat (Repair hold, Shop check, reminders) goes through show():
  day 1..3 with the same text -> shown on the card;
  day 4+ with the same text   -> hidden from the card, listed in /more ("Maaraledu (3+ rojulu)").
A new text (a count changed, a different product) starts again at day 1. Calling show() many times on the same
day (preview, /today) counts that day once.
"""
import datetime as dt

import guardrails

MAX_DAYS = 3


def connect(db_path=None):
    conn = guardrails.connect(db_path)
    conn.execute('CREATE TABLE IF NOT EXISTS card_quiet(key TEXT PRIMARY KEY, text TEXT, first_day TEXT, '
                 'last_day TEXT, days INTEGER NOT NULL DEFAULT 1)')
    return conn


def _day(now=None):
    import notification_hours
    return notification_hours.local_now(now).date().isoformat()


def show(key, text, db_path=None, now=None, max_days=MAX_DAYS):
    """Return text when it may be on today's card, '' when the same text was already shown on max_days days."""
    text = str(text or '')
    today = _day(now)
    with connect(db_path) as conn:
        if not text:
            conn.execute('DELETE FROM card_quiet WHERE key=?', (key,))
            return ''
        row = conn.execute('SELECT text,last_day,days FROM card_quiet WHERE key=?', (key,)).fetchone()
        if row is None or row[0] != text:
            conn.execute('INSERT OR REPLACE INTO card_quiet(key,text,first_day,last_day,days) VALUES(?,?,?,?,1)',
                         (key, text, today, today))
            return text
        days = int(row[2])
        if row[1] != today:
            days += 1
            conn.execute('UPDATE card_quiet SET last_day=?, days=? WHERE key=?', (today, days, key))
    return text if days <= max_days else ''


def quiet_lines(db_path=None, now=None, max_days=MAX_DAYS):
    """Lines hidden from today's card because they did not change (for /more)."""
    today = _day(now)
    with connect(db_path) as conn:
        rows = conn.execute('SELECT text,first_day FROM card_quiet WHERE last_day=? AND days>? ORDER BY key',
                            (today, max_days)).fetchall()
    out = []
    for text, first in rows:
        try:
            age = (dt.date.fromisoformat(today) - dt.date.fromisoformat(first)).days + 1
        except ValueError:
            age = max_days + 1
        out.append(f'{text} ({age} rojulu nunchi ade)')
    return out


def more_text(db_path=None, now=None):
    lines = quiet_lines(db_path, now)
    return ('Maaraledu (card nunchi teesesanu):\n' + '\n'.join('- ' + line for line in lines)) if lines else ''
