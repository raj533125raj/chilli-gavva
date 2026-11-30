"""CXLA-1: the marketing team as cubes — registry, owner on/off switches, daily limits and the job book.

Each cube lives in marketing/cubes/<id>/ with brief.md (what it does, in our own words) and card.json
(input card, output card, checklist, daily limit, the existing modules it wraps). The private job book
(table marketing_jobs) records every planned job and its real result, so the evening line and the
weekly plan count facts, never guesses.
"""
import datetime as dt
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
CUBES_DIR = HERE / 'cubes'
ORDER = ('captain', 'site_seo', 'pinterest', 'telegram_channel', 'short_video', 'free_sample_funnel',
         'community_drafts', 'email_followers', 'affiliate', 'analytics')
STATES = ('planned', 'done', 'skipped', 'failed')
CARD_KEYS = ('id', 'name', 'role', 'scope', 'daily_limit', 'unit', 'default_on', 'wraps', 'input_card',
             'output_card', 'checklist')
ALIASES = {'site': 'site_seo', 'seo': 'site_seo', 'pins': 'pinterest', 'pin': 'pinterest',
           'channel': 'telegram_channel', 'telegram': 'telegram_channel', 'video': 'short_video',
           'videos': 'short_video', 'shorts': 'short_video', 'sample': 'free_sample_funnel',
           'samples': 'free_sample_funnel', 'funnel': 'free_sample_funnel', 'community': 'community_drafts',
           'email': 'email_followers', 'emails': 'email_followers', 'followers': 'email_followers',
           'affiliates': 'affiliate', 'stats': 'analytics'}


def load_card(cube_id):
    """The checked card of one cube; raises ValueError on a broken or incomplete card."""
    if cube_id not in ORDER:
        raise ValueError('Unknown cube')
    folder = CUBES_DIR / cube_id
    card = json.loads((folder / 'card.json').read_text(encoding='utf-8'))
    missing = [key for key in CARD_KEYS if key not in card]
    if missing or card['id'] != cube_id:
        raise ValueError('Cube card incomplete: ' + cube_id)
    if not isinstance(card['daily_limit'], int) or not 1 <= card['daily_limit'] <= 20:
        raise ValueError('Cube daily limit out of range: ' + cube_id)
    card.setdefault('max_limit', card['daily_limit'])
    if not isinstance(card['max_limit'], int) or not card['daily_limit'] <= card['max_limit'] <= 20:
        raise ValueError('Cube max limit out of range: ' + cube_id)
    if card['scope'] not in ('product', 'global'):
        raise ValueError('Cube scope invalid: ' + cube_id)
    for key in ('input_card', 'output_card', 'checklist'):
        if not card[key] or not all(isinstance(item, str) and item.strip() for item in card[key]):
            raise ValueError('Cube card list empty: ' + cube_id + ' ' + key)
    brief = (folder / 'brief.md').read_text(encoding='utf-8')
    if len(brief.split()) < 40:
        raise ValueError('Cube brief too short: ' + cube_id)
    card['brief'] = brief
    return card


def cards():
    return [load_card(cube_id) for cube_id in ORDER]


def resolve(word):
    word = re.sub(r'[^a-z_]', '', str(word or '').lower().replace('-', '_'))
    word = ALIASES.get(word, word)
    return word if word in ORDER else None


def connect(db_path=None):
    import guardrails
    conn = guardrails.connect(db_path)
    conn.execute('CREATE TABLE IF NOT EXISTS marketing_switches (cube TEXT PRIMARY KEY, on_flag INTEGER NOT NULL, '
                 'ts TEXT NOT NULL)')
    conn.execute('CREATE TABLE IF NOT EXISTS marketing_jobs (day TEXT NOT NULL, cube TEXT NOT NULL, aid INTEGER NOT NULL, '
                 'job TEXT NOT NULL, state TEXT NOT NULL, detail TEXT NOT NULL DEFAULT \'\', ts TEXT NOT NULL, '
                 'PRIMARY KEY(day,cube,aid,job))')
    conn.execute('CREATE TABLE IF NOT EXISTS marketing_weekly (week TEXT PRIMARY KEY, plan TEXT NOT NULL, ts TEXT NOT NULL)')
    return conn


