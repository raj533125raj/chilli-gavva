"""phone_edge.py - the last place an answer passes before it reaches the owner's phone.

While one message of the owner is answered, every plain text for him is collected here. Then he gets ONE card: at most four lines and one Next
line that works. Nothing is thrown away: what does not fit waits behind the button "Inka" for a day. Files, pictures and messages with their
own buttons go out at once, and texts that he has to copy (COPY) are never cut or joined.
Automatic messages do not come here (message_diet).
"""
import contextvars
import json
import re
import time

LINES, ROOM = 4, 480                 # lines above the Next line; letters of one card (about ten rows on a phone)
KEY, KEEP = 'phone_rest', 24 * 3600
BUTTON, PRESS = '➕ Inka chupinchu', 'p:more'
ASK = re.compile(r'(?:➕\s*)?(?:inka(?:\s+chupinchu)?|migilin(?:a)?di(?:\s+chupinchu)?|motham\s+chupinchu)(?:\s*\(\d+\))?\s*[.!?]*', re.I)
# These parts write texts that he copies somewhere else: sent exactly as they are.
COPY = {'tg_listnext', 'tg_upload', 'tg_kits', 'tg_seokit', 'tg_order', 'tg_orders', 'tg_partners', 'tg_question', 'tg_reviews', 'tg_community', 'tg_books',
        'tg_today', 'tg_insta', 'tg_week', 'tg_shorts', 'tg_youtube', 'tg_drafts', 'tg_buyer', 'tg_accounts', 'tg_paper', 'tg_golive', 'tg_todo', 'tg_india', 'tg_posts'}
WITH_NUMBER = {'tg_sell'}             # "/sell" is a list to read, "/sell 12" are the fields to copy
NOTE = re.compile(r'\(answered \d+ messages\)')
TO_READ = {'/accounts', '/books', '/orders', '/paper', '/shorts', '/youtube'}          # the bare command of these parts is a list to read, nothing to paste
_NOW = contextvars.ContextVar('phone_answer', default=None)


class Answer:
    def __init__(self, words, send, db_path=None, products_dir=None):
        self.words, self.send, self.db, self.products = str(words or ''), send, db_path, products_dir
        self.part, self.texts, self.copies, self.kept, self.shown, self.asked = '', [], 0, [], [], None

    def copied(self):
        if self.words.strip().lower().split('@')[0] in TO_READ:
            return False
        return self.part in COPY or self.part in WITH_NUMBER and bool(re.search(r'\d', self.words))

    def text(self, value, buttons=None, keyboard=None):
        """Take one outgoing text. True = accepted (it goes out when the answer is complete)."""
        if len(self.shown) < 20:
            self.shown.append(str(value)[:1500])
        if buttons:                                       # a card with its own buttons is a message of its own
            self.finish()
            if short(value):
                return self.send(fix_next(value, self), buttons, None)
            body, step = split(value)
            first, rest = page(known_first(body))
            if rest:
                save({'lines': rest, 'next': step}, self.db)
            return self.send(fix_next('\n'.join(first + [step or 'Next: button nokkandi']), self), buttons + (markup(rest, None)[0] or []), None)
        if self.copied():
            self.finish()
            self.copies += 1
            if self.copies > 3:                           # seventeen fields at once are a wall: three, then the button
                self.kept.append(str(value))
                return True
            return self.send(fix_next(value, self), None, keyboard)
        import phone_easy
        from owner_private import OwnerPrivateText
        if isinstance(value, OwnerPrivateText):
            import phone_numbers
            value = phone_numbers.say(value)
        self.texts.append((phone_easy.say(value), keyboard))      # before the marks go: the spoken words are found by the whole line
        return True

    def close(self):
        """The answer is complete."""
        sent = self.finish()
        if len(self.kept) == 1:                           # one more message is no wall
            return self.send(fix_next(self.kept[0], self), None, None)
        if self.kept:
            save({'texts': self.kept}, self.db)
            self.send(f'Inka {len(self.kept)} copy cheyalsina bhagalu unnayi.\nNext: "{BUTTON}" nokkandi', [[(BUTTON, PRESS)]], None)
        return sent

    def finish(self):
        texts, self.texts = self.texts, []
        if not texts:
            return None
        keyboard = next((k for _t, k in reversed(texts) if k is not None), None)
        if len(texts) == 1 and short(texts[0][0]):
            return self.send(fix_next(texts[0][0], self), self.family() if keyboard is None else None, keyboard)
        from owner_private import OwnerPrivateText
        private = any(isinstance(t, OwnerPrivateText) for t, _k in texts)
        lines, step = [], ''
        for value, _k in texts:
            body, found = split(value)
            step = found or step
            lines += [line for line in body if line not in lines]
        step = step or 'Next: ' + last_command(lines)
        note = next((m.group(0) for line in lines if (m := NOTE.search(line))), '')
        if note:                                          # "answered 2 messages" stays on the card he sees
            lines = [line for line in (NOTE.sub('', line).strip() for line in lines) if line]
            lines[0] += ' ' + note
        first, rest = page(known_first(lines))
        value = fix_next('\n'.join(first + [step]), self)
        if rest:
            save({'lines': rest, 'next': split(value)[1], 'private': private}, self.db)
        found, keyboard = markup(rest, keyboard)
        if keyboard is None:
            found = (found or []) + (self.family() or []) or None
        return self.send(OwnerPrivateText(value) if private else value, found, keyboard)

    def family(self):
        """The relatives of a head command as buttons (only for the bare command: "/week 3" already is a step deeper)."""
        import phone_family
        words = self.words.strip().lower().split('@')[0]
        return phone_family.buttons(words)


