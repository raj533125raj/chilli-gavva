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
import re

import guardrails

MAX_SHOWN = 5
# S1-I-1: rows where nothing waits for the owner, because an accepted rule already gives the safe answer: a pack on a
# repair hold is not sold (repair_holds), a finished board pack that failed 3 rounds stays unsold (agent_board), Doctor
# notes and the weekly outside check only tell something (their Yes and No did the same). They change nothing here;
# they are counted in ONE weekly line and listed by /todo robot.
ROBOT_KINDS = ('hold', 'doctor', 'outside')
BULK_KINDS = ('upgrade', 'store', 'follower')     # "Todo done <kind> all" only takes the rows off this list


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


def _item(kind, key, value, what, why, yes, yes_does, no, no_does, after='meeru nokkakunda emi maaradu',
          since='', auto=False):
    """since: ISO day/time the item started waiting ('' unknown); auto: today's rules decide it without the owner."""
    return dict(kind=kind, key=str(key), value=value, what=what, why=why, yes=yes, yes_does=yes_does, no=no,
                no_does=no_does, after=after, since=str(since or ''), auto=bool(auto))


def _hidden(db_path):
    import gumroad_autolist as auto
    import public_store
    saved = auto.get(public_store.STATE_KEY, {}, db_path) or {}
    out = []
    for n, entry in enumerate(saved.get('hidden') or [], 1):   # P2-C-1: all of them (was the first 8 only)
        if not _api_fixable(entry):
            continue     # W6-A-2: profile-layout rows are one /todo row in _profile, not one per product
        label = f" (#{entry['aid']})" if entry.get('aid') is not None else ''   # P2-D-1: same names stay apart
        row = _item('hidden', entry.get('id', n), 90, f"{_short(entry.get('name'))}{label}: Store page lo kanipinchatledu",
                    'buyers chudaleru, konaru', f'Store lo chupinchu {n}', 'Store lo chupistanu (official API)',
                    f'Hidden unlist {n}', 'unlist (/relist tho undo)', since=saved.get('day', ''))
        row['product'] = str(entry['aid']) if entry.get('aid') is not None else None
        out.append(row)
    return out


def _api_fixable(entry):
    """True when the official API can change the reason (unpublished or deleted). Profile-layout reasons are not."""
    reason = str(entry.get('reason') or '')
    return reason.startswith('unpublished') or reason.startswith('deleted')


def _profile(db_path):
    """W6-A-2: the official API cannot set Gumroad profile sections (docs/GUMROAD-PROFILE-SECTIONS.md), so ONE
    /todo row with the exact clicks while any live product is missing from the public page. Not one row per product."""
    import gumroad_autolist as auto
    import public_store
    saved = auto.get(public_store.STATE_KEY, {}, db_path) or {}
    hidden = [e for e in (saved.get('hidden') or []) if not _api_fixable(e)]
    if not hidden:
        return []
    clicks = public_store.profile_clicks(saved)   # P2-C-1: the exact clicks with every product name
    later = [e for e in hidden if e.get('reason') == public_store.LOAD_MORE]
    if len(later) == len(hidden):   # Q2-H-1: all of them ARE on the store page, after the 'Load more' button
        return [_item('profile', 'sections', 55, f"Store page: {len(later)} products 'Load more' button venaka "
                      f"(modata {saved.get('public', '?')} matrame kanipistayi)",
                      'buyers scroll cheyyakapothe chudaru; ' + _short(clicks, 900), 'Todo done profile sections',
                      'order marchesanu ani mark chestanu', '/hidden', 'list chustaru, emi maaradu',
                      since=saved.get('day', ''))]
    return [_item('profile', 'sections', 75, f"Gumroad profile: {len(hidden)} product Sections lo add cheyyali",
                  'buyers store lo chudaleru; ' + _short(clicks, 900), 'Todo done profile sections',
                  'Sections add ayyayi ani mark chestanu', '/hidden', 'reasons chustaru, list ippudu untundi',
                  since=saved.get('day', ''))]


