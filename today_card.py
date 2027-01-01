"""V5-B: ONE card a day. At most 3 tasks, together at most 10 minutes, best for the first sale first (tasks: today_tasks.py).

morning_text / run     the message with one button "Start" (sent in place of the old morning card, OFF until the owner says yes once)
start / press          one step after the other; the place is kept, tomorrow it goes on exactly there
learning               put off once = 1 day of rest, twice = 2 days, three times = every two weeks; a repeating task he always does comes
                       more often; "never" is kept until he takes it back; no answer to the card = it comes less often, never more
evening_line           Sunday only: what his minutes brought (path I)
"""
import datetime as dt

import gumroad_autolist as auto
import today_tasks

KEY = 'today_card'
MOST, BUDGET = 3, today_tasks.MAX_MINUTES
START, DONE, BACK, ALL = '▶️ Start', '✅ Ayyindi', '↩️ Venakki', '📄 Anni steps okkesari'
LATER, NEVER, HELP, MORE = '⏰ Tarvata', '🚫 Eppudu adagoddu', '❓ Page vere ga undi', '▶️ Inkoti'
YES, NO = '✅ Avunu, roju pampu', '✋ Ippudu kaadu'
REST = {1: 1, 2: 2}                      # times put off -> days of rest; from the third time on 14 days
LONG_REST, CHECK_REST = 14, 2


# ---- state ----------------------------------------------------------------------------------------------------------
def state(db_path=None):
    row = auto.get(KEY, {}, db_path)
    return row if isinstance(row, dict) else {}


def save(db_path, **fields):
    row = dict(state(db_path), **fields)
    row['log'] = (row.get('log') or [])[-400:]
    auto.put(KEY, row, db_path)
    return row


def memory(key, db_path=None):
    """{'later','rest','last','count','step','never','told'} of one task."""
    return dict((state(db_path).get('tasks') or {}).get(key) or {})


def remember(key, db_path=None, **fields):
    rows = dict(state(db_path).get('tasks') or {})
    rows[key] = dict(rows.get(key) or {}, **fields)
    save(db_path, tasks=rows)


def is_on(db_path=None):
    return state(db_path).get('on') is True


def set_on(on, db_path=None):
    save(db_path, on=bool(on), asked=state(db_path).get('asked') or 'owner', silent=0)


def never(db_path=None):
    return {k for k, row in (state(db_path).get('tasks') or {}).items() if row.get('never')}


def allow(key, db_path=None):
    """Take "never" back."""
    remember(key, db_path, never=False, later=0, rest='')


def _date(now):
    return dt.date.fromisoformat(auto.local_day(now))


def _plus(now, days):
    return (_date(now) + dt.timedelta(days=days)).isoformat()


# ---- which tasks ----------------------------------------------------------------------------------------------------
def position(row, db_path=None):
    """The step that is open now (a flow like Pinterest always starts at its first open step)."""
    place = memory(row['key'], db_path)
    n = int(place.get('step') or 0) if place.get('words', row['words']) == row['words'] else 0
    return min(n, max(0, len(row['steps']) - 1))


def part(row, db_path=None, budget=BUDGET):
    """(first step, end) of what fits into one sitting: always at least one step."""
    first = position(row, db_path)
    end, minutes = first, 0
    while end < len(row['steps']) and (end == first or minutes + row['steps'][end]['minutes'] <= budget):
        minutes += row['steps'][end]['minutes']
        end += 1
    return first, end, max(1, minutes)


def pause_after(row, db_path=None):
    """Days until a repeating task comes again: one day sooner for a task he likes (three times done, never put off since)."""
    mem = memory(row['key'], db_path)
    return max(1, row['every'] - (1 if int(mem.get('count') or 0) >= 3 and not mem.get('later') else 0))


