"""CC-BIG-11 E-1: repeating owner reminders at most once a week each, never twice on the same day.

Reminders are card parts that ask the owner for the same setup again and again ("Traffic OFF: /channel @name ...",
"Pinterest lo ee pin upload cheyandi (/pins 110)", Gumroad profile steps, Optional setups). allow() says whether
one may be on the card being built; the week only starts when the card was really delivered (mark_delivered),
so a preview (/today) never uses up the week. A card rebuilt for the same send (same day, same kind) keeps it.
"""
import contextvars
import datetime as dt
import re

EVERY_DAYS = 7
STATE_KEY = 'card_reminders'
RENDERED = contextvars.ContextVar('card_reminders_rendered', default=None)

PATTERNS = (
    ('traffic', re.compile(r'^Traffic (?:OFF|\d+/\d+)')),
    ('pins', re.compile(r'Pinterest lo ee pin upload|\(/pins \d+\)')),
    ('gumroad_profile', re.compile(r'Gumroad (?:>|→) (?:Settings|mee Profile)|Gumroad profile:')),
    ('optional', re.compile(r'^Optional')),
)


def key_of(part):
    """The reminder key of one card part ('' = not a repeating reminder)."""
    text = str(part or '').strip()
    count = re.match(r'^Traffic (\d+)/(\d+) ON', text)
    if count:   # B11-H-1: a changed count is news (a new key); the same count waits a week
        return f'traffic_{count.group(1)}_{count.group(2)}'
    for key, rx in PATTERNS:
        if rx.search(text):
            return key
    return ''


def _day(now=None):
    import gumroad_autolist as auto
    return auto.local_day(now)


def allow(key, db_path=None, now=None, kind='evening'):
    import gumroad_autolist as auto
    seen = auto.get(STATE_KEY, {}, db_path) or {}
    last = seen.get(key) or {}
    today = _day(now)
    if last.get('day') == today:
        ok = last.get('kind') == kind          # never on the same day twice (morning AND evening)
    elif last.get('day'):
        try:
            ok = (dt.date.fromisoformat(today) - dt.date.fromisoformat(last['day'])).days >= EVERY_DAYS
        except ValueError:
            ok = True
    else:
        ok = True
    if ok:
        rendered = RENDERED.get()
        if rendered is not None:
            rendered.add((key, today, kind))
    return ok


def mark_delivered(rendered, db_path=None):
    import gumroad_autolist as auto
    if not rendered:
        return
    seen = auto.get(STATE_KEY, {}, db_path) or {}
    for key, day, kind in sorted(rendered):
        seen[key] = {'day': day, 'kind': kind}
    auto.put(STATE_KEY, seen, db_path)


def filter_parts(parts, db_path=None, now=None, kind='evening'):
    """Keep every part that is not a reminder, and a reminder only when allow() says so."""
    out = []
    for part in parts:
        key = key_of(part)
        if not key or allow(key, db_path, now, kind):
            out.append(part)
    return out