def _outside(db_path):
    """W6-H-1: this week's outside-check changes as ONE /todo row (none when nothing changed)."""
    import weekly_outside
    changes = weekly_outside.todo_rows(db_path)
    if not changes:
        return []
    return [_item('outside', 'week', 45, f"Store outside check: {len(changes)} change(s)",
                  _short('; '.join(changes), 80), 'Todo done outside', 'Store lo chusanu',
                  'Todo done outside', 'list nunchi teesestanu')]


def _doctor(db_path):
    """W6-J-1: Doctor proposals (a step failed twice the same way); one /todo row each, owner decides."""
    import doctor_proposals
    return [_item('doctor', row['id'], 70, f"Doctor #{row['id']}: '{_short(row['step'], 30)}' 2x fail",
                  _short(doctor_proposals.todo_text(row), 150), f"Todo done notes {row['id']}",
                  'Code maarchaledu; notes chusanu', f"Todo done notes {row['id']}", 'list nunchi teesestanu')
            for row in doctor_proposals.open_rows(db_path)[:5]]


def _rd(db_path):
    """W6-K-1: this week's undecided R&D scout ideas (max 3) as /todo rows. Approve only adds to the lead's worklist."""
    import rd_scout
    return [_item('rd', row['id'], 60, f"R&D idea #{row['id']}: {_short(row['what'], 40)}",
                  _short(row['why'], 80), f"Todo yes rd {row['id']}", 'worklist lo pettanu; code maarchaledu',
                  f"Todo no rd {row['id']}", 'reject chesanu', 'meeru approve leda reject cheyandi')
            for row in rd_scout.proposals(db_path, 'proposed')[:3]]


def _hands(db_path):
    """P4-H-1: the Marketing Captain's right-hand proposal (left-hand dry run attached); owner yes/no."""
    from marketing import hands
    return [_item('hands', row['id'], 55, f"Marketing #{row['id']}: {row['cube']} {row['action'].upper()}",
                  _short(row['why'] + '; ' + hands.dry_text(row['dry_run']), 150), f"Todo yes hands {row['id']}",
                  'decision save chesanu; /team command meere pampandi', f"Todo no hands {row['id']}",
                  'reject chesanu', 'switch emi maaradu', since=row['ts'])
            for row in hands.open_rows(db_path)[:1]]


def _files(db_path):
    import pack_upgrade
    out = []
    try:
        with pack_upgrade.connect(db_path) as conn:
            rows = conn.execute("SELECT aid, kind, pages, day FROM pack_upgrades WHERE state='upgraded' ORDER BY aid").fetchall()
    except Exception:
        return out
    for aid, kind, pages, day in rows:
        title = pack_upgrade.UPGRADE_TITLES.get(kind, kind)
        out.append(_item('upgrade', aid, 80, f'Pack #{aid}: kotha page "{title}" ({pages} pages)',
                         'Gumroad lo paata zip undi', f'/files {aid}',
                         'kotha zip pampistanu; Gumroad → Products → Edit → Content lo file marchandi',
                         f'Todo done upgrade {aid}', 'list nunchi teesestanu (marchesaru / vaddu)', since=day))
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
                         'emi maradu; ee designs malli adugadu', since=item.get('created', '')))
    return out


def _drafts(db_path, now):
    import auto_approve
    try:
        plan = {e['id']: e for e in auto_approve._plan(db_path, now)}
        enabled = auto_approve.effective_settings(db_path).get('enabled', True)
    except Exception:
        plan, enabled = {}, False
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
        # B12-U4: a Draft today's 24 h rule decides by itself (approve / reject / it is still under 24 h, or the
        # AI checker is re-checking it) does not need the owner. Only OFF / paused / unknown time need a human.
        owner_needed = action not in ('approve', 'reject') and (
            entry.get('why') in ('off', 'paused', 'no_time', None) or not enabled)
        out.append(_item('draft', item['id'], 50 + (score or 0) / 10,
                         f"Draft #{item['id']}: {_short(item.get('title'))}", 'approve ayithe Pack build avtundi',
                         f"/approve {item['id']}", 'Pack build start', f"/reject {item['id']}", 'Draft close',
                         after, since=item.get('ts', ''), auto=not owner_needed))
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
        waiting = approval.get('status') == 'pending'
        if waiting:
            yes, yes_does, no, no_does = f'/approve {aid}', 'Pack build start', f'/reject {aid}', 'Draft close'
        else:
            yes, yes_does, no, no_does = (f'/view {aid}', 'Pack details chupistanu', f'Todo done board {aid}',
                                          'board nunchi teesestanu')
        out.append(_item('board', aid, 40, f'Pack #{aid}: 3 repair rounds tarvata kuda quality pass kaaledu',
                         'robot inka fix cheyyaledu; mee choice kavali', yes, yes_does, no, no_does))
        out[-1]['robot'] = not waiting     # S1-I-1: a decided pack just stays unsold
    return out