def open_tasks(db_path=None, now=None, products_dir=None, rows=None, resting=False):
    """Tasks the owner can really do now, best first. resting=True: also the ones he put off."""
    today, out = _date(now).isoformat(), []
    for row in today_tasks.collect(db_path, now, products_dir) if rows is None else rows:
        mem = memory(row['key'], db_path)
        if row['done'] or mem.get('never') or (mem.get('rest') or '') > today and not resting:
            continue
        if mem.get('told') and not row['every'] and row['key'].split(':')[0] not in ('todo', 'setup', 'order', 'keep', 'pinterest'):
            continue                                                       # done once and nothing in the store can prove it
        liked = .3 if row['every'] and int(mem.get('count') or 0) >= 3 and not mem.get('later') else 0
        started = .4 if int(mem.get('step') or 0) else 0                   # finish what is begun
        turns = 0 if row['key'].split(':')[0] == 'order' else int(mem.get('seen') or 0) // 3      # on three cards, never opened: others first
        out.append((turns, -(row['value'] + liked + started - .3 * min(3, int(mem.get('later') or 0))), len(out), row))
    return [row for _t, _v, _n, row in sorted(out, key=lambda t: t[:3])]


def choose(rows, db_path=None, budget=BUDGET, most=MOST):
    """The best tasks that fit together: at most one of a group."""
    picked, groups, left = [], set(), budget
    for row in rows:
        minutes = part(row, db_path)[2]
        if len(picked) < most and row['group'] not in groups and minutes <= left:
            picked.append(row)
            groups.add(row['group'])
            left -= minutes
    return picked


def plan(db_path=None, now=None, products_dir=None, fresh=False):
    """Today's tasks that are still open. Chosen once a day; a task that is done or gone falls out."""
    day, st = _date(now).isoformat(), state(db_path)
    rows = open_tasks(db_path, now, products_dir)
    saved = st.get('plan') or {}
    if fresh or saved.get('day') != day:
        picked = choose(rows, db_path)
        save(db_path, plan={'day': day, 'keys': [r['key'] for r in picked]})
        return picked
    by = {r['key']: r for r in rows}
    return [by[k] for k in saved.get('keys') or [] if k in by]


def minutes_of(rows, db_path=None):
    return sum(part(r, db_path)[2] for r in rows)


# ---- the morning message --------------------------------------------------------------------------------------------
def morning_text(rows, db_path=None, now=None):
    title = f"Ee roju {len(rows)} {'pani' if len(rows) == 1 else 'panulu'}, daadapu {minutes_of(rows, db_path)} nimishalu:"
    lines = []
    for n, row in enumerate(rows, 1):
        first = position(row, db_path)
        lines.append(f"{n}. {row['words']} ({part(row, db_path)[2]} min{', ninna aapina daggara nunchi' if first else ''})")
    return '\n'.join([title] + lines + [f'Next: "{START}" nokkandi; okko step ne chepta.'])


ASK = ('Roju podduna okka card pampana? Eppudu 3 panulu lopu, 10 nimishalu lopu.\nPrathi pani okko step ga chepta; aapina daggare repu modalavutundi.\n'
       'Paatha morning card badulu ide vastundi.\nNext: okkati nokkandi.')


def gap(db_path=None):
    """Days between two cards: he does not answer -> fewer cards, never more."""
    silent = int(state(db_path).get('silent') or 0)
    return 1 if silent < 3 else 3 if silent < 7 else 7


def due(db_path=None, now=None):
    last = state(db_path).get('sent') or ''
    return not last or (_date(now) - dt.date.fromisoformat(last)).days >= gap(db_path)


def _sender(db_path=None):
    """send(text, keyboard) to the owner's own chat, or None (tests, no Telegram)."""
    import guardrails
    if guardrails._TEST_DATABASE is not None:
        return None
    import notify
    import telegram_inbox as inbox
    ok, token, owner = notify._telegram_configured()
    return (lambda text, keyboard=None: inbox.send_text(token, owner, text, keyboard=keyboard)) if ok else None


def message(db_path=None, now=None, products_dir=None):
    """(kind, text, keyboard) for this morning: 'ask' once, 'card', or ('', '', None) when he is not needed."""
    st = state(db_path)
    if not is_on(db_path):
        if st.get('asked') or not today_tasks.shop_live(db_path):
            return '', '', None
        return 'ask', ASK, [[YES], [NO]]
    if not due(db_path, now):
        return '', '', None
    rows = plan(db_path, now, products_dir)
    return ('card', morning_text(rows, db_path, now), [[START], [LATER]]) if rows else ('', '', None)