def markup(rest, keyboard):
    """(buttons, keyboard): the way to the rest; an answer that brings its own keyboard gets one more key."""
    if not rest:
        return None, keyboard
    label = f'{BUTTON} ({pages(rest)})'
    if isinstance(keyboard, list):
        return None, keyboard + [[BUTTON]]
    if isinstance(keyboard, dict) and isinstance(keyboard.get('inline_keyboard'), list):
        return None, dict(keyboard, inline_keyboard=keyboard['inline_keyboard'] + [[{'text': label, 'callback_data': PRESS}]])
    if keyboard is not None:                              # "remove the keyboard" cannot carry a button: the word works too
        return None, keyboard
    return [[(label, PRESS)]], None


def last_command(lines):
    """An answer without a Next line often names the command itself: that is the step."""
    found = re.findall(r'(?<![\w/.:])/[a-z][a-z0-9_]*(?: \d+)?', lines[-1]) if lines else []
    return found[-1] if found else '/today'


def waiting(db_path=None):
    """Everything that still waits behind the button, as one text."""
    out, card = [], more(db_path)
    while card:
        out.append(card[0])
        card = more(db_path) if card[1] else None
    return '\n'.join(out)


def short(text):
    lines = [line for line in str(text).split('\n') if line.strip()]
    return len(lines) <= LINES + 1 and not any(len(items(line)) > 1 for line in lines if not line.startswith('Next:')) and len(text) <= ROOM + 120 and not re.search(r'\*[^*\n]+\*|`', text) and any(line.startswith('Next:') for line in lines)


def split(text):
    """(lines without marks and empty rows, the last Next line)."""
    body, step = [], ''
    for line in str(text).split('\n'):
        line = re.sub(r'\*([^*\n]+)\*', r'\1', line).replace('`', '').rstrip()
        if line.lstrip().startswith('Next:'):
            step = line.strip()
        elif line.strip() and not re.fullmatch(r'[\s\-=_–—·.]+', line):
            body += pieces(line.strip())
    return body, step


WIDE = 64                            # letters of one list row: two rows on a phone, readable with weak eyes


def items(line):
    """A list that was pressed into one long line ("Head: a · b · c", "a; b; c"): short rows again, no item cut in two."""
    if len(line) <= 90 or '→' in line or 'http' in line or re.match(r'\d+\. ', line):      # a way to click, a link, one numbered answer
        return [line]
    mark = ' · ' if ' · ' in line else next((m for m in ('; ', ', ') if line.count(m) >= 3 and '(' not in line), '')
    if not mark:
        return [line]
    head = re.match(r'[^:·;,]{2,40}:\s+', line)
    if head and re.search(r':(?:\s|$)', line[head.end():]):
        head = None                                       # "Built: 0 · Ready: 40" are facts of their own, not a list under one heading
    rows, row = [head.group(0).strip()] if head else [], ''
    for item in line[head.end() if head else 0:].split(mark):
        if row and len(row) + len(mark) + len(item) > WIDE:
            rows.append(row)
            row = ''
        row = row + mark + item if row else item
    return rows + [row]