def _store(db_path):
    """B12-I: Gumroad page parts the official API cannot set: the exact clicks, one row per product + part."""
    import gumroad_autolist as auto
    import listing_repairs
    out, by_aid = [], {}
    with _connect(db_path) as conn:   # done marks from before Q2-F-1 (whole pack, by day)
        old_done = dict(conn.execute("SELECT key, day FROM todo_done WHERE kind='store'"))
    for item in auto.get(listing_repairs.STORE_TODO_KEY, [], db_path) or []:
        if item.get('done') or str(item.get('day', '')) <= str(old_done.get(str(item.get('aid')), '')):
            continue   # Q2-F-1: parts the owner already did never come back; a NEW part is a new row
        by_aid.setdefault(item.get('aid'), []).append(item)   # P2-D-1: one row per pack, parts merged
    for aid, parts in by_aid.items():
        off = [i for i in parts if i.get('what') == 'offshop']
        if off:   # S1-D: ONE question; the page parts of a product that may leave the shop are not asked
            out.append(_item('offshop', aid, 60, f"Pack #{aid}: shop nunchi teeseyyala? Page lo cheppinadi files lo ledu",
                             _short(off[0].get('click'), 200), f'Todo done store {aid}', 'Gumroad lo Unpublish chesaru',
                             f'Todo done store {aid}', 'alage untundi; malli adaganu', since=str(off[0].get('day', ''))))
            continue
        whats = ', '.join(dict.fromkeys(str(i.get('what', '')) for i in parts))
        click = ' | '.join(_short(i.get('click'), 120) for i in parts)
        out.append(_item('store', aid, 40, f"Pack #{aid} Gumroad page: {whats} meeru pettali",
                         click, f'/files {aid}', 'listing.txt pampistanu (copy cheyyadaniki)',
                         f'Todo done store {aid}', 'list nunchi teesestanu (pettesaru)',
                         since=min(str(i.get('day', '')) for i in parts)))
    return out


def _follower(db_path):
    """P2-F-1: a free sample went live -> the follower update DRAFT to copy (the robot never posts it)."""
    import gumroad_samples
    return [_item('follower', d['parent'], 35, f"Pack #{d['parent']}: free sample follower update draft",
                  _short(d.get('text'), 300), f"Todo done follower {d['parent']}",
                  'Gumroad → Emails → New post lo copy chesi pampesaru', f"Todo done follower {d['parent']}",
                  'vaddu; list nunchi teesestanu', since=d.get('day', ''))
            for d in gumroad_samples.follower_drafts(db_path)]


def _pins_rss(db_path):
    """P3-A-1: ONE row with the Pinterest RSS clicks after the website is LIVE (pinterest_rss.todo_rows)."""
    import pinterest_rss
    return pinterest_rss.todo_rows(db_path)


def _welcome(db_path):
    """Q4-D-1: ONE row while the buyer channel's pinned welcome post draft waits (Todo yes/no welcome)."""
    import channel_welcome
    return channel_welcome.todo_rows(db_path)


def _articles(db_path):
    """S1-F-1: ONE row for all ready website articles (site_articles.todo_rows)."""
    import site_articles
    return site_articles.todo_rows(db_path)


def _autofiles(db_path):
    """T1-H-3: ONE row, asked once: may the robot put the finished better files on the store? (file_upgrade.todo_rows)"""
    import file_upgrade
    return file_upgrade.todo_rows(db_path)


def _golive(db_path):
    """Lead push139: ONE row for everything that is ready but still OFF (golive.todo_rows)."""
    import golive
    return golive.todo_rows(db_path)


def _health(db_path):
    """Q2-A-1: store health of the live product pages, ONE row per problem type (store_health.todo_rows)."""
    import store_health
    return store_health.todo_rows(db_path)