def run(db_path=None, now=None, send=None, products_dir=None):
    """Once per robot run: the ONE morning message, between 08:30 and 19:30. Returns 'ask' | 'card' | ''."""
    import message_diet
    import notification_hours
    local = notification_hours.local_now(now)
    minute = local.hour * 60 + local.minute
    if notification_hours.quiet(now) or not 510 <= minute < 1170 or state(db_path).get('sent') == _date(now).isoformat():
        return ''
    send = send or _sender(db_path)
    if send is None:
        return ''
    kind, text, keyboard = message(db_path, now, products_dir)
    if not kind or not message_diet.dispatch(text, lambda value: send(value, keyboard), db_path, now, 'morning'):
        return ''
    day = _date(now).isoformat()
    if kind == 'ask':
        save(db_path, asked=day, sent=day)
    else:
        save(db_path, sent=day, silent=int(state(db_path).get('silent') or 0) + 1, listed=dict(state(db_path).get('plan') or {}))
        for key in (state(db_path).get('plan') or {}).get('keys') or []:
            remember(key, db_path, seen=int(memory(key, db_path).get('seen') or 0) + 1)
    return kind


def owns_morning(db_path=None):
    """message_diet: while this card is ON the old morning card stays quiet (its facts are in /more and in the evening card)."""
    return is_on(db_path)


# ---- running a step --------------------------------------------------------------------------------------------------
def execute(command, ctx):
    """Run the robot's own command. Its messages to copy go out as they are; its last words come back without their Next line."""
    import telegram_inbox as inbox
    notes = []

    def cut(text):
        return '\n'.join(line for line in str(text).splitlines() if line.strip() and not line.startswith('Next:')).strip()

    def send_text(text, keyboard=None, **_more):
        last = (str(text).strip().splitlines() or [''])[-1]
        if isinstance(keyboard, list) or last.startswith('Next:'):         # words for the owner, not something to copy
            notes.append(cut(text))
            return True
        return ctx['send_text'](text, keyboard=keyboard) if keyboard is not None else ctx['send_text'](text)
    view = dict(ctx, send_text=send_text)
    cmd, ids = inbox.parse_command(command)
    if cmd in ('approve', 'reject', 'view'):
        return cut(inbox.handle_command(cmd, ids, ctx.get('db_path')))
    plugins = [p for p in inbox.discover_plugins() if p.__name__ not in ('tg_today', 'tg_menu', 'tg_talk')]
    for plugin in sorted(plugins, key=lambda p: -int(getattr(p, 'PRIORITY', 0) or 0)):
        found = plugin.handle(command, view)
        if found is not None:
            text = found if isinstance(found, str) else (found or {}).get('text', '')
            if text:
                notes.append(cut(text))
            return '\n'.join(n for n in notes if n)
    raise LookupError(command.split()[0])


def _keyboard(row, n):
    now = row['steps'][n]
    top = [[label] for label, _c in now['choices']] or ([] if now['paste'] else [[_done(row, n)]])
    return top + [[LATER, NEVER]] + ([[HELP, BACK]] if now['link'] or now['taps'] else [[BACK]] if n else [])


def _done(row, n):
    return f"{DONE} ({n + 1}/{len(row['steps'])})" if len(row['steps']) > 1 else DONE


def _link_button(now):
    rows = []
    if now['link']:
        rows.append([{'text': 'Open', 'url': now['link']}])
    if now['copy'] and len(now['copy']) <= 256:
        rows.append([{'text': 'Copy', 'copy_text': {'text': now['copy']}}])
    return {'inline_keyboard': rows} if rows else None


def _short(note, most=90):
    """What the last press brought, short enough to stand before the next title."""
    line = next((x.strip() for x in str(note).split('\n') if x.strip()), '')
    if len(line) > most:
        line = line[:most].rsplit(' ', 1)[0].rstrip(' ,;:(') + ' …'
    return line.rstrip('.')


def step_text(row, n, db_path=None, head=''):
    now = row['steps'][n]
    count = f" · step {n + 1}/{len(row['steps'])}" if len(row['steps']) > 1 else ''
    body = [x for x in now['say'].split('\n') if x.strip()][:3]
    if now['link'] and not now['copy']:
        body[-1] += ' ' + now['link']
    nxt = now['nxt'] or 'ayyaka "' + DONE + '" nokkandi.'
    title = (_short(head) + ' ➜ ' if head else '') + f"{row['words']}{count}"
    return '\n'.join([title] + body + ['Next: ' + nxt])


