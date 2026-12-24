"""Telegram plugin /india (V4-H): today's ONE thing to forward in India, and ready answers in Telugu. The robot sends nothing to anybody else."""
import os
import re

COMMANDS = [{'cmd': '/india', 'category': 'Posts', 'words': ['india'],
             'help_en': '/india - one picture and text to forward today; done | later | hindi | english | rules | price | answers <question>',
             'help_te': '/india - ee roju forward cheyadaniki okka picture, text; done | later | hindi | english | rules | price | answers <vaalla prashna>'}]
PRIORITY = 2
_COMMAND = re.compile(r'^/?india(?:@\w+)?(?:\s+(done|later|hindi|telugu|english|rules|price|answers?)\b\s*(.*))?$', re.I | re.S)
_NONE = {'today': 'Ee roju di ayipoyindi ✅ Rojuki okate chaalu.\nNext: repu /india',
         'offline': 'Mana India pages inka online ki raaledu, kabatti link pampaledu.\nNext: website update ayyaka /india',
         'all': 'Anni forward chesesaru ✅ Kotthavi raagane ikkade chupistanu.\nNext: /india answers',
         'later': 'Migilinavi "later" lo unnayi, 3 rojullo tirigi vastayi.\nNext: /india answers'}

_PRICE = ('Rupee price ki 3 daarulu unnayi, nenu emi marchaledu:\n1) Ippudu unnatte: buyer ki rupees, UPI ippatike kanipistayi. Pani ledu.\n'
          '2) India packs ki matrame rupee price: round ga untundi, kaani robot ki mundu pani undi.\n'
          '3) Desam batti takkuva price: 20-60% taggutundi, anni products ki vartistundi.\nNext: naa salaha 1; vere kavali ante "2" leda "3" ani Claude ki cheppandi')


def _owner(ctx):
    import notify
    owner = os.environ.get('TELEGRAM_CHAT_ID', '').strip() or notify._telegram_configured()[2]
    return bool(owner) and str(ctx.get('chat_id')) == str(owner)


def _send(item, ctx):
    if callable(ctx.get('send_photo')):
        ctx['send_photo'](item['picture'], caption='')
    ctx['send_text'](item['text'])
    ctx['send_text'](f"Ee roju okkati: {item['who']}.\nPicture, daani kinda text forward cheyandi. Telisina vaallake, okka saari matrame.\nNext: pampaka Done nokkandi",
                     keyboard=[['/india done', '/india later'], ['/india hindi', '/india english'], ['/india rules']])
    return {'handled': True}


def _answers(question, ctx):
    import india_answers
    if not question:
        rows = '\n'.join(f'{n}. {row[1]}' for n, row in enumerate(india_answers.ANSWERS, 1))
        ctx['send_text'](rows)
        return {'text': 'Vaalla prashna number leda maata pampandi, Telugu answer istanu.\nNext: /india answers 1'}
    found = india_answers.find(question)
    if not found:
        return {'text': 'Daaniki ready answer ledu. List chudandi, leda meeru mee maatallo cheppandi.\nNext: /india answers'}
    ctx['send_text'](found[1])
    return {'text': f'"{found[0]}" ki answer paina undi, copy chesi pampandi.\nNext: /india'}


def handle(text, ctx):
    match = _COMMAND.match(str(text or '').strip())
    if not match or not _owner(ctx):
        return None
    import india_desk
    import india_forward
    db, now = ctx.get('db_path'), ctx.get('now')
    word, rest = (match[1] or '').lower(), (match[2] or '').strip()
    if word.startswith('answer'):
        return _answers(rest, ctx)
    if word == 'rules':
        return {'text': '\n'.join(india_forward.RULES[:4]) + '\nNext: /india'}
    if word == 'price':
        return {'text': _PRICE}
    if word == 'done':
        noted, count = india_desk.done(db, now)
        return {'text': (f'Note chesanu ✅ Motham {count} forward chesaru. Evariki ani nenu raasukonu.' if noted else 'Ee roju ki note cheyadaniki emi ledu.') + '\nNext: repu /india'}
    if word == 'later':
        return {'text': ('Sari, idi 3 rojula tarvata malli chupistanu.' if india_desk.later(db, now) else 'Ippudu waiting lo emi ledu.') + '\nNext: /india'}
    item = india_desk.today(db, now)
    if item is None:
        return {'text': _NONE[india_desk.why_none(db, now)]}
    if word in ('hindi', 'telugu', 'english'):
        item = india_desk.pick(item['person'], {'hindi': 'hi', 'telugu': 'te', 'english': 'en'}[word], db)
    return _send(item, ctx)
