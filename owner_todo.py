"""CC-BIG-11 F-1 / F-2: /todo — ONE list of everything waiting for the owner, most valuable first, max 5 shown.

Sources (all read-only here; every button runs an EXISTING guarded command):
  hidden products     public_store check      Yes 'Store lo chupinchu n'   No 'Hidden unlist n'
  file replacements   pack_upgrade (upgraded) Yes '/files N'               No 'Todo done upgrade N'
  new designs         design_review pending   Yes '/pics approve N'        No '/pics reject N'
  drafts              guardrails pending      Yes '/approve N'             No '/reject N'
  agent board         needs_owner threads     Yes '/approve N' or '/view N' No '/reject N' or 'Todo done board N'
  repair holds        repair_holds            Yes 'Malli try N'            No 'Todo done hold N'

F-2 owner 24 h rule: an item auto-decides after 24 h ONLY when today's auto-approve already decides it (drafts,
through auto_approve._plan / auto_decide_drafts, unchanged). Every other item says "meeru nokkakunda emi maaradu".
"""
import guardrails

MAX_SHOWN = 5


def _connect(db_path=None):
    conn = guardrails.connect(db_path)
    conn.execute('CREATE TABLE IF NOT EXISTS todo_done(kind TEXT, key TEXT, day TEXT, PRIMARY KEY(kind,key))')
    return conn


def _done(db_path=None):
    with _connect(db_path) as conn:
        return {(k, key) for k, key in conn.execute('SELECT kind,key FROM todo_done')}


def mark_done(kind, key, db_path=None, now=None):
    import gumroad_autolist as auto
    with _connect(db_path) as conn:
        conn.execute('INSERT OR REPLACE INTO todo_done(kind,key,day) VALUES(?,?,?)', (kind, str(key), auto.local_day(now)))


def _short(text, limit=45):
    text = ' '.join(str(text or '').split())
    return text if len(text) <= limit else text[:limit - 1].rsplit(' ', 1)[0] + '…'


def _item(kind, key, value, what, why, yes, yes_does, no, no_does, after='meeru nokkakunda emi maaradu'):
    return dict(kind=kind, key=str(key), value=value, what=what, why=why, yes=yes, yes_does=yes_does, no=no,
                no_does=no_does, after=after)


def _hidden(db_path):
    import gumroad_autolist as auto
    import public_store
    saved = auto.get(public_store.STATE_KEY, {}, db_path) or {}
    out = []
    for n, entry in enumerate((saved.get('hidden') or [])[:8], 1):
        out.append(_item('hidden', entry.get('id', n), 90, f"{_short(entry.get('name'))}: Store page lo kanipinchatledu",
                         'buyers chudaleru, kontaru', f'Store lo chupinchu {n}', 'Store lo chupistanu (official API)',
                         f'Hidden unlist {n}', 'unlist (/relist tho undo)'))
    return out


def _files(db_path):
    import pack_upgrade
    out = []
    try:
        with pack_upgrade.connect(db_path) as conn:
            rows = conn.execute("SELECT aid, kind, pages FROM pack_upgrades WHERE state='upgraded' ORDER BY aid").fetchall()
    except Exception:
        return out
    for aid, kind, pages in rows:
        title = pack_upgrade.UPGRADE_TITLES.get(kind, kind)
        out.append(_item('upgrade', aid, 80, f'Pack #{aid}: kotha page "{title}" ({pages} pages)',
                         'Gumroad lo paata zip undi', f'/files {aid}',
                         'kotha zip pampistanu; Gumroad → Products → Edit → Content lo file marchandi',
                         f'Todo done upgrade {aid}', 'list nunchi teesestanu (marchesaru / vaddu)'))
    return out


def _designs(db_path):
    import design_review
    out = []
    try:
        items = design_review.pending(db_path)
    except Exception:
        return out
    for item in items:
        aid = item['aid']
        out.append(_item('designs', aid, 70, f'Pack #{aid}: kotha cover + previews ready (/pics {aid} chudandi)',
                         'manchi photos tho ekkuva clicks', f'/pics approve {aid}',
                         'Gumroad lo photos matrame marustayi (link, price same)', f'/pics reject {aid}',
                         'emi maradu; ee designs malli adugadu'))
    return out