def _dirs(db_path):
    """Q3-G-1: ONE row, the next free place to submit the live site / store (marketing.directories)."""
    from marketing import directories
    return directories.todo_rows(db_path)


def _holds(db_path):
    import repair_holds
    out = []
    for h in repair_holds.held(db_path):
        out.append(_item('hold', h['aid'], 30, f"Pack #{h['aid']} repair hold: {_short(h['reason'], 50)}",
                         'ee Pack sell avvadu', f"Malli try {h['aid']}", 'okka repair round ippude',
                         f"Todo done hold {h['aid']}", 'list nunchi teesestanu (Pack hold lone untundi)',
                         since=h.get('since', '')))
    return out


STALE_DAYS = 14
CHECK_STALE_DAYS = 3     # P2-D-1: a public store check older than this no longer says what is hidden today
PRODUCT_KINDS = ('upgrade', 'designs', 'board', 'hold', 'store', 'offshop')   # Drafts are not products yet


def _product(item):
    if 'product' in item:
        return item['product']
    return str(item['key']) if item['kind'] in PRODUCT_KINDS else None


def merged(rows):
    """P2-D-1: ONE row per product. Rows are most valuable first; a later row of the same pack joins the first as
    '(+ reason)'; its own buttons stay reachable in /todo all of that kind's command."""
    out, by = [], {}
    for item in rows:
        key = _product(item)
        if key is not None and key in by:
            by[key].setdefault('also', []).append(item['what'])
            continue
        item = dict(item)
        if key is not None:
            by[key] = item
        out.append(item)
    for item in out:
        if item.get('also'):
            also = [re.sub(r'^Pack #\d+\s*', '', a) for a in item.pop('also')]   # the pack is already named
            item['what'] += ' (+ ' + '; '.join(_short(a, 50) for a in also) + ')'
    return out
STORE_KINDS = ('upgrade', 'designs', 'store', 'offshop')     # only useful while the product is on the store
KIND_WORDS = {'hidden': 'hidden products', 'upgrade': 'file replacements', 'designs': 'new designs',
              'draft': 'Drafts', 'board': 'board choices', 'hold': 'repair holds', 'store': 'Gumroad page clicks',
              'profile': 'profile sections', 'outside': 'outside check', 'follower': 'follower updates',
              'pinsrss': 'Pinterest RSS', 'health': 'store health fixes', 'dirs': 'free places',
              'unclear': 'listing results', 'articles': 'website articles', 'offshop': 'shop questions',
              'autofiles': 'better files', 'golive': 'start card'}


def _age_days(since, now):
    import datetime as dt
    try:
        start = dt.datetime.fromisoformat(str(since)[:19])
    except ValueError:
        return None
    current = (now or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc).replace(tzinfo=None)
    return (current - start).total_seconds() / 86400


def _all(db_path=None, now=None):
    """Every candidate row with its bucket: 'owner' (needs a human), 'auto' (today's rules decide it),
    'stale' (older than 14 days or its product is not on the store) or 'done'."""
    done = _done(db_path)
    found = []
    for source in (_hidden, _unclear, _profile, _outside, _doctor, _rd, _hands, _files, _designs, _board, _holds, _store, _follower, _pins_rss, _health, _dirs, _welcome, _articles, _autofiles, _golive):
        try:
            found += source(db_path)
        except Exception:
            continue   # one broken source never hides the others
    try:
        found += _drafts(db_path, now)
    except Exception:
        pass
    if any(i['kind'] == 'golive' for i in found):      # that one yes already covers these rows
        import golive
        found = [i for i in found if i['kind'] not in golive.COVERS]
    ruled = {i['key'] for i in found if i['kind'] == 'draft' and i['auto']}
    for item in found:
        if item['kind'] == 'board' and item['key'] in ruled:
            item['auto'] = True      # S1-I-1: the owner's 24 h rule already decides this Draft
    board = {i['key'] for i in found if i['kind'] == 'board'}
    found = [i for i in found if not (i['kind'] == 'draft' and i['key'] in board)]   # one row per Pack: board wins
    try:
        import tg_listed
        listed = {str(aid) for aid in tg_listed.listed_ids(db_path)}
    except Exception:
        listed = None
    for item in found:
        age = _age_days(item['since'], now) if item['since'] else None
        if (item['kind'], item['key']) in done and item['kind'] not in ('store', 'offshop'):   # store rows hold only open parts
            item['bucket'] = 'done'
        elif item['auto']:
            item['bucket'] = 'auto'
        elif item['kind'] in ('hidden', 'profile') and age is not None and age > CHECK_STALE_DAYS:
            item['bucket'] = 'stale'   # P2-D-1: an old public check -> wait for today's check
        elif (age is not None and age > STALE_DAYS) or (
                item['kind'] in STORE_KINDS and listed is not None and item['key'] not in listed):
            item['bucket'] = 'stale'
        else:
            item['bucket'] = 'owner'
    return sorted(found, key=lambda i: -i['value'])