def _stamp(now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=dt.timezone.utc)
    return now.astimezone(dt.timezone.utc).isoformat(timespec='seconds')


def is_on(cube_id, db_path=None):
    card = load_card(cube_id)
    with connect(db_path) as conn:
        row = conn.execute('SELECT on_flag FROM marketing_switches WHERE cube=?', (cube_id,)).fetchone()
    return bool(row[0]) if row else bool(card['default_on'])


def set_on(cube_id, on, db_path=None, now=None):
    load_card(cube_id)
    with connect(db_path) as conn:
        conn.execute('INSERT OR REPLACE INTO marketing_switches VALUES(?,?,?)', (cube_id, int(bool(on)), _stamp(now)))
    return is_on(cube_id, db_path)


def limit(cube_id):
    return load_card(cube_id)['daily_limit']


def unit_text(cube_id, count):
    singular, plural = load_card(cube_id)['unit']
    return f'{count} {singular if count == 1 else plural}'


def add_job(day, cube_id, aid, job, db_path=None, now=None):
    """Plan one job; an existing job of the same day keeps its state. Returns True when it was new."""
    if cube_id not in ORDER or not re.fullmatch(r'[a-z0-9-]{1,40}', job):
        raise ValueError('Invalid marketing job')
    with connect(db_path) as conn:
        cur = conn.execute("INSERT OR IGNORE INTO marketing_jobs VALUES(?,?,?,?,'planned','',?)",
                           (day, cube_id, int(aid), job, _stamp(now)))
        return cur.rowcount == 1


def finish(day, cube_id, aid, job, state, detail='', db_path=None, now=None):
    if state not in STATES[1:]:
        raise ValueError('Invalid job state')
    import public_export
    detail = public_export.scrub_text(str(detail or ''))[:300]
    with connect(db_path) as conn:
        conn.execute('UPDATE marketing_jobs SET state=?,detail=?,ts=? WHERE day=? AND cube=? AND aid=? AND job=?',
                     (state, detail, _stamp(now), day, cube_id, int(aid), job))


def jobs(day=None, db_path=None, since=None, until=None, cube=None, aid=None, state=None):
    query, args = 'SELECT day,cube,aid,job,state,detail,ts FROM marketing_jobs WHERE 1=1', []
    for column, op, value in (('day', '=', day), ('day', '>=', since), ('day', '<=', until), ('cube', '=', cube),
                              ('aid', '=', aid), ('state', '=', state)):
        if value is not None:
            query += f' AND {column}{op}?'
            args.append(value)
    with connect(db_path) as conn:
        rows = conn.execute(query + ' ORDER BY day,rowid', args).fetchall()
    return [dict(zip(('day', 'cube', 'aid', 'job', 'state', 'detail', 'ts'), row)) for row in rows]


def ever_done(cube_id, aid, job, db_path=None):
    with connect(db_path) as conn:
        return conn.execute("SELECT 1 FROM marketing_jobs WHERE cube=? AND aid=? AND job=? AND state='done' LIMIT 1",
                            (cube_id, int(aid), job)).fetchone() is not None


def status_text(db_path=None, day=None):
    """Owner view: every cube, ON/OFF, its limit and today's done/planned count (<= 15 lines)."""
    lines = ['Marketing team (cubes):']
    today = {}
    if day:
        for row in jobs(day, db_path):
            done, planned = today.get(row['cube'], (0, 0))
            today[row['cube']] = (done + (row['state'] == 'done'), planned + 1)
    for card in cards():
        done, planned = today.get(card['id'], (0, 0))
        lines.append(f"{'ON ' if is_on(card['id'], db_path) else 'OFF'} {card['id']} — max {card['daily_limit']}/day"
                     + (f'; ee roju {done}/{planned}' if planned else ''))
    lines.append('Next: /team off <cube> leda /team on <cube>; /team plan')
    return '\n'.join(lines)