def pictures(row, n, ctx, folder):
    """The picture of one step: a ready one, or our own drawing of the way through the menu."""
    import golive
    now = row['steps'][n]
    if now['picture'] == 'golive':
        return golive.pictures(ctx.get('db_path'), ctx.get('products_dir'))
    if now['picture']:
        return [now['picture']]
    if now['taps']:
        import today_pictures
        return [today_pictures.taps(now['taps'], folder, row['words'])]
    return []


def show(row, ctx, head='', n=None):
    """Send one step: pictures, the text to copy alone, then what to do with the buttons."""
    if memory(row['key'], ctx.get('db_path')).get('seen'):
        remember(row['key'], ctx.get('db_path'), seen=0)
    import tempfile
    db = ctx.get('db_path')
    n = position(row, db) if n is None else n
    now = row['steps'][n]
    save(db, current={'key': row['key'], 'step': n, 'day': _date(ctx.get('now')).isoformat()})
    remember(row['key'], db, step=n, words=row['words'])
    with tempfile.TemporaryDirectory(prefix='today-') as folder:
        try:
            paths = pictures(row, n, ctx, folder)
            if len(paths) > 1 and callable(ctx.get('send_media_group')):
                ctx['send_media_group'](paths, caption=row['words'] + '\nNext: kinda unna message chudandi.')
            elif paths and callable(ctx.get('send_photo')):
                ctx['send_photo'](paths[0], caption=row['words'] + '\nNext: kinda unna message chudandi.')
        except Exception as exc:                                            # a picture is a help, never a wall
            print(f'today picture skipped: {type(exc).__name__}')
    if now['run']:
        try:
            execute(now['run'], ctx)
        except Exception as exc:
            print(f"today step {row['key']} skipped: {type(exc).__name__}")
            remember(row['key'], db, rest=_plus(ctx.get('now'), 1))
            return go_on(ctx, f"{row['words']}: ippudu kudaraledu, repu malli chustanu.")
    if now['copy']:
        ctx['send_text'](now['copy'], keyboard=_link_button(now))
    ctx['send_text'](step_text(row, n, db, head), keyboard=_keyboard(row, n))
    return {'handled': True}


def current(db_path=None, now=None, products_dir=None):
    """(task, step) that is open in the chat, or (None, 0)."""
    place = state(db_path).get('current') or {}
    if not place.get('key'):
        return None, 0
    row = next((r for r in today_tasks.collect(db_path, now, products_dir) if r['key'] == place['key'] and not r['done']), None)
    return (row, min(int(place.get('step') or 0), len(row['steps']) - 1)) if row else (None, 0)


def _log(row, minutes, db_path, now, how='done'):
    log = list(state(db_path).get('log') or [])
    log.append({'day': _date(now).isoformat(), 'key': row['key'], 'words': row['words'], 'minutes': minutes, 'how': how})
    save(db_path, log=log)


def used_today(db_path=None, now=None):
    day = _date(now).isoformat()
    return sum(r['minutes'] for r in state(db_path).get('log') or [] if r['day'] == day)


def go_on(ctx, head=''):
    """The next task of today, or the end."""
    db, now, products = ctx.get('db_path'), ctx.get('now'), ctx.get('products_dir')
    save(db, current={})
    rows = plan(db, now, products)
    if rows:
        return show(rows[0], ctx, head)
    day = _date(now).isoformat()
    done = [r for r in state(db).get('log') or [] if r['day'] == day]
    more = open_tasks(db, now, products)
    first = (head + '\n' if head else '')
    if done:
        names = len({r['key'] for r in done})
        text = first + f"Ee rojuki chalu ✅ {names} {'pani' if names == 1 else 'panulu'}, daadapu {used_today(db, now)} nimishalu."
    else:
        text = first + 'Ee rojuki inka emi ledu ✅'
    if more:
        ctx['send_text'](text + f'\nTime unte inkoti undi: {more[0]["words"]}.\nNext: emi cheyakkarledu; repu ikkada nunche.', keyboard=[[MORE], ['📋 Naa panulu']])
    else:
        ctx['send_text'](text + '\nNext: emi cheyakkarledu; pani vasthe nene chepta.', keyboard={'remove_keyboard': True})
    return {'handled': True}


