"""phone_ask.py - between his sentence and a command: the yes button, the short memory, and several questions in one message.

* Something that would change anything is said back in his words with [Avunu] [Vaddu]. The yes is kept once, for ten minutes; an old button,
  a second press or another command in between does nothing.
* "adi", "second di", "rendodi", "avunu" refer to the last answer (its command and the numbers in it) for ten minutes.
* "sales entha? drafts enni?" gets one short line for each question.
"""
import json
import re
import secrets
import time

KEEP, KEY, YES_KEY = 600, 'phone_last', 'phone_yes'
YES, NO = 'yes:', 'yes:no'
# Only these can be started by a yes; anything else that would change something is not offered.
MAY = re.compile(r'/(?:approve|reject|unlist|relist) \d{1,9}|/(?:pause|resume|undo)|/autolist (?:on|off)|/channel off|/shorts daily (?:on|off)|/(?:youtube|instagram|samples) (?:on|off)|'
                 r'/site auto (?:on|off)|/refund \d{1,3}|/newyear yes \d{1,2}')
SAYS = (('/approve', 'Draft #{n} ki OK cheppala?'), ('/reject', 'Draft #{n} vaddu ani cheppala?'), ('/unlist', 'Product #{n} ni shop nunchi teeseyala?'), ('/relist', 'Product #{n} ni malli shop lo pettala?'),
        ('/pause', 'Robot pani motham aapala?'), ('/resume', 'Robot ni malli start cheyala?'), ('/undo', 'Chivari marpu venakki teeyala?'), ('/autolist on', 'Robot roju products shop lo pettala?'),
        ('/autolist off', 'Kotha products shop lo pettadam aapala?'), ('/channel off', 'Channel posts aapala?'), ('/shorts daily on', 'Roju oka video pampala?'), ('/shorts daily off', 'Roju video pampadam aapala?'),
        ('/youtube on', 'Videos YouTube lo pettadam start cheyala?'), ('/youtube off', 'Videos YouTube lo pettadam aapala?'), ('/instagram on', 'Instagram posts start cheyala?'),
        ('/instagram off', 'Instagram posts aapala?'), ('/samples on', 'Free samples start cheyala?'), ('/samples off', 'Free samples aapala?'), ('/site auto on', 'Website ni robot update cheyala?'),
        ('/site auto off', 'Website update aapala?'), ('/refund', 'Refund ki {n} rojulu ani pettala?'), ('/newyear', 'New Year offer {n} percent pettala?'))


def _get(key, db_path):
    import telegram_inbox as inbox
    try:
        saved = json.loads(inbox.get_state(key, '', db_path) or '{}')
        return saved if isinstance(saved, dict) and 0 <= time.time() - float(saved.get('at', 0)) <= KEEP else {}
    except (ValueError, TypeError):
        return {}


def _put(key, value, db_path):
    import telegram_inbox as inbox
    inbox.set_state(key, json.dumps(dict(value, at=time.time())) if value else '', db_path)


# ---- yes or no -------------------------------------------------------------------------------------------------------------------
def confirm(command, db_path=None):
    """(text, buttons) of the question before anything changes; None when this command may not be started by a yes."""
    if not MAY.fullmatch(command):
        return None
    number = (re.findall(r'\d+', command) or [''])[-1]
    asked = next(text for start, text in SAYS if command.startswith(start)).replace('{n}', number)
    mark = secrets.token_hex(4)
    _put(YES_KEY, {'command': command, 'mark': mark}, db_path)
    return f'{asked}\nNokkithe ne chestanu; leda {command} pampandi.\nNext: ✅ Avunu leda ✋ Vaddu nokkandi', [[('✅ Avunu', YES + mark), ('✋ Vaddu', NO)]]


