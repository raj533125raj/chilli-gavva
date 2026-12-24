"""Telegram plugin /partners (U5): five places a day, message ready to copy; the owner sends, the robot remembers."""
import os
import re

COMMANDS = [{'cmd': '/partners', 'category': 'Sell', 'words': ['partners'],
             'help_en': '/partners - today\'s 5 places with a message to copy; sent 2 3 | skip 4 | reply 2 <answer> | listed 2 <link> | numbers | place | kit',
             'help_te': '/partners - ee roju 5 places, message copy chesi pampandi; sent 2 3 | skip 4 | reply 2 <vaalla answer> | numbers | place | kit | notion'}]
PRIORITY = 2
_COMMAND = re.compile(r'^/?partners(?:@\w+)?(?:\s+(sent|skip|reply|listed|link|share|numbers|place|kit|notion|[1-5])\b\s*(.*))?$', re.I | re.S)


def _numbers(text):
    return [int(n) for n in re.findall(r'\d{1,4}', text or '')]


def _names(rows):
    return ', '.join(f"{r['n']} {r['site']}" for r in rows)


def _owner(ctx):
    import notify
    owner = os.environ.get('TELEGRAM_CHAT_ID', '').strip() or notify._telegram_configured()[2]
    return bool(owner) and str(ctx.get('chat_id')) == str(owner)


def _picture(text):
    """Our own share picture of the free page that the message links to, or ''."""
    from marketing import directories
    found = re.search(r'/(tool|printable)s/([a-z0-9-]+)/', text)
    path = directories.PICTURES / f'{found[1]}-{found[2]}.jpg' if found else None
    return str(path) if path and path.is_file() else ''


def _send_message(ctx, row, text, subject):
    """The message alone in one bubble (long press copies all of it), with the contact page and the subject as buttons."""
    keys = {'inline_keyboard': [[{'text': f"Open {row['n']}: {row['site']}"[:60], 'url': row['contact_url']}],
                                [{'text': 'Copy subject', 'copy_text': {'text': subject[:256]}}]]}
    if row['group'] == 'lists':                      # U5-F: their own rule for suggestions, and one picture to add
        picture = _picture(text)
        rule = f"{row['n']} {row['site']}: {row['rule_te']}"
        if picture and callable(ctx.get('send_photo')):
            ctx['send_photo'](picture, caption=rule + ' Picture kavali ante idi pampandi.')
        else:
            ctx['send_text'](rule)
    return ctx['send_text'](text, keyboard=keys)


def _today(ctx, most=0):
    import partners
    db, now = ctx.get('db_path'), ctx.get('now')
    partners.refresh_online(db, now)
    rows, done = partners.today(db, now), partners.log(db)
    n = partners.numbers(db)
    if not rows:
        return {'text': f"Ee roju pampadaniki place ledu ({n['sent']}/{n['places']} ayyayi, leda mana free pages inka online levu).\nNext: /golive"}
    open_rows = [(r, what) for r, what in rows if not partners.is_done(r, what, done)]
    if not open_rows:
        return {'text': f"Ee roju 5 ayipoyayi ✅ Motham {n['sent']} pampincharu, {n['answered']} answers.\n"
                        "Answer vaste ila pampandi: /partners reply <number> <vaalla maata>\nNext: repu /partners"}
    shown = []
    for row, what in open_rows[:most or None]:              # V5: the card of the day asks for two, not five
        found = partners.text_for(row, what, db)
        if found and _send_message(ctx, row, found[1], found[0]) is not False:
            shown.append((row, what))
    if not shown:
        return {'text': 'Messages pampaledu, konchem tarvata malli try cheyandi.\nNext: /partners'}
    numbers = ' '.join(str(r['n']) for r, _w in shown)
    again = [r for r, what in shown if what == 'reminder']
    text = (f"Partners ee roju {len(shown)}: {_names([r for r, _w in shown])}."
            + (f" Reminder (okkasari matrame): {_names(again)}." if again else '')
            + '\nPrathi message: long press → copy, "Open" button → paste → send. Login adigithe skip cheyandi.\n'
            + f"Ippati varaku {n['sent']} pampincharu, {n['answered']} answers. Free place kuda undi: /partners place\n"
            + 'Next: pampaka kinda button nokkandi')
    ctx['send_text'](text, keyboard=[[f'/partners sent {numbers}'], ['/partners place', '/partners numbers']])
    return {'handled': True}


def _place(rest, ctx):
    from marketing import directories
    db = ctx.get('db_path')
    word = rest.strip().lower()
    if word == 'done':
        count = directories.mark_done(db)
        return {'text': f'Free place note chesanu ✅ ({count}/{len(directories.PLACES)}).\nNext: repu /partners place'}
    if word == 'skip':
        directories.skip(db)
        return {'text': 'Sari, ee place vaddu ani note chesanu.\nNext: /partners place'}
    entry = directories.today(db, ctx.get('now'))
    if entry is None:
        return {'text': 'Free places anni ayipoyayi, leda website inka live kaadu ✅\nNext: /partners'}
    if entry['picture'] and callable(ctx.get('send_photo')):
        ctx['send_photo'](entry['picture'], caption='')
    ctx['send_text'](entry['paste'], keyboard={'inline_keyboard': [[{'text': f"Open {entry['name']}"[:60], 'url': entry['url']}]]})
    ctx['send_text'](f"Free place {entry['n']}/{entry['total']}: {entry['name']}. {entry['note']}\n"
                     'Paina text copy chesi akkada paste cheyandi; login meere cheyali.\nNext: ayyaka /partners place done (vaddu ante skip)',
                     keyboard=[['/partners place done', '/partners place skip'], ['/partners']])
    return {'handled': True}


