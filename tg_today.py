"""Telegram plugin /today (V5-B): one card a day, then one step after the other. Logic: today_card.py; tasks: today_tasks.py.

/today               the next step of today          /today list    everything, also what he never wants (with a button to take it back)
/today on | off      the morning message             /today week    what his minutes brought
/today posts         the posts of today, as before
/accounts [name]     accounts one by one             /link <address>  the address a step asks for
"""
import os
import re

COMMANDS = [{'cmd': '/today', 'category': 'Sell', 'words': ['ivala emi cheyali', 'pani cheppu'],
             'help_en': '/today - your next small step (10 minutes a day); /today list, on, off, week',
             'help_te': 'Ee roju mee pani: okko step, 10 nimishalu lopu'},
            {'cmd': '/accounts', 'category': 'Sell', 'words': ['accounts'],
             'help_en': '/accounts - Amazon, Contra, YouTube, Notion, Google Play: one account after the other (also Facebook, LinkedIn, Ko-fi ...)',
             'help_te': 'Amazon, YouTube lanti accounts okkokkati ga'}]
PRIORITY = 60
_COMMAND = re.compile(r'/(?:today|pani)(?:@\w+)?(?:\s+(on|off|list|week|back|all|posts|family|sale(?:\s+\d)?))?', re.I)
_ACCOUNTS = re.compile(r'/?accounts(?:@\w+)?(?:\s+(\w+))?', re.I)
_LINK = re.compile(r'/link(?:@\w+)?(?:\s+<?(\S+?)>?)?', re.I)
_ASKS = re.compile(r'(?:(?:ivala|ivvala|eeroju|ee roju|nedu)\s+(?:em|emi|ye|yemi)\s+(?:cheyy?ali|cheyy?ala|pani)|(?:ivala|ee roju|naa)\s+pani(?: enti| emiti)?|pani\s+cheppu|'
                   r'em\s+pani|(?:today|ivala)\s+task)', re.I)
_MORE = re.compile(r'(?:tarvata|taruvata|tarvatha)(?:\s+(?:enti|emiti|em|emi))?|inka(?:\s+(?:em|emi|emaina))?(?:\s+(?:unda|cheyy?ali))?|next\s+pani|inko\s+pani', re.I)
_MEANS = re.compile(r'(.{2,60}?)\s+(?:ante\s+(?:enti|emiti|em|ento)|ardam\s+kaaledu|artham\s+kaaledu)', re.I)
# the same buttons said aloud or typed; only while a step is open
_SPOKEN = ((re.compile(r'(?:adi\s+)?(?:ayy?i?poy?indi|ayyindi|ayindi|chesa(?:nu)?|chesesa(?:nu)?|done|finish)(?:\s+andi)?', re.I), 'done'),
           (re.compile(r'(?:repu|tarvata|later|ippudu kaadu)(?:\s+(?:chesta(?:nu)?|chuddam|cheddam))|later|ippudu kaadu', re.I), 'later'),
           (re.compile(r'(?:venakki|venakku|back)(?:\s+(?:vellu|vellandi|po))?', re.I), 'back'),
           (re.compile(r'(?:page|site)\s+(?:vere ga|vere laaga|different ga)\s+undi|(?:adi|button)\s+kanipinchatledu', re.I), 'help'))
_DONE = re.compile(r'(?:✅\s*)?(?:ayyindi|aipoyindi|ayipoyindi|chesesanu)\s*(\(\d{1,2}/\d{1,2}\))?', re.I)


def _owner(ctx):
    import notify
    owner = os.environ.get('TELEGRAM_CHAT_ID', '').strip() or notify._telegram_configured()[2]
    return bool(owner) and str(ctx.get('chat_id')) == str(owner)


def _sending(ctx):
    """A plain dictionary to call the engine with; without a sender the texts come back as one answer."""
    if callable(ctx.get('send_text')):
        return ctx, None
    kept = []
    return dict(ctx, send_text=lambda text, keyboard=None: kept.append(str(text)) or True), kept


