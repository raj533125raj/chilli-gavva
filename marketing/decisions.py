"""CXLF-2: the Captain's weekly channel decision (made on Sunday, used all next week).

  fewer   a channel whose cube worked in the last 14 days but brought 0 visits and 0 sales (only where
          visits are measurable — an unknown number is never treated as zero) -> about half its daily jobs
  more    the best channel of the last 14 days (most sales, then most visits) -> extra daily jobs, never above
          the cube card's max_limit (the free/API limit, for example Pinterest 5 a day)
  same    everything else
"""
import datetime as dt
import json

import gumroad_autolist as auto

WINDOW = 14


def schema(conn):
    conn.execute('CREATE TABLE IF NOT EXISTS marketing_decisions (week TEXT PRIMARY KEY, data TEXT NOT NULL)')


def decide(db_path=None, now=None):
    from marketing import analytics, captain, team
    day = dt.date.fromisoformat(captain.today(now))
    since = (day - dt.timedelta(days=WINDOW - 1)).isoformat()
    numbers = analytics.table(db_path, since, day.isoformat())
    active = {row['cube'] for row in team.jobs(None, db_path, since=since, until=day.isoformat(), state='done')}
    choice, best = {}, None
    for channel, cube in analytics.CUBE_OF.items():
        value = numbers.get(channel, {'visits': None, 'sales': 0})
        score = (value['sales'], value['visits'] or 0)
        if score > (0, 0) and (best is None or score > best[1]):
            best = (channel, score)
        if cube in active and value['visits'] == 0 and value['sales'] == 0:
            choice[cube] = 'fewer'
    if best:
        choice[analytics.CUBE_OF[best[0]]] = 'more'
    data = {'week': captain.week_key(now), 'choice': choice, 'best': best[0] if best else None,
            'numbers': {c: numbers[c] for c in analytics.CUBE_OF if c in numbers}}
    with auto.connect(db_path) as conn:
        schema(conn)
        conn.execute('INSERT OR REPLACE INTO marketing_decisions VALUES(?,?)', (data['week'], json.dumps(data, sort_keys=True)))
    return data


def current(db_path=None, now=None):
    """The decision in force: the newest one made for this week or earlier."""
    from marketing import captain
    import notification_hours
    local = notification_hours.local_now(captain._now(now)).date()
    monday = (local - dt.timedelta(days=local.weekday())).isoformat()
    with auto.connect(db_path) as conn:
        schema(conn)
        row = conn.execute('SELECT data FROM marketing_decisions WHERE week<=? ORDER BY week DESC LIMIT 1', (monday,)).fetchone()
    return json.loads(row[0]) if row else None


def adjusted_limit(cube_id, base, db_path=None, now=None):
    from marketing import team
    data = current(db_path, now)
    choice = (data or {}).get('choice', {}).get(cube_id)
    cap = team.load_card(cube_id).get('max_limit', base)
    if choice == 'fewer':
        return max(1, (base + 1) // 2)
    if choice == 'more':
        return min(cap, base + max(1, base // 2))
    return base


def best_line(db_path=None, now=None, data=None):
    """'Best channel: Pinterest (12 visits, 1 sale)' from the latest decision."""
    from marketing import analytics
    data = data or current(db_path, now)
    if not data or not data.get('best'):
        return 'Best channel: inka teliyadu (visits/sales levu)'
    value = data['numbers'][data['best']]
    sales = value['sales']
    visits = '' if value['visits'] is None else f"{value['visits']} visits, "
    return f"Best channel: {analytics.NAMES[data['best']]} ({visits}{sales} sale{'s' if sales != 1 else ''})"