def start(ctx, more=False):
    db, now, products = ctx.get('db_path'), ctx.get('now'), ctx.get('products_dir')
    save(db, silent=0)
    row, n = current(db, now, products)
    if row and (state(db).get('current') or {}).get('day') == _date(now).isoformat():       # yesterday's open step: the plan of today decides
        return show(row, ctx, n=n)
    rows = plan(db, now, products)
    if not rows and more:
        rows = choose(open_tasks(db, now, products), db, most=1)
        save(db, plan={'day': _date(now).isoformat(), 'keys': [r['key'] for r in rows]})
    return show(rows[0], ctx) if rows else go_on(ctx)


def _finish(row, n, ctx, note=''):
    """One step is done: the next step, a rest until tomorrow, or the end of the task."""
    db, now, products = ctx.get('db_path'), ctx.get('now'), ctx.get('products_dir')
    day = _date(now).isoformat()
    spent = row['steps'][n]['minutes'] if row['steps'] else 1
    if n + 1 < len(row['steps']):
        _log(row, spent, db, now, 'step')
        remember(row['key'], db, step=n + 1, words=row['words'])
        mine = sum(r['minutes'] for r in state(db)['log'] if r['day'] == day and r['key'] == row['key'])
        if mine + row['steps'][n + 1]['minutes'] > BUDGET:
            remember(row['key'], db, rest=_plus(now, 1))
            return go_on(ctx, f"{row['words']}: step {n + 1} varaku ayyindi ✅ Repu step {n + 2} nunchi.")
        return show(row, ctx, note or '✅', n + 1)
    if row['finish']:
        try:
            execute(row['finish'], ctx) if not row['finish'].startswith('Account done ') else __import__('accounts_guide').mark(row['finish'].split()[-1], db, now)
        except Exception as exc:
            print(f"today finish {row['key']} skipped: {type(exc).__name__}")
    _log(row, spent, db, now)
    mem = memory(row['key'], db)
    again = next((r for r in today_tasks.collect(db, now, products) if r['key'] == row['key']), None)
    fields = dict(step=0, later=0, last=day, count=int(mem.get('count') or 0) + 1, told=True, rest='')
    if again and not again['done'] and again['words'] != row['words']:
        remember(row['key'], db, **fields)                                 # a flow (Pinterest 1/4 -> 2/4) goes on tomorrow or now
        return go_on(ctx, f"{row['words']} ✅")
    if row['every']:
        remember(row['key'], db, **fields)
        remember(row['key'], db, rest=_plus(now, pause_after(row, db)))
    elif again and not again['done']:
        remember(row['key'], db, **dict(fields, rest=_plus(now, CHECK_REST)))
        sees = again['key'].split(':')[0] in ('setup', 'todo')
        return go_on(ctx, f"{row['words']} ✅" + (' Robot site lo chusi confirm chestundi.' if sees else ''))
    else:
        remember(row['key'], db, **fields)
    return go_on(ctx, note or f"{row['words']} ✅")