def _open(db):
    import today_card
    return bool((today_card.state(db).get('current') or {}).get('key'))


def takes_today(db_path=None):
    """telegram_inbox (docs/V5-HANDOFF-telegram-inbox.patch): does the bare /today belong to the card? /today posts keeps the old answer."""
    import today_card
    import today_tasks
    return bool(today_card.state(db_path) or today_tasks.shop_live(db_path))


def waits_for_link(text, db=None):
    """telegram_inbox (docs/V5-HANDOFF-telegram-inbox.patch): a bare address belongs to the open step, not to the media reader."""
    import today_card
    if not re.fullmatch(r'https?://\S+', str(text or '').strip()):
        return False
    row, n = today_card.current(db)
    return bool(row and row['steps'][n]['paste'])


def _photo(ctx, db, now):
    """A photo after "the page is different": the step waits, the rest of the day goes on."""
    import today_card
    import today_help
    stuck = today_card.state(db).get('stuck') or {}
    if stuck.get('day') != today_card._date(now).isoformat() or not (ctx.get('message') or {}).get('photo'):
        return None
    head = today_help.photo(stuck, ctx['message'], db, now)
    today_card.remember(stuck['key'], db, rest=today_card._plus(now, 2))
    today_card.save(db, stuck={})
    return today_card.go_on(ctx, head)


_NAMED = re.compile(r'(.{3,30}?)\s+(?:pani\s+)?(?:cheddam|chedham|modalu\s+pettu|modalu\s+pedadam|start\s+cheddam)', re.I)


def _named(text, ctx, db, now):
    """"pinterest pani cheddam", "amazon cheddam": the open task with that name, also when it was not on today's card."""
    import today_card as card
    found = _NAMED.fullmatch(text.rstrip('.!? '))
    if not found or not takes_today(db):
        return None
    wanted = found[1].lower().strip()
    row = next((r for r in card.open_tasks(db, now, ctx.get('products_dir'), resting=True)
                if re.search(r'\b' + re.escape(wanted) + r'\b', (r['words'] + ' ' + r['key'].replace(':', ' ')).lower())), None)
    return card.show(row, ctx) if row else None


def _words(text, ctx, db, now):
    import today_card as card
    named = _named(text, ctx, db, now)
    if named:
        return named
    if text == card.START:
        return card.start(ctx)
    if text == card.MORE:
        return card.start(ctx, more=True)
    if text in (card.YES, card.NO):
        card.set_on(text == card.YES, db)
        if text == card.YES:
            return card.start(ctx)
        return {'text': 'Sari, morning card pampanu. Meeku kavali anipisthe adagandi.\nNext: /today (eppudaina)'}
    if text == '📋 Naa panulu':
        said, keyboard = card.list_text(db, now, ctx.get('products_dir'))
        return {'text': said, 'keyboard': keyboard}
    if text.startswith('🔁 '):
        key = next((k for k in card.never(db) if (card.memory(k, db).get('words') or k)[:58].strip() == text[2:].strip()), None)
        if not key:
            return {'text': 'Adi ippatike list lo undi ✅\nNext: /today'}
        card.allow(key, db)
        return {'text': f'Sari, malli adugutanu: {text[2:].strip()}.\nNext: /today'}
    for label, what in ((card.LATER, 'later'), (card.NEVER, 'never'), (card.HELP, 'help'), (card.BACK, 'back'), (card.ALL, 'all')):
        if text == label:
            return card.press(ctx, what)
    done = _DONE.fullmatch(text)
    if done and (_open(db) or text.startswith('✅')):
        return card.press(ctx, 'done', done[1] or '')
    if _open(db) and len(text) <= 80:
        import today_other_page
        what = next((w for pattern, w in _SPOKEN if pattern.fullmatch(text.rstrip('.!? '))), '')
        if what:
            return card.press(ctx, what)
        seen = today_other_page.answer(text)
        if seen:
            return {'text': seen}
        row, n = card.current(db, now, ctx.get('products_dir'))
        if row and any(text == label for label, _c in row['steps'][n]['choices']):
            return card.press(ctx, 'choice', text)
    return None