def take(data, db_path=None):
    """The command that waits for this yes, once; '' = too old, already used or not ours."""
    saved = _get(YES_KEY, db_path)
    if not saved or data not in (None, YES + str(saved.get('mark'))):
        return ''
    _put(YES_KEY, None, db_path)
    command = str(saved.get('command') or '')
    return command if MAY.fullmatch(command) else ''


def owed(text, db_path=None):
    """His yes or no to the question right before; read before anything else, because "vaddu" alone is also a word of /reject."""
    said = ' '.join(str(text or '').split())
    if not _get(YES_KEY, db_path) or not (_YES.fullmatch(said) or _NO.fullmatch(said)):
        return _today(text, db_path)
    return refer(said, db_path)


def _today(text, db_path=None):
    """("no", reply) for "1 and 3 vaddu" under the card of the day: it belongs to that card, never to Draft #1."""
    if is_button(text, db_path):
        return None
    try:
        import today_said
        said = today_said.answer(text, db_path)
    except Exception as exc:                          # a reader that breaks never costs him the older answers
        print(f'today_said skipped: {type(exc).__name__}')
        return None
    return ('no', said) if said else None


def forget_yes(db_path=None):
    if _get(YES_KEY, db_path):
        _put(YES_KEY, None, db_path)


# ---- the last answer -------------------------------------------------------------------------------------------------------------
def remember(command, texts, db_path=None):
    """The last three answers: which command, and the numbers in the order he saw them."""
    if not str(command).startswith('/'):
        return
    numbers = []
    for number in re.findall(r'#(\d{1,9})\b', '\n'.join(map(str, texts))):
        if number not in numbers:
            numbers.append(number)
    saved = _get(KEY, db_path).get('rows') or []
    _put(KEY, {'rows': ([{'command': command[:60], 'numbers': numbers[:15], 'at': time.time()}] + [r for r in saved if time.time() - r.get('at', 0) <= KEEP])[:3]}, db_path)


PLACE = {1: 'modati|modatidi|first|okato|okatodi|1', 2: 'second|rendo|rendodi|rendava|2', 3: 'third|moodo|moododi|mudo|3', 4: 'fourth|nalugo|nalugodi|4', 5: 'fifth|aido|aidodi|5'}
_NTH = re.compile(r'(?:aa\s+)?(?:(' + ')|('.join(PLACE.values()) + r'))\s*(?:di|vadi|one|dani)?(?:\s+(?:chupinchu|cheppu|enti|gurinchi cheppu|details|motham|chudali|open))*\s*[.?!]*', re.I)
_LAST = re.compile(r'(?:aa\s+)?(?:chivari|last)\s*(?:di|one)?(?:\s+(?:chupinchu|cheppu|enti))*\s*[.?!]*', re.I)
_THAT = re.compile(r'(?:adi|aa di|daani|dani|idi)\s+(?:enti|emiti|cheppu|chupinchu|gurinchi cheppu|motham|motham cheppu|motham chupinchu|details|inka cheppu)\s*[.?!]*', re.I)
_YES = re.compile(r'(?:avunu|avnu|aunu|yes|ha|haa|ok|okay|sare|sari|ok chey(?:e|yi|i)?|chey(?:e|yi|i)?|cheyandi|ok sare)\s*[.!]*', re.I)
_NO = re.compile(r'(?:v[ao]d+h?u|no|kaadu|cancel|aapu)\s*[.!]*', re.I)


def _open(number, command):
    head = command.split()[0]
    return f'/view {number}' if head in ('/list', '/view', '/decide', '/drafts', '/approve', '/reject', '/autoapprove') else f'/pack {number}'


