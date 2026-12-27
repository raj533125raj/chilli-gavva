"""/find <word>: one search over commands, his products and his open steps. Reads only."""
import re

COMMANDS = [{'cmd': '/find', 'category': 'Reports', 'words': ['find', 'vethuku'],
             'help_en': '/find <word> - search commands, products and your open steps', 'help_te': 'commands, products, mee panulu: anni okka chota vethuku'}]
ASKED = re.compile(r'^(?:/find(?:@\w+)?|find|vethuku)(?:\s+(.{1,60}))?$|^(.{2,40}?)\s+(?:ekkada undi|vethuku|find chey)\s*\??$', re.I)
_SPLIT = re.compile(r'[^\w]+')


KIND = {'pack', 'packs', 'product', 'products', 'maa', 'mana', 'mee', 'aa'}


def _words(text):
    return [w for w in _SPLIT.split(str(text).lower()) if w]


def _fits(asked, text):
    """Every asked word starts a word of the text ("budget couples" fits "Couples Shared Budget")."""
    there = _words(text)
    return bool(asked) and all(any(word.startswith(a) for word in there) for a in asked)


def products(asked, ctx, most=3):
    """[(number, name, for sale?)], newest first."""
    import os

    import gumroad_autolist as auto
    import product_builder
    import sell_ready
    found = {aid: (row['title'] or f'Pack {aid}', row['state'] == 'listed') for aid, row in auto.records(ctx.get('db_path')).items()}
    root = ctx.get('products_dir') or os.environ.get('CHILLI_PRODUCTS_DIR') or product_builder.PRODUCTS_DIR
    for aid, title, _path in sell_ready.find_all_ready_packs(root):
        if aid is not None and aid not in found:
            found[aid] = (title, False)
    number = asked[0].lstrip('#') if len(asked) == 1 else ''
    hits = [(aid, name, live) for aid, (name, live) in found.items() if str(aid) == number or _fits(asked, name)]
    return sorted(hits, key=lambda row: (str(row[0]) != number, -row[0]))[:most], len(hits)


def steps(asked, ctx, most=2):
    import today_card
    rows = today_card.open_tasks(ctx.get('db_path'), ctx.get('now'), ctx.get('products_dir'), resting=True)
    return [row['words'] for row in rows if _fits(asked, row['words'] + ' ' + row['key'].replace(':', ' ')) or asked and any(a in row['key'] for a in asked)][:most]


def handle(text, ctx):
    match = ASKED.match(' '.join(str(text or '').split()))
    if not match:
        return None
    asked = _words(match.group(1) or match.group(2) or '')
    asked = [w for w in asked if w not in KIND] or asked          # "budget pack": no product name has the word pack in it
    if not asked:
        return {'text': 'Emi vethakali? Ila rayandi: /find pinterest, /find budget, /find 57\nNext: /help'}
    import today_menu
    lines, names, nxt = [], [], ''             # his own things first, then the names of commands
    commands = [row for row in today_menu.search(' '.join(asked)) if row[0] != '/find'][:3]
    if commands:
        names.append('Commands: ' + ' · '.join(f'{row[0]} ({row[2][:44].rstrip()})' for row in commands))
        nxt = commands[0][0]
    try:
        hits, count = products(asked, ctx)
    except Exception as exc:                          # a broken pack folder never hides the commands
        print(f'find products skipped: {type(exc).__name__}', flush=True)
        hits, count = [], 0
    if hits:
        lines.append(f'Products ({count}): ' + ' · '.join(f"#{aid} {name[:34].rstrip()} {'shop lo undi' if live else 'inka pettaledu'}" for aid, name, live in hits))
        nxt = nxt or f'/pack {hits[0][0]}'
    try:
        mine = steps(asked, ctx)
    except Exception as exc:
        print(f'find steps skipped: {type(exc).__name__}', flush=True)
        mine = []
    if mine:
        lines.insert(0, 'Mee panulu: ' + ' · '.join(mine))
        nxt = nxt or '/today'
    lines += names
    if not lines:
        return {'text': f'"{" ".join(asked)[:40]}" ki emi dorakaledu. Vere maata tho try cheyandi.\nNext: /help'}
    return {'text': '\n'.join(lines + ['Next: ' + nxt])}