def _drafts(db_path, now):
    import auto_approve
    try:
        plan = {e['id']: e for e in auto_approve._plan(db_path, now)}
    except Exception:
        plan = {}
    out = []
    for item in guardrails.pending(db_path):
        entry = plan.get(item['id'], {})
        if not entry.get('product', True):
            continue   # proposals are not drafts; they stay in /list
        score = entry.get('score')
        action = entry.get('action')
        after = ('24h tarvata auto-approve (ee roju rules)' if entry.get('why') == 'ready' or action == 'approve'
                 else '24h tarvata auto-reject (ee roju rules)' if action == 'reject'
                 else '24h rule: ' + auto_approve.WHY_TEXT.get(entry.get('why', ''), 'meere decide cheyali')
                 .split('{')[0].strip(' (;'))
        out.append(_item('draft', item['id'], 50 + (score or 0) / 10,
                         f"Draft #{item['id']}: {_short(item.get('title'))}", 'approve ayithe Pack build avtundi',
                         f"/approve {item['id']}", 'Pack build start', f"/reject {item['id']}", 'Draft close',
                         after))
    return out


def _board(db_path):
    import agent_board
    out = []
    try:
        with agent_board.connect(db_path) as conn:
            rows = conn.execute("SELECT item, aid FROM agent_board_threads WHERE state='needs_owner' ORDER BY aid").fetchall()
    except Exception:
        return out
    for item, aid in rows:
        approval = guardrails.get_approval(aid, db_path) or {}
        if approval.get('status') == 'pending':
            yes, yes_does, no, no_does = f'/approve {aid}', 'Pack build start', f'/reject {aid}', 'Draft close'
        else:
            yes, yes_does, no, no_does = (f'/view {aid}', 'Pack details chupistanu', f'Todo done board {aid}',
                                          'board nunchi teesestanu')
        out.append(_item('board', aid, 40, f'Pack #{aid}: 3 repair rounds tarvata kuda quality pass kaaledu',
                         'robot inka fix cheyyaledu; mee choice kavali', yes, yes_does, no, no_does))
    return out


def _holds(db_path):
    import repair_holds
    out = []
    for h in repair_holds.held(db_path):
        out.append(_item('hold', h['aid'], 30, f"Pack #{h['aid']} repair hold: {_short(h['reason'], 50)}",
                         'ee Pack sell avvadu', f"Malli try {h['aid']}", 'okka repair round ippude',
                         f"Todo done hold {h['aid']}", 'list nunchi teesestanu (Pack hold lone untundi)'))
    return out


def items(db_path=None, now=None):
    """Everything waiting for the owner, most valuable first (all of it; /todo shows the first MAX_SHOWN)."""
    done = _done(db_path)
    found = []
    for source in (_hidden, _files, _designs, _board, _holds):
        try:
            found += source(db_path)
        except Exception:
            continue   # one broken source never hides the others
    try:
        found += _drafts(db_path, now)
    except Exception:
        pass
    board = {i['key'] for i in found if i['kind'] == 'board'}
    found = [i for i in found if (i['kind'], i['key']) not in done
             and not (i['kind'] == 'draft' and i['key'] in board)]   # one row per Pack: the board row wins
    return sorted(found, key=lambda i: -i['value'])


def reply(db_path=None, now=None):
    rows = items(db_path, now)
    if not rows:
        return {'text': 'Mee kosam emi waiting ledu ✅\nNext: /status'}
    shown = rows[:MAX_SHOWN]
    lines = [f"{n}. {i['what']} — {i['why']}. Yes: {i['yes_does']}; No: {i['no_does']}; {i['after']}."
             for n, i in enumerate(shown, 1)]
    more = f'; inka {len(rows) - len(shown)} tarvata' if len(rows) > len(shown) else ''
    lines.append(f'Next: Yes / No button nokkandi (mottham {len(rows)} waiting{more}).')
    keyboard = [[i['yes'], i['no']] for i in shown]
    return {'text': '\n'.join(lines), 'keyboard': keyboard}


def auto_decide(db_path=None, now=None):
    """F-2: the owner 24 h rule. Exactly today's auto-approve (drafts only); nothing else ever auto-decides."""
    import auto_approve
    return auto_approve.auto_decide_drafts(db_path, now)


def card_part(db_path=None, now=None):
    """'Mee kosam 4 waiting — /todo' for the evening card ('' when nothing waits)."""
    n = len(items(db_path, now))
    return f'Mee kosam {n} waiting — /todo' if n else ''
