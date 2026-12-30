"""V5-E-2: the evening card while the card of the day is ON: only news. A part that needs nothing from the owner appears when it is new or
changed; what he has to do is in the morning card, so it is not said again. Nothing is lost: the rest is behind /more."""
import re

import gumroad_autolist as auto

KEY = 'evening_seen'                    # the parts of the last evening cards {part: day}
ALWAYS = ('Sales ', 'Ready to list', 'Listed ')      # he looks for these every evening
TASKS = re.compile(r'^(?:Setup \d|Mee pani\b|Traffic \d/\d ON|Owner choice|Partners?: .*/partners|Pinterest: .*/pinterest)|\(schedule chesaka', re.I)
EMPTY = re.compile(r'^(?:Drafts 0 waiting|Packs 0 build ayyayi|Council pass unknown|.*data ledu)$', re.I)
UPDATES = re.compile(r'^(?:\w+ (?:updates|rejections)|Trends) \d+$')


def seen(db_path=None):
    row = auto.get(KEY, {}, db_path)
    return row if isinstance(row, dict) else {}


def split(lines, db_path=None, now=None):
    """(the lines of the card, the parts that go to /more)."""
    old, today = seen(db_path), auto.local_day(now)
    out, more = [lines[0]], []
    for line in lines[1:]:
        kept = []
        for part in [p.strip() for p in line.split('; ') if p.strip()]:
            told_before = old.get(part, today) != today
            if part.startswith(ALWAYS) or not (TASKS.search(part) or EMPTY.match(part) or UPDATES.match(part) or told_before):
                kept.append(part)
            else:
                more.append(part)
        if kept:
            out.append('; '.join(kept))
    return out, more


def remember(text, db_path=None, now=None):
    """After the card went out: tonight's parts are known now (kept for two weeks)."""
    import datetime as dt
    day = auto.local_day(now)
    limit = (dt.date.fromisoformat(day) - dt.timedelta(days=14)).isoformat()
    rows = {k: v for k, v in seen(db_path).items() if v >= limit}
    for line in str(text).split('\n')[1:]:
        if not line.startswith('Next:'):
            for part in line.split('; '):
                if part.strip():
                    rows.setdefault(part.strip(), day)
    auto.put(KEY, rows, db_path)


LAST, SILENCE = 'evening_body', 2                      # the body of the last evening card; at most two evenings without one


def _body(text):
    return '\n'.join(line for line in str(text).split('\n')[1:] if not line.startswith('Next:'))


def nothing_new(text, db_path=None, now=None):
    """Y3-J-1: the same card as the last one is no news. After two silent evenings it comes anyway, and always on Sunday: he sees that the robot lives."""
    import datetime as dt
    day = dt.date.fromisoformat(auto.local_day(now))
    last = auto.get(LAST, {}, db_path) or {}
    try:
        age = (day - dt.date.fromisoformat(last.get('day', ''))).days
    except ValueError:
        return False
    return day.weekday() != 6 and 0 < age <= SILENCE and last.get('body') == _body(text)


def told(text, db_path=None, now=None):
    auto.put(LAST, {'day': auto.local_day(now), 'body': _body(text)}, db_path)


def next_line(db_path=None, now=None):
    """What is still open today, or that he is done."""
    import today_card
    rows = today_card.plan(db_path, now)
    if not rows:
        return 'Next: emi cheyakkarledu; repu podduna kotha card vastundi.'
    return f"Next: /today — {len(rows)} {'pani' if len(rows) == 1 else 'panulu'} migilindi (repu ayina parledu)."
