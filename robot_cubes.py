"""Robot-only roster and reversible switches for executable departments/runners."""
import datetime as dt
import re


def roster(db_path=None):
    import cubes
    import workforce
    from marketing import team, runners
    agents = {a['name'] for a in workforce.AGENTS}
    rows = []
    for cube in cubes.load_registry():
        if cube.get('is_pack'):
            continue
        members = sorted(agents.intersection([cube.get('captain')] + cube.get('agents', []) + cube.get('sub_agents', [])))
        if members:
            rows.append(dict(id=cube['id'], members=members, backend='cube', default='on',
                             state=cubes.get_cube_state(cube['id'], db_path)))
    for name in team.ORDER:
        if name != 'captain' and name not in runners.RUNNERS:
            continue
        card = team.load_card(name)
        rows.append(dict(id=name, members=['marketing.captain' if name == 'captain' else
                         'marketing.runners.' + runners.RUNNERS[name]['run'].__name__],
                         backend='marketing', default='on' if card['default_on'] else 'off',
                         state='on' if team.is_on(name, db_path) else 'off'))
    rows.append(dict(id='instagram-team', members=['instagram_drafts.run', 'instagram_api.run'],
                     backend='cube', default='on', state=cubes.get_cube_state('instagram-team', db_path)))
    return rows


def pages(db_path=None):
    rows = roster(db_path)
    return ['\n'.join(['Cubes — code lo unna team:'] +
            [f"{r['id']} {r['state'].upper()} — {', '.join(r['members'])}" for r in rows[i:i+3]] +
            ['Next: /cube <name> off|on|undo']) for i in range(0, len(rows), 3)]


def change(name, action, actor, db_path=None):
    """One SQLite transaction writes the existing switch and its audit/undo record."""
    import cubes
    from marketing import team
    if action not in ('on', 'off', 'undo'):
        raise ValueError('On/off/undo matrame.')
    key = re.sub(r'\s+', '-', name.strip().lower())
    row = next((r for r in roster(db_path) if r['id'] == key), None)
    if row is None:
        raise ValueError('Aa Cube code lo ledu.\nNext: /cubes')
    with team.connect(db_path) as conn:
        cubes.ensure_tables(conn)
        conn.execute('CREATE TABLE IF NOT EXISTS robot_cube_audit ('
                     'id INTEGER PRIMARY KEY, cube TEXT NOT NULL, before_state TEXT NOT NULL, '
                     'after_state TEXT NOT NULL, actor TEXT NOT NULL, ts TEXT NOT NULL, '
                     'undo_of INTEGER, undone INTEGER NOT NULL DEFAULT 0)')
        conn.execute('BEGIN IMMEDIATE')
        if row['backend'] == 'marketing':
            old = conn.execute('SELECT on_flag FROM marketing_switches WHERE cube=?', (key,)).fetchone()
            before = ('on' if old[0] else 'off') if old else row['default']
        else:
            old = conn.execute('SELECT status FROM cube_state WHERE id=?', (key,)).fetchone()
            before = old[0] if old else row['default']
        undo_id = None
        if action == 'undo':
            last = conn.execute('SELECT id,before_state,after_state FROM robot_cube_audit '
                                'WHERE cube=? AND undo_of IS NULL AND undone=0 ORDER BY id DESC LIMIT 1', (key,)).fetchone()
            if not last or last[2] != before:
                raise ValueError('Ee Cube ki undo ready ledu.\nNext: /cubes')
            undo_id, action = last[0], last[1]
            conn.execute('UPDATE robot_cube_audit SET undone=1 WHERE id=?', (undo_id,))
        if before == action:
            return f'{key} already {action.upper()}.\nNext: /cubes'
        stamp = dt.datetime.now(dt.timezone.utc).isoformat()
        if row['backend'] == 'marketing':
            conn.execute('INSERT OR REPLACE INTO marketing_switches VALUES(?,?,?)', (key, int(action == 'on'), stamp))
        else:
            conn.execute('INSERT OR REPLACE INTO cube_state VALUES(?,?,?)', (key, action, stamp))
        conn.execute('INSERT INTO robot_cube_audit(cube,before_state,after_state,actor,ts,undo_of) '
                     'VALUES(?,?,?,?,?,?)', (key, before, action, str(actor), stamp, undo_id))
    return f'{key} {action.upper()} chesanu; log save ayyindi.\nNext: /cube {key} undo' if undo_id is None else f'{key} {action.upper()} ki undo ayyindi.\nNext: /cubes'