def _unclear(db_path):
    """R1-A-3: a listing result the official API could not settle (two matches / other title); only that Pack waits."""
    import gumroad_autolist as auto
    return [_item('unclear', aid, 85, f'Pack #{aid}: Gumroad lo result clear ga ledu',
                  'Gumroad Products lo ee Pack okkate unchandi, migilinavi delete cheyandi', f'Todo done unclear {aid}',
                  'Store lo sari chesaru ani mark chestanu', '/autolist status', 'emi maaradu', since=first)
            for aid, first in auto.owner_unclear(db_path)]


def _setup_owned(item, db_path=None):
    if item['kind'] in ('profile', 'pinsrss'):
        return True
    if item['kind'] == 'hidden':
        import gumroad_autolist as auto
        return auto.enabled(db_path) and guardrails.automation_allowed(db_path)
    return False


def _robots(item):
    return item['kind'] in ROBOT_KINDS or bool(item.get('robot'))


def items(db_path=None, now=None):
    """What really waits for the owner, most valuable first (no auto-decided, stale or done rows, and no row that an
    accepted rule already answers)."""
    return merged([i for i in _all(db_path, now) if i['bucket'] == 'owner'
                   and not _setup_owned(i, db_path) and not _robots(i)])


def robot_rows(db_path=None, now=None):
    """S1-I-1: the rows the robot keeps on the safe side by an accepted rule."""
    return [i for i in _all(db_path, now) if i['bucket'] == 'owner' and _robots(i)]


ROBOT_WORDS = (('hold', 'repair hold packs ammadu'), ('board', '3 rounds fail ayina packs ammadu'),
               ('doctor', 'Doctor notes save chesadu'), ('outside', 'shop check note save chesadu'))


def weekly_line(db_path=None, now=None):
    """ONE weekly line: what the robot decided by the rules the owner already accepted ('' when nothing)."""
    rows = robot_rows(db_path, now)
    counted = {kind: sum(1 for r in rows if r['kind'] == kind) for kind, _words in ROBOT_WORDS}
    parts = [f'{counted[kind]} {words}' for kind, words in ROBOT_WORDS if counted[kind]]
    return 'Robot rules tho chusukunnadi: ' + ', '.join(parts) + ' — /todo robot' if parts else ''


def reply_robot(db_path=None, now=None):
    """/todo robot: those rows, each with the one command that changes it."""
    rows = robot_rows(db_path, now)
    if not rows:
        return {'text': 'Robot daggara aagina rows levu ✅\nNext: /todo'}
    lines = [f"{n}. {i['what']} — marchali ante: {i['yes']}" for n, i in enumerate(rows[:ALL_MAX], 1)]
    if len(rows) > ALL_MAX:
        lines.append(f'... inka {len(rows) - ALL_MAX}')
    return {'text': '\n'.join(lines + ['Next: /todo'])}


def done_all(kind, db_path=None, now=None):
    """S1-I-1: take every shown row of one kind off the list (nothing on the store changes). Returns how many."""
    if kind not in BULK_KINDS:
        return 0
    rows = [i for i in _all(db_path, now) if i['bucket'] == 'owner' and i['kind'] == kind]
    for item in rows:
        if kind == 'store':
            import listing_repairs
            listing_repairs.close_store_items(int(item['key']), db_path, now)
        else:
            mark_done(kind, item['key'], db_path, now)
    return len(rows)


