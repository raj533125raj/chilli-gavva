"""away_mode.py - the owner is away: the robot goes on by itself, and he hears only what cannot wait.

Away begins with /away 14, or by itself after five days without any sign of him (no message, no button). While he is away no card is sent and
every other message waits, except a sale, a stop of the whole robot and a buyer who waits. When he is back he gets ONE card: what happened,
and at most three things for him. Nothing is approved, listed or changed by this file; the normal parts of the robot keep their own rules.
"""
import datetime as dt
import json
import re

KEY, SEEN = 'away_mode', 'owner_seen'
SILENT_DAYS, MOST = 5, 90
NOW_OR_NEVER = re.compile(r'^(?:🎉\s*)?(?:kotha\s+)?sale\b|^modati sale|\bbuyer\b.*(?:wait|adugutunn|message|reply|refund)|^client\b|robot \d+ gantalu aagindi|save aagindi|save malli ok|'
                          r'robot (?:motham )?aagipoyindi|key .*(?:expire|time ayipo)|token .*(?:expire|maarindi)', re.I)


def _utc(now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    return (now if now.tzinfo else now.replace(tzinfo=dt.timezone.utc)).astimezone(dt.timezone.utc)


def _day(now=None):
    import notification_hours
    return notification_hours.local_now(now).date()


def _load(key, db_path):
    import telegram_inbox as inbox
    try:
        saved = json.loads(inbox.get_state(key, '', db_path) or '{}')
    except (ValueError, TypeError):
        saved = {}
    return saved if isinstance(saved, dict) else {}


def _save(key, value, db_path):
    import telegram_inbox as inbox
    inbox.set_state(key, json.dumps(value) if value else '', db_path)


def start(days, db_path=None, now=None, by_itself=False):
    """Away from today; days counts today. Returns the last day away (or None when it has no end)."""
    until = None if by_itself else (_day(now) + dt.timedelta(days=max(1, min(MOST, int(days))) - 1)).isoformat()
    _save(KEY, {'since': _utc(now).isoformat(timespec='seconds'), 'until': until, 'self': bool(by_itself)}, db_path)
    return until


def stop(db_path=None):
    _save(KEY, None, db_path)


def state(db_path=None):
    return _load(KEY, db_path)


def last_sign(db_path=None):
    try:
        return dt.datetime.fromisoformat(_load(SEEN, db_path)['at'])
    except (KeyError, ValueError, TypeError):
        return None


def is_away(db_path=None, now=None):
    """True while cards are held back (also on the evening of the last day)."""
    row = state(db_path)
    return bool(row) and (row.get('until') is None or _day(now).isoformat() <= str(row['until']))


def seen(db_path=None, now=None):
    """He wrote or pressed something. Ends an away that began by itself and returns its card ('' = nothing to tell).
    An away he announced goes on: he may ask something from the road."""
    row = state(db_path)
    _save(SEEN, {'at': _utc(now).isoformat(timespec='seconds')}, db_path)
    if not row or not row.get('self'):
        return ''
    text = card(db_path, now)
    stop(db_path)
    return text


def watch(db_path=None, now=None):
    """Once per robot run: five silent days begin an away; returns the one message about it ('' = nothing new). The first run only starts the clock."""
    if state(db_path):
        return ''
    sign = last_sign(db_path)
    if sign is None:
        _save(SEEN, {'at': _utc(now).isoformat(timespec='seconds')}, db_path)
        return ''
    if _utc(now) - _utc(sign) < dt.timedelta(days=SILENT_DAYS):
        return ''
    start(0, db_path, now, by_itself=True)
    return (f'{SILENT_DAYS} rojulu ga meeru kanipinchaledu; parledu, anni nene chusukuntanu.\nRoju messages aaputunnanu. Sale vasthe matrame cheptanu.\n'
            'Next: emi cheyakkarledu; vachaka "hi" ani rayandi')


def holds(text, kind=None, db_path=None, now=None):
    """True when this automatic message must wait because he is away."""
    return is_away(db_path, now) and (kind in ('morning', 'evening') or not NOW_OR_NEVER.search(str(text or '').strip()))


# ---- questions that nobody answers ------------------------------------------------------------------------------------------------
IDEAS = {'niche_proposal': 'a new topic', 'trend_proposal': 'a trend', 'tool_draft': 'a tool', 'media_task': 'a photo or voice task', 'code_patch': 'a change of the code'}
ONLY_HE = {   # these stay open however long he is away; why
    'channel_post': 'it speaks in public under his name', 'site_article': 'it is published on his website', 'aftersale_draft': 'it is a letter to a real buyer',
    'selltest_landing': 'it publishes a page with his shop link'}
IDEA_HOURS, IDEA_REASON = 72, 'archived — owner ki time ledu'


def settle(db_path=None, now=None):
    """While he is away an unanswered IDEA is put away after three days, as the robot does with scout ideas: nothing is built, published or
    applied by it, and the row stays readable. Drafts have their own 24-hour rule; ONLY_HE is never touched. Returns the numbers."""
    if not is_away(db_path, now):
        return []
    import guardrails
    stamp, out = _utc(now), []
    with guardrails.connect(db_path) as conn:
        marks = ','.join('?' * len(IDEAS))
        for aid, ts in conn.execute(f"SELECT id,ts FROM approvals WHERE status='pending' AND kind IN ({marks})", tuple(IDEAS)).fetchall():
            try:
                old = stamp - _utc(dt.datetime.fromisoformat(str(ts).replace('Z', '+00:00')))
            except ValueError:
                continue
            if old >= dt.timedelta(hours=IDEA_HOURS) and conn.execute(
                    "UPDATE approvals SET status='archived',reason=?,decided_ts=? WHERE id=? AND status='pending'", (IDEA_REASON, stamp.replace(tzinfo=None).isoformat(), aid)).rowcount:
                out.append(aid)
    return out


# ---- the card of his return --------------------------------------------------------------------------------------------------------
def _one(conn, sql, *args):
    import sqlite3
    try:
        return conn.execute(sql, args).fetchone()[0] or 0
    except sqlite3.OperationalError:                     # a part that never ran has no table
        return 0


def facts(db_path=None, now=None):
    import guardrails
    since = str(state(db_path).get('since') or _utc(now).isoformat())
    day = _day(dt.datetime.fromisoformat(since)).isoformat()
    naive = _utc(dt.datetime.fromisoformat(since)).replace(tzinfo=None).isoformat()
    with guardrails.connect(db_path) as conn:
        return {'days': (_day(now) - dt.date.fromisoformat(day)).days, 'listed': _one(conn, 'SELECT COUNT(*) FROM gumroad_success WHERE day>=?', day),
                'sales': sum(count for when, _p, count in __import__('phone_story').sales(db_path) if when >= day),
                'yes': _one(conn, "SELECT COUNT(*) FROM approvals WHERE kind='public_draft' AND status='approved' AND decided_ts>=?", naive),
                'no': _one(conn, "SELECT COUNT(*) FROM approvals WHERE kind='public_draft' AND status='rejected' AND decided_ts>=?", naive),
                'stops': _one(conn, 'SELECT COUNT(*) FROM message_incidents WHERE opened>=?', naive)}


def things(db_path=None, now=None, products_dir=None, most=3):
    """At most three things only he can do, best first."""
    try:
        import today_card
        return [row['words'] for row in today_card.open_tasks(db_path, now, products_dir)][:most]
    except Exception as exc:
        print(f'away things skipped: {type(exc).__name__}', flush=True)
        return []


def card(db_path=None, now=None, products_dir=None):
    f, mine = facts(db_path, now), things(db_path, now, products_dir)
    lines = [f"Welcome 🙏 {f['days']} rojulu anni nene chusukunnanu.", f"Shop lo kotha products {f['listed']}, sales {f['sales']}" + (' 🎉' if f['sales'] else '') + '.']
    more = [f"Drafts {f['yes'] + f['no']} nene decide chesanu (ok {f['yes']}, vaddu {f['no']})"] if f['yes'] + f['no'] else []
    more += [f"robot {f['stops']} sari aagi malli lechindi"] if f['stops'] else []
    if more:
        lines.append('; '.join(more) + '.')
    lines.append('Mee kosam ' + str(len(mine)) + ': ' + ' · '.join(f'{n}) {words[:44].rstrip()}' for n, words in enumerate(mine, 1)) if mine else 'Mee kosam emi aagaledu ✅')
    return '\n'.join(lines + ['Next: ' + ('/today' if mine else 'emi cheyakkarledu; /sales chudochu')])


def morning(db_path=None, now=None):
    """For the daily card: None = he is here; '' = away, send nothing; a text = the announced days are over, send this instead."""
    row = state(db_path)
    if not row:
        return None
    return '' if is_away(db_path, now) else card(db_path, now)