def press(ctx, what, value=''):
    """One button. what: done | choice | later | never | back | help | all | link."""
    db, now, products = ctx.get('db_path'), ctx.get('now'), ctx.get('products_dir')
    save(db, silent=0)
    row, n = current(db, now, products)
    if row is None:
        rows = plan(db, now, products)
        if what == 'later' and rows:                                       # "later" on the morning card: the whole card waits
            save(db, plan={'day': _date(now).isoformat(), 'keys': []})
            return {'text': 'Sari, ee roju vaddu. Repu podduna malli vastanu.\nNext: manasu marithe /today'}
        return show(rows[0], ctx, 'Aa pani ayipoyindi ✅') if rows else go_on(ctx)
    if what == 'done':
        wanted = value.strip('()')
        if wanted and wanted != f"{n + 1}/{len(row['steps'])}" or row['steps'][n]['choices'] or row['steps'][n]['paste']:
            return show(row, ctx, n=n)                                     # an old button: nothing is ticked by mistake
        return _finish(row, n, ctx)
    if what == 'choice':
        command = dict(row['steps'][n]['choices']).get(value)
        if command is None:
            return None
        try:
            note = execute(command, ctx) if command else ''
        except Exception as exc:
            print(f"today choice {row['key']} skipped: {type(exc).__name__}")
            remember(row['key'], db, rest=_plus(now, 1))
            return go_on(ctx, f"{row['words']}: ippudu kudaraledu, repu malli chustanu.")
        if value.startswith('👀'):
            ctx['send_text'](note)
            return show(row, ctx, n=n)
        return _finish(row, n, ctx, note.split('\n')[0][:220])
    if what == 'link':
        template = row['steps'][n]['paste']
        if not template:
            return {'text': 'Ee step ki address avasaram ledu.\nNext: /today'}
        note = execute(template.format(value), ctx)
        bad = any(w in note for w in ('laaga ledu', 'Ila pampandi', 'link ayi undali', 'Adi ', 'kaadu.'))
        if bad:
            return {'text': note.split('\n')[0][:300] + '\nNext: address malli copy chesi /link <address> pampandi.'}
        return _finish(row, n, ctx, ' '.join(note.split('\n')[:1])[:220])
    if what == 'later':
        count = int(memory(row['key'], db).get('later') or 0) + 1
        days = REST.get(count, LONG_REST)
        remember(row['key'], db, later=count, rest=_plus(now, days))
        when = 'repu' if days == 1 else f'{days} rojula tarvata'
        return go_on(ctx, f"Sari, {row['words']}: {when} malli chepta.")
    if what == 'never':
        remember(row['key'], db, never=True)
        return go_on(ctx, f"Sari, {row['words']}: inka adaganu. Malli kavali ante /today list.")
    if what == 'back':
        return show(row, ctx, n=max(0, n - 1))
    if what == 'help':
        save(db, stuck={'key': row['key'], 'step': n, 'day': _date(now).isoformat()})
        import today_help
        return {'text': today_help.first(row, n), 'keyboard': [[_done(row, n)] if not row['steps'][n]['choices'] else [HELP], [LATER, BACK]]}
    if what == 'all':
        for i in range(n, len(row['steps'])):
            now_ = row['steps'][i]
            if now_['copy']:
                ctx['send_text'](now_['copy'], keyboard=_link_button(now_))
            if i < len(row['steps']) - 1:
                ctx['send_text'](f"{i + 1}. " + now_['say'])
        return show(row, ctx, n=len(row['steps']) - 1)
    return None


# ---- lists and the week ---------------------------------------------------------------------------------------------
def list_text(db_path=None, now=None, products_dir=None):
    """(text, keyboard) of /today list: what is open, what rests, what he never wants."""
    rows = today_tasks.collect(db_path, now, products_dir)
    ready = open_tasks(db_path, now, products_dir, rows)
    keys = {r['key'] for r in ready}
    rest = [r for r in open_tasks(db_path, now, products_dir, rows, resting=True) if r['key'] not in keys]
    off = [(k, memory(k, db_path).get('words') or k) for k in sorted(never(db_path))]
    lines = [f"Cheyagaligina panulu {len(ready)}: " + (', '.join(r['words'] for r in ready[:6]) + (' …' if len(ready) > 6 else '') if ready else 'ippudu emi levu ✅')]
    if rest:
        lines.append(f'Tarvata vachevi {len(rest)}: ' + ', '.join(r['words'] for r in rest[:4]))
    if off:
        lines.append(f'Meeru vaddannavi {len(off)}: ' + ', '.join(w for _k, w in off[:4]) + '. Malli kavali ante button nokkandi.')
    lines.append('Next: /today')
    return '\n'.join(lines), [[f'🔁 {w}'[:60]] for _k, w in off[:4]] + [[START]]


def evening_line(db_path=None, now=None):
    if not is_on(db_path) or _date(now).weekday() != 6 or state(db_path).get('week_told') == _date(now).isoformat():
        return ''
    import today_week
    return today_week.line(db_path, now)


def mark_reported(db_path=None, now=None):
    save(db_path, week_told=_date(now).isoformat())
