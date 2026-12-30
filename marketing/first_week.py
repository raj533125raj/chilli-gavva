"""CND-1: the first-week traffic plan for every LISTED pack, and ONE daily owner line.

For each listed pack the Marketing Captain keeps a 7-day plan (day 1 = the owner's local day of listing)
built only from free channels the owner has switched ON. Automatic steps are run by the normal Captain
cubes (site page, pins, channel post, short video, YouTube when ON). Manual steps are things only the owner
does by hand (post a community answer, upload pins when no Pinterest token, send a follower update): the
robot never posts to communities and never sends DMs.

    owner_line(...) -> "Ee roju: Reddit lo ee answer post cheyandi (/drafts community)"

At most ONE manual action per day, for the newest listing that has one; '' when there is nothing to do.
"""
from __future__ import annotations

import datetime as dt
import json

from marketing import team

DAYS = 7

# (day number, cube, step, manual): the order a new listing gets its free traffic.
TEMPLATE = (
    (1, 'site_seo', 'page', False),
    (1, 'telegram_channel', 'launch-post', False),
    (1, 'pinterest', 'pin-1', None),          # None: automatic with a Pinterest token, manual upload without
    (2, 'short_video', 'video', False),
    (2, 'pinterest', 'pin-2', None),
    (3, 'community_drafts', 'answer', True),
    (3, 'pinterest', 'pin-3', None),
    (4, 'site_seo', 'blog', False),
    (5, 'email_followers', 'update', True),
    (5, 'telegram_channel', 'sample-post', False),
    (6, 'short_video', 'youtube', False),
    (7, 'analytics', 'review', False),
)

MANUAL_TEXT = {
    'community_drafts': ('Reddit lo ee answer post cheyandi', '/drafts community'),
    'email_followers': ('Followers ki ee update pampandi', '/drafts email'),
    'pinterest': ('Pinterest lo ee pin upload cheyandi', '/pins {aid}'),
}


def _local_day(value):
    import gumroad_autolist
    return gumroad_autolist.local_day(value)


def _parse(stamp):
    try:
        moment = dt.datetime.fromisoformat(str(stamp).replace('Z', '+00:00'))
    except (TypeError, ValueError):
        return None
    return moment if moment.tzinfo else moment.replace(tzinfo=dt.timezone.utc)


def channel_on(cube_id, db_path=None, env=None, ctx=None):
    """True when the owner switched this free channel ON (and its account link exists where one is needed)."""
    if not team.is_on(cube_id, db_path):
        return False
    if cube_id == 'telegram_channel':
        import public_channel
        return bool(public_channel.username(db_path))
    return True


def plan(aid, listed_ts, db_path=None, env=None, ctx=None):
    """The 7-day plan rows for one listed pack: [{day_no, date, cube, step, manual}] (switched-ON channels only)."""
    import gumroad_samples
    import youtube_upload
    from marketing import channels
    start = _parse(listed_ts)
    if start is None:
        return []
    first = dt.date.fromisoformat(_local_day(start))
    pins_auto = channels.pinterest_ready(ctx or {}, env)
    rows = []
    for day_no, cube, step, manual in TEMPLATE:
        if not channel_on(cube, db_path, env, ctx):
            continue
        if step == 'sample-post' and not gumroad_samples.lead_link(int(aid), db_path):
            continue
        if step == 'youtube' and not youtube_upload.is_on(db_path):
            continue
        if manual is None:
            manual = not pins_auto
        rows.append({'aid': int(aid), 'day_no': day_no, 'date': (first + dt.timedelta(days=day_no - 1)).isoformat(),
                     'cube': cube, 'step': step, 'manual': bool(manual)})
    return rows


def plans(db_path=None, now=None, env=None, ctx=None):
    """{aid: plan rows} for every listed pack still inside its first week."""
    import tg_listed
    now = now or dt.datetime.now(dt.timezone.utc)
    today = dt.date.fromisoformat(_local_day(now))
    out = {}
    for item in tg_listed.all_listed(db_path):
        start = _parse(item.get('listed_ts'))
        if start is None or not 0 <= (today - dt.date.fromisoformat(_local_day(start))).days <= DAYS - 2 + max(row[0] for row in TEMPLATE):
            continue      # its week is over: the switches are not asked 12 times for every old product
        rows = plan(item['id'], item.get('listed_ts'), db_path, env, ctx)
        if rows and dt.date.fromisoformat(rows[0]['date']) <= today <= dt.date.fromisoformat(rows[0]['date']) + dt.timedelta(days=DAYS - 1):
            out[item['id']] = rows
    return out


def _done(row, db_path):
    if row['cube'] == 'community_drafts':
        return False      # the owner posts by hand; the robot cannot see it, so the line shows once on its day
    return team.ever_done(row['cube'], row['aid'], row['step'], db_path)


def owner_line(db_path=None, now=None, env=None, ctx=None):
    """ONE manual action for today (newest listing first), or ''."""
    now = now or dt.datetime.now(dt.timezone.utc)
    today = _local_day(now)
    found = []
    for aid, rows in plans(db_path, now, env, ctx).items():
        for row in rows:
            if row['date'] == today and row['manual'] and not _done(row, db_path):
                found.append(row)
    if not found:
        return ''
    found.sort(key=lambda r: (-r['aid'], r['day_no']))
    row = found[0]
    text, command = MANUAL_TEXT[row['cube']]
    return f"Ee roju: {text} ({command.format(aid=row['aid'])})"


def plan_text(aid, db_path=None, now=None, env=None, ctx=None):
    """Owner view of one pack's first week (for /team plan): 'Day 1: page, launch-post, pin-1 (you)'."""
    import tg_listed
    item = tg_listed.get_listed(int(aid), db_path)
    if not item:
        return ''
    rows = plan(aid, item.get('listed_ts'), db_path, env, ctx)
    lines = []
    for day_no in range(1, DAYS + 1):
        steps = [r['step'] + (' (meeru)' if r['manual'] else '') for r in rows if r['day_no'] == day_no]
        if steps:
            lines.append(f"Day {day_no}: " + ', '.join(steps))
    return '\n'.join(lines)


def save(db_path=None, now=None, env=None, ctx=None):
    """Store today's plans privately (for /team plan and the weekly review). Returns the number of packs."""
    current = plans(db_path, now, env, ctx)
    with team.connect(db_path) as conn:
        conn.execute('CREATE TABLE IF NOT EXISTS first_week_plans (aid INTEGER PRIMARY KEY, plan TEXT, ts TEXT)')
        for aid, rows in current.items():
            conn.execute('INSERT INTO first_week_plans VALUES(?,?,?) ON CONFLICT(aid) DO UPDATE SET plan=excluded.plan, '
                         'ts=excluded.ts', (aid, json.dumps(rows), (now or dt.datetime.now(dt.timezone.utc)).isoformat()))
    return len(current)