def pieces(line, room=ROOM):
    """A line that is a list or longer than a card, cut where an item or a sentence ends."""
    rows = items(line)
    if len(rows) > 1:
        return [part for row in rows for part in pieces(row, room)]
    out = []
    while len(line) > room:
        at = max(line.rfind(mark, room // 3, room) for mark in (' · ', '. ', '; ', ', '))
        at = at if at > 0 else line.rfind(' ', room // 3, room)
        if at <= 0:                                       # one endless word (an address) stays whole
            break
        out.append(line[:at + 1].rstrip(' ·'))
        line = line[at + 1:].lstrip(' ·')
    return out + [line]


def known_first(lines):
    """What the robot does not know is no news: such lines go behind the others (the heading keeps its place)."""
    dark = [line for line in lines[1:] if re.search(r'(?i)\bunknown\b|teliyadu|record ledu', line) and not re.search(r'\d', line)]
    return lines[:1] + [line for line in lines[1:] if line not in dark] + dark


def page(lines):
    first, size = [], 0
    for line in lines:
        if first and (len(first) >= LINES or size + len(line) > ROOM):
            break
        first.append(line)
        size += len(line)
    return first, lines[len(first):]


def pages(lines):
    count = 0
    while lines:
        _first, lines = page(lines)
        count += 1
    return count


# ---- the rest ------------------------------------------------------------------------------------------------------------------
def save(rest, db_path=None):
    import telegram_inbox as inbox
    inbox.set_state(KEY, json.dumps(dict(rest, at=time.time())) if rest else '', db_path)


def more(db_path=None):
    """The next card of the last long answer: (text, buttons), or None when nothing waits."""
    import telegram_inbox as inbox
    try:
        saved = json.loads(inbox.get_state(KEY, '', db_path) or '{}')
        if saved.get('texts') and 0 <= time.time() - float(saved['at']) <= KEEP:
            text, rest = str(saved['texts'][0]), saved['texts'][1:]
            save({'texts': rest} if rest else None, db_path)
            return text, [[(f'{BUTTON} ({len(rest)})', PRESS)]] if rest else None
        lines, fresh = list(saved['lines']), 0 <= time.time() - float(saved['at']) <= KEEP
    except (ValueError, TypeError, KeyError, AttributeError):
        return None
    if not fresh or not lines:
        return None
    first, rest = page(lines)
    save(dict(saved, lines=rest) if rest else None, db_path)
    text = '\n'.join(first + [saved.get('next') or 'Next: /today'])
    if saved.get('private'):
        from owner_private import OwnerPrivateText
        text = OwnerPrivateText(text)
    return text, markup(rest, None)[0]


# ---- one Next line that works --------------------------------------------------------------------------------------------------
def fix_next(text, answer=None):
    try:
        import phone_next
        return phone_next.repair(text, answer)
    except Exception as exc:                              # a repair that breaks never costs him the answer
        print(f'phone_next skipped: {type(exc).__name__}', flush=True)
        return text


# ---- used by telegram_inbox ----------------------------------------------------------------------------------------------------
def begin(words, send, db_path=None, products_dir=None):
    _NOW.set(Answer(words, send, db_path, products_dir))


def current():
    return _NOW.get()


def by(part):
    """The part (plugin) that is asked now."""
    if _NOW.get() is not None:
        _NOW.get().part = str(part or '').rsplit('.', 1)[-1]


def whole():
    """True while an answer is collected here, so nobody has to press lines together before."""
    return _NOW.get() is not None


def end():
    answer, _ = _NOW.get(), _NOW.set(None)
    if answer is None:
        return None
    try:
        import phone_ask
        import phone_next
        phone_ask.remember(answer.words if answer.words.startswith('/') else phone_next.command(answer.words), answer.shown, answer.db)
    except Exception as exc:                              # the memory is a comfort; the answer goes out without it
        print(f'phone memory skipped: {type(exc).__name__}', flush=True)
    sent = answer.close()
    try:
        import phone_outbox
        phone_outbox.done(answer.db)
    except Exception as exc:
        print(f'phone outbox skipped: {type(exc).__name__}', flush=True)
    if answer.asked:                                      # (update id, when he wrote): the measured waiting time, gate O3
        try:
            import phone_times
            phone_times.record(answer.asked[0], answer.asked[1], answer.db)
        except Exception as exc:
            print(f'phone time skipped: {type(exc).__name__}', flush=True)
    return sent