def refer(text, db_path=None):
    """What a short word refers to: ('do', command) for the yes he owes, ('ask', command), ('no', text) or None."""
    said = ' '.join(str(text or '').split())
    if _get(YES_KEY, db_path):
        if _YES.fullmatch(said):
            command = take(None, db_path)
            return ('do', command) if command else None
        if _NO.fullmatch(said):
            forget_yes(db_path)
            return 'no', 'Sari, emi marchaledu.\nNext: /today'
    rows = _get(KEY, db_path).get('rows') or []
    if not rows:
        return None
    listed = next((row for row in rows if row['numbers']), None)
    match = _NTH.fullmatch(said)
    if match and listed:
        place = next(n for n, found in enumerate(match.groups(), 1) if found)
        if place <= len(listed['numbers']):
            return 'ask', _open(listed['numbers'][place - 1], listed['command'])
        return 'no', f"Aa list lo {len(listed['numbers'])} matrame unnayi.\nNext: {listed['command']}"
    if _LAST.fullmatch(said) and listed:
        return 'ask', _open(listed['numbers'][-1], listed['command'])
    if _THAT.fullmatch(said):
        if len(rows[0]['numbers']) == 1:
            return 'ask', _open(rows[0]['numbers'][0], rows[0]['command'])
        return 'ask', rows[0]['command']
    return None


# ---- the robot's own buttons -----------------------------------------------------------------------------------------------------
KEYS = 'phone_keys'


def offer(keyboard, db_path=None):
    """Remember the words on the buttons under the writing line: Telegram sends them back like something he typed."""
    rows = keyboard.get('keyboard') if isinstance(keyboard, dict) else keyboard
    labels = [str(item.get('text', '') if isinstance(item, dict) else item).strip() for row in rows or () if isinstance(rows, list) for item in (row if isinstance(row, (list, tuple)) else [row])]
    if labels:
        import telegram_inbox as inbox
        try:
            old = json.loads(inbox.get_state(KEYS, '[]', db_path) or '[]')
        except ValueError:
            old = []
        inbox.set_state(KEYS, json.dumps(list(dict.fromkeys(labels + [x for x in old if isinstance(x, str)]))[:80]), db_path)


def is_button(text, db_path=None):
    """True for the words of a button (it begins with a sign, or the robot has offered it): never read as a sentence."""
    said = str(text or '').strip()
    if not said:
        return False
    if not (said[0].isalnum() or said[0] in '/#"\'(<@+-'):
        return True
    import telegram_inbox as inbox
    try:
        return said in json.loads(inbox.get_state(KEYS, '[]', db_path) or '[]')
    except ValueError:
        return False


# ---- several questions -----------------------------------------------------------------------------------------------------------
_CUT = re.compile(r'\?+\s*|\s*(?:,|;|\.\s|\n|\bmariyu\b|\band\b|\balage\b|\bplus\b)\s*', re.I)


def several(text):
    """[(his words, command)] when the message holds two to four different questions that are all understood; else []."""
    import phone_reader
    import phone_words
    if str(text or '').lstrip().startswith('/') or len(str(text or '')) > 240 or phone_reader.NOT_MINE.search(re.sub(r'[\n]', ' ', str(text or ''))):
        return []
    parts = [part.strip(' .!') for part in _CUT.split(str(text or '')) if part and part.strip(' .!')]
    if not 2 <= len(parts) <= 4:
        return []
    found = []
    for part in parts:
        meant = phone_words.route(part)
        meant = ('ask', meant) if isinstance(meant, str) else phone_reader.read(part)
        if not meant or meant[0] != 'ask':
            return []
        if meant[1] not in [command for _part, command in found]:
            found.append((part, meant[1]))
    return found if len(found) > 1 else []


def short_line(messages):
    """The one or two facts of an answer that belong behind a question (no heading, no Next line)."""
    lines = [line.strip() for text in messages for line in str(text).split('\n') if line.strip() and not line.startswith('Next:')]
    if len(lines) > 1 and not re.search(r'\d', lines[0]) and len(lines[0]) < 45:
        lines = lines[1:]
    out = lines[0] if lines else 'answer raaledu'
    if len(out) < 32 and len(lines) > 1 and not out.endswith(':'):
        out += ' · ' + lines[1]
    return out.rstrip(':')[:150].rstrip()