def counts(db_path=None, now=None):
    """B12-U4: what the waiting rows are, by kind and bucket: {'owner': {'draft': 3, ...}, 'auto': ..., 'stale': ...}."""
    out = {}
    for item in _all(db_path, now):
        if _setup_owned(item, db_path):
            continue  # X26-A-2: /setup owns these one-time steps
        bucket = out.setdefault(item['bucket'], {})
        bucket[item['kind']] = bucket.get(item['kind'], 0) + 1
    return out


def _grouped(rows):
    """One line per kind: its most valuable row plus how many more of the same kind wait."""
    first, more = {}, {}
    for item in rows:
        if item['kind'] in first:
            more[item['kind']] = more.get(item['kind'], 0) + 1
        else:
            first[item['kind']] = item
    return [(item, more.get(kind, 0)) for kind, item in first.items()]


def _line(n, item, extra=0):
    plus = f" (+{extra} inka {KIND_WORDS.get(item['kind'], item['kind'])})" if extra else ''
    no_does = item['no_does']
    if extra and item['kind'] in BULK_KINDS:
        no_does = f'{extra + 1} rows list nunchi teesestanu (chesesaru / vaddu)'
    return (f"{n}. {item['what']}{plus} — {item['why']}. Yes: {item['yes_does']}; No: {no_does}; "
            f"{item['after']}.")


def shown_and_rest(db_path=None, now=None):
    """(rows shown in /todo, how many more wait in /todo all)."""
    groups = _grouped(items(db_path, now))   # S1-I-1: one row per kind; its line says how many more of that kind
    return [item for item, _extra in groups[:MAX_SHOWN]], max(0, len(groups) - MAX_SHOWN)


def reply(db_path=None, now=None):
    rows = items(db_path, now)
    if not rows:
        return {'text': 'Mee kosam emi waiting ledu ✅\nNext: /status'}
    every = _grouped(rows)
    groups = every[:MAX_SHOWN]
    lines = [_line(n, item, extra) for n, (item, extra) in enumerate(groups, 1)]
    rest = len(every) - len(groups)
    tail = f' (inka {rest} /todo all)' if rest else ' (anni rows: /todo all)' if len(rows) > len(groups) else ''
    lines.append(f'Next: Yes / No button nokkandi — Mee kosam {len(groups)}{tail}.')
    keyboard = [[item['yes'], f"Todo done {item['kind']} all" if extra and item['kind'] in BULK_KINDS else item['no']]
                for item, extra in groups]
    return {'text': '\n'.join(lines), 'keyboard': keyboard}


ALL_MAX = 25


def reply_all(db_path=None, now=None):
    """/todo all: every row that waits for the owner, one line each (max 25), plus what the robot handles."""
    rows = items(db_path, now)
    found = counts(db_path, now)
    robot = sum(found.get('auto', {}).values())
    old = sum(found.get('stale', {}).values())
    if not rows:
        return {'text': 'Mee kosam emi waiting ledu ✅\nNext: /status'}
    lines = [f"{n}. {i['what']} — Yes: {i['yes']} / No: {i['no']}" for n, i in enumerate(rows[:ALL_MAX], 1)]
    if len(rows) > ALL_MAX:
        lines.append(f'... inka {len(rows) - ALL_MAX}')
    notes = ([f'{robot} Drafts robot ee roju rules tho decide chestundi'] if robot else []) + \
            ([f'{old} paatha items (14 rojulu+ / store lo leni product) chupinchaledu'] if old else [])
    kept = weekly_line(db_path, now)
    if kept:
        notes.append(kept)
    if notes:
        lines.append('; '.join(notes) + '.')
    lines.append('Next: /todo (top 5, buttons tho).')
    return {'text': '\n'.join(lines)}


def auto_decide(db_path=None, now=None):
    """F-2: the owner 24 h rule. Exactly today's auto-approve (drafts only); nothing else ever auto-decides."""
    import auto_approve
    return auto_approve.auto_decide_drafts(db_path, now)


def card_part(db_path=None, now=None):
    """'Mee kosam 5 (inka 12 /todo all)' for the evening card ('' when nothing waits)."""
    shown, rest = shown_and_rest(db_path, now)
    if not shown:
        return ''
    return f'Mee kosam {len(shown)} (inka {rest} /todo all)' if rest else f'Mee kosam {len(shown)} — /todo'