def _notion(ctx):
    import tempfile
    import notion_shelf
    sheet = notion_shelf.page('student')
    if notion_shelf.problems(sheet):
        return {'text': 'Notion text lo rule problem undi, pampaledu.\nNext: /partners'}
    try:
        with tempfile.TemporaryDirectory() as temp:
            ctx['send_media_group']([str(p) for p in notion_shelf.pictures('student', temp)], caption=sheet['title'])
    except (ImportError, OSError, KeyError):
        pass                                                       # the text alone is still useful
    ctx['send_text'](f"{sheet['title']}\n\n{sheet['short']}\n\n{sheet['full']}")
    return {'text': f"Notion marketplace text pampanu (category: {sheet['category']}). India nunchi direct payment ledu, mana store link pettali.\n"
                    'Clicks varusaga: docs/NOTION-SHELF-TENGLISH.md. Mundu pack meeru import chesi undali.\nNext: /partners'}


def handle(text, ctx):
    match = _COMMAND.match(str(text or '').strip())
    if not match or not _owner(ctx):
        return None
    import partners
    db, now = ctx.get('db_path'), ctx.get('now')
    word, rest = (match[1] or '').lower(), (match[2] or '').strip()
    if not word or word.isdigit():
        return _today(ctx, int(word or 0))
    if word == 'place':
        return _place(rest, ctx)
    if word in ('sent', 'skip'):
        numbers = _numbers(rest)
        if not numbers:
            return {'text': f'Number kuda ivvandi, ila: /partners {word} 2 3\nNext: /partners'}
        noted = partners.sent(numbers, db, now) if word == 'sent' else partners.skip(numbers, db)
        left = [n for n in numbers if n not in noted]
        head = (f"{len(noted)} note chesanu ✅" + (' 7 rojula tarvata okkasari reminder istanu.' if word == 'sent' else ' Malli chupinchanu.')) if noted else 'Emi maaraledu.'
        return {'text': head + (f"\nIvi mundu nunche unnayi leda ee number ledu: {', '.join(map(str, left))}" if left else '') + '\nNext: /partners'}
    if word == 'reply':
        hit = re.match(r'(\d{1,4})\s+(.+)', rest, re.S)
        found = partners.answer(int(hit[1]), hit[2], db, now) if hit else None
        if not found:
            return {'text': 'Vaalla answer ila pampandi: /partners reply 2 <vaallu raasina maata>. Mundu aa number "sent" ayi undali.\nNext: /partners numbers'}
        kind, draft, note = found
        ctx['send_text'](draft)
        return {'text': f'Paina reply copy chesi pampandi (robot pampadu).\n{note}\nNext: pampaka /partners'}
    if word == 'listed':
        hit = re.match(r'(\d{1,4})\s+(\S+)$', rest)
        if not hit or not partners.listed(int(hit[1]), hit[2], db):
            return {'text': 'Ila pampandi: /partners listed 2 <vaalla page link>\nNext: /partners numbers'}
        return {'text': f"Super, {partners.place(int(hit[1]))['site']} mana link pettindi ✅ Note chesanu.\nNext: /partners numbers"}
    if word == 'numbers':
        rows = partners.place_rows(db)[:5]
        if not rows:
            return {'text': 'Inka evariki pampaledu, numbers ledu.\nNext: /partners'}
        top = '; '.join(f"{n} {site} ki {sent} pampincharu" + (', answer vachindi' if ans else '') + (', link pettaru' if lst else '') + (f', {sold} sale' if sold else '')
                        for n, site, sent, ans, lst, sold in rows)
        return {'text': partners.weekly_line(db) + f'\nManchi places: {top}\nClicks teliyavu (store cheppadu); free page nunchi vachina sales place ki kalapalemu.\nNext: /partners'}
    if word == 'link':
        if not rest:
            return {'text': ('Partner link undi ✅' if partners.signup_link(db) else 'Partner link inka ledu. Steps: docs/U5-PARTNER-OFFER.md') + '\nNext: /partners link <Gumroad sign-up link>'}
        if not partners.set_signup_link(rest, db):
            return {'text': 'Idi Gumroad link laaga ledu. https://...gumroad.com/... ila undali.\nNext: /partners link <link>'}
        return {'text': 'Partner link save chesanu ✅ Next website update lo /partners/ page vastundi.\nNext: /partners share 30 (page lo percent chupinchali ante)'}
    if word == 'share':
        value = _numbers(rest)
        if rest.lower() == 'off' or value and 1 <= value[0] <= 75:
            now_value = partners.set_percent(value[0] if value else 0, db)
            return {'text': (f'Sari, partner share {now_value} percent ani page lo, replies lo raastanu. Gumroad lo kuda ade pettandi.' if now_value else
                             'Sari, percent ekkada chupinchanu.') + '\nNext: /partners link'}
        return {'text': 'Number 1 nunchi 75 varaku ivvandi, ila: /partners share 30\nNext: /partners share 30'}
    if word == 'notion':
        return _notion(ctx)
    import partner_page                                            # kit
    path = partner_page.kit_path(ctx.get('products_dir'), db)
    if path is None:
        return {'text': 'Partner kit inka tayaru kaaledu: live packs pictures dorakaledu.\nNext: /partners'}
    ctx['send_document'](str(path), caption='Partner kit: pictures, texts, rules')
    return {'text': 'Partner kit pampanu. Partner OK ante ee file forward cheyandi.\nNext: /partners'}