def _command(word, ctx, db, now):
    import today_card as card
    if word in ('on', 'off'):
        card.set_on(word == 'on', db)
        return {'text': 'Morning card ON ✅ roju 08:30 tarvata okka message, 3 panulu lopu.\nNext: /today (ippude modalu)' if word == 'on'
                else 'Morning card OFF. Paatha morning card malli vastundi.\nNext: /today on (malli kavali ante)'}
    if word == 'list':
        said, keyboard = card.list_text(db, now, ctx.get('products_dir'))
        return {'text': said, 'keyboard': keyboard}
    if word == 'week':
        import today_week
        return {'text': today_week.text(db, now, ctx.get('products_dir'))}
    if word == 'family':
        import today_family
        forward, said = today_family.card(card._date(now))
        ctx['send_text'](forward)
        return {'text': said}
    if word.startswith('sale'):
        import today_buyer
        return {'text': today_buyer.first_sale(int((word.split() + ['1'])[1]))}
    if word in ('back', 'all'):
        return card.press(ctx, word)
    if word == 'posts':                                      # what /today showed before V5
        import telegram_inbox
        return {'text': telegram_inbox.handle_command('today', [], db)}
    return card.start(ctx)


def handle(text, ctx):
    ctx = ctx if isinstance(ctx, dict) else {}
    raw = ' '.join(str(text or '').split())
    plain = raw.rstrip('?.! ')
    command, accounts, link = _COMMAND.fullmatch(plain), _ACCOUNTS.fullmatch(plain), _LINK.fullmatch(raw)
    photo = bool((ctx.get('message') or {}).get('photo'))
    if not (command or accounts or link or photo or raw) or not _owner(ctx):
        return None
    import today_short                                       # "naa daggara 2 nimishale undi"
    short = today_short.ASKS.fullmatch(plain)
    db, now = ctx.get('db_path'), ctx.get('now')
    engine, kept = _sending(ctx)
    import today_card as card
    if photo:
        found = _photo(engine, db, now)
    elif short:
        found = today_short.reply(engine)
    elif command:
        found = _command((command[1] or '').lower(), engine, db, now)
    elif accounts:
        import accounts_guide
        if accounts[1] and accounts_guide.choose(accounts[1].lower(), db):
            card.allow('account:' + accounts[1].lower(), db)
            row = next((r for r in accounts_guide.tasks(db, now) if r['key'] == 'account:' + accounts[1].lower() and not r['done']), None)
            found = card.show(row, engine) if row else {'text': accounts_guide.list_text(db)}
        else:
            found = {'text': accounts_guide.list_text(db)}
    elif link:
        if not link[1]:
            found = {'text': '/link rasi, pakkana address paste cheyandi.\nNext: /today'}
        else:
            found = card.press(engine, 'link', link[1])
    elif raw.startswith('http'):
        if not waits_for_link(raw, db):
            return None
        found = card.press(engine, 'link', raw)
    elif _ASKS.fullmatch(plain):
        found = card.start(engine)
    elif _MEANS.fullmatch(plain) and __import__('today_words').explain(_MEANS.fullmatch(plain)[1]):
        found = {'text': __import__('today_words').explain(_MEANS.fullmatch(plain)[1])}
    elif _MORE.fullmatch(plain):
        found = card.start(engine, more=True)
    else:
        import today_answers
        import today_buyer
        wrote = today_buyer.answer(str(text or ''))
        if wrote:
            if wrote[1]:
                engine['send_text'](wrote[1])
            return {'text': wrote[0]} if not kept else {'text': '\n'.join([wrote[1], wrote[0]])}
        said = today_answers.answer(raw, db, now, ctx.get('products_dir'))
        found = {'text': said} if said else _words(raw, engine, db, now)
    if found and kept:
        return {'text': '\n'.join(kept[-1:])}
    return found
