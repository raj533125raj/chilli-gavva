"""phone_next.py - the Next line under an answer must lead somewhere.

Three repairs, nothing else is touched: a gap that he had to fill himself gets a real number of his own packs; a line that only repeats the
question gets the step that comes after it; a line that would switch something off or take a product away is never offered as "next".
"""
import os
import re
from pathlib import Path

PACK = {'/faq', '/covers', '/pins', '/carousel', '/reel', '/blog', '/landing', '/launch', '/files', '/seo', '/lint', '/versions', '/insta', '/ready', '/preflight', '/pack'}
SELL = {'/sell', '/upload', '/kit', '/seokit'}                        # better with a pack that is not in the shop yet
AFTER = {                                                             # the step after a command whose own Next line went in a circle
    '/list': '/today', '/view': '/today', '/ops': '/week', '/more': '/today', '/trends': '/ideas', '/teams': '/team', '/post': '/today', '/assets': '/pictures',
    '/asset': '/assets', '/listed': '/money', '/relist': '/listed', '/unlist': '/listed', '/cubes': '/teams', '/cube': '/cubes', '/team': '/teams', '/menu': '/help',
    '/keywords': '/seo', '/boards': '/pinterest', '/talk': '/help', '/order': '/orders', '/calendar': '/today', '/autolist': '/listed', '/rd': '/ideas',
    '/channel': '/channel preview', '/storekit': '/sell', '/undo': '/today', '/bundle': '/ready', '/sales': '/money', '/settings': '/setup',
    '/launch': '/today', '/system': '/system 1', '/logs': '/health', '/dbcare': '/health', '/doctor': '/health', '/help': '/today', '/upload': '/ready', '/sell': '/ready'}
SAY = {'/orders': 'client raasthe aa message ni /order tarvata paste cheyandi.', '/reviews': 'buyer emaina adigithe, buyer: ani rasi aa message paste cheyandi.',
       '/question': 'buyer emaina adigithe, buyer: ani rasi aa message paste cheyandi.', '/google': 'Google ichina code ni /google tarvata paste cheyandi.',
       '/memechannel': 'mee meme channel peru @ tho kalipi pampandi.'}
GAP = re.compile(r'<[^<>\n]{2,30}>|\bN\b|@name\b|\bCODE\b')
COMMAND = re.compile(r'(?<![\w/.:])/[a-z][a-z0-9_]*')
AWAY = re.compile(r'(?<![\w/.:])(?:/unlist\b|/(?!away)[a-z_]+ off\b)')
_WORDS = {}


def command(words):
    """The slash command behind what he typed ('' when it is no command)."""
    said = ' '.join(str(words or '').strip().lower().split())
    first = re.match(r'/[a-z][a-z0-9_]*', said)
    if first:
        return first.group(0)
    if not _WORDS:
        import tg_menu
        for entry in tg_menu.collect_all_commands():
            for word in entry.get('words') or ():
                _WORDS.setdefault(' '.join(str(word).lower().split()), str(entry['cmd']).split()[0])
    return _WORDS.get(said, '')


def packs(answer, unsold=False):
    """His upload packs, newest first."""
    import product_builder
    root = Path(getattr(answer, 'products', None) or os.environ.get('CHILLI_PRODUCTS_DIR') or product_builder.PRODUCTS_DIR) / 'upload'
    try:
        found = sorted({int(m.group(1)) for p in os.scandir(root) if (m := re.match(r'0*(\d{1,9})-', p.name)) and p.is_dir()}, reverse=True)
    except OSError:
        return []
    if unsold:
        import tg_listed
        sold = set(tg_listed.listed_ids(getattr(answer, 'db', None)))
        found = [n for n in found if n not in sold] or found
    return found


def step(name, answer):
    if name in PACK | SELL:
        numbers = packs(answer, name in SELL)
        return f'{name} {numbers[0]}' if numbers else '/today'
    return AFTER.get(name, '/today')


def back(words):
    """The command that takes a switch back: "/samples on" -> "/samples off"; '' when he switched nothing."""
    match = re.fullmatch(r'(/[a-z_]+(?:@\w+)?(?: [a-z]+){0,2}) (on|off)', ' '.join(str(words or '').strip().lower().split()))
    return f"{match.group(1).split('@')[0]} {'off' if match.group(2) == 'on' else 'on'}" if match else ''


def repair(text, answer=None):
    value = str(text)
    lines = value.split('\n')
    way = back(getattr(answer, 'words', ''))
    if way and lines[-1].startswith('Next:') and way not in '\n'.join(lines[:-1]) and not re.search(r'(?:kaa|avva|cheya)ledu|ledu; mode|\bYes\b', value):
        if way in lines[-1]:
            return text                                   # the Next line already is the way back
        lines.insert(len(lines) - 1, f'Venakki marchali ante: {way}')          # right after a switch he sees how to undo it
        value = '\n'.join(lines)
        from owner_private import OwnerPrivateText
        text = OwnerPrivateText(value) if isinstance(text, OwnerPrivateText) else value
    at = next((n for n in range(len(lines) - 1, -1, -1) if lines[n].startswith('Next:')), None)
    if at is None:
        return text
    line, asked = lines[at], command(getattr(answer, 'words', ''))
    found = COMMAND.findall(line)
    plain = str(getattr(answer, 'words', '')).split()
    itself = bool(found) and found[0] == asked and len(plain) < 2 and re.search(re.escape(asked) + r'(?:\.|\s*$|\s+(?:lo|—|-|pampandi|chudandi))', line)
    waits = re.search(r'\b(?:repu|ayyaka|chesaka|tarvata|vaste|vachaka|raasthe|adigithe|chesi)\b', line)
    if GAP.search(line):
        name = found[0] if found else asked
        if name in SAY or asked in SAY:
            new = SAY.get(asked) or SAY[name]
        elif name in PACK | SELL:
            new = step(name, answer)
        else:
            new = step(asked or name, answer)
    elif AWAY.search(line):
        new = step(asked, answer) if asked else '/today'
    elif itself and not waits:
        new = SAY.get(asked) or step(asked, answer)
    else:
        return text
    if new.split()[0] == asked and len(new.split()) == 1:
        new = '/today' if asked != '/today' else 'emi cheyakkarledu.'
    lines[at] = 'Next: ' + new
    value = '\n'.join(lines)
    from owner_private import OwnerPrivateText
    return OwnerPrivateText(value) if isinstance(text, OwnerPrivateText) else value
