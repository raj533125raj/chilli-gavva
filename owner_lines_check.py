"""CC-BIG-11 I-1: owner-facing Telegram lines must be spoken Tenglish (docs/OWNER-WORDS.md).

problems(text) -> short reasons for one owner reply / card:
  english-only   a line of 5+ plain words with no spoken Telugu word (commands, URLs, numbers and product nouns
                 like Pack, Draft, Store, Gumroad do not count as words)
  bookish        an old bookish Telugu word (owner_words.REPLACEMENTS: vivaralu, prakaram, krupaya ...)
  repeat         the same line twice in one message
scan_sources(paths) -> [(file, line_no, text, reason)] for string literals that hold an owner reply (a 'Next:'
line or a {'text': ...} reply), so a NEW English-only owner line fails the test before it reaches the phone.
"""
import ast
import re

TELUGU = {
    'cheyandi', 'chudandi', 'pampandi', 'nokkandi', 'undi', 'unnayi', 'unna', 'ledu', 'levu', 'ayyindi', 'ayyayi',
    'kaaledu', 'avvaledu', 'chesanu', 'chesaru', 'chestundi', 'chestanu', 'chestamu', 'kavali', 'ippudu', 'inka',
    'malli', 'roju', 'mee', 'meeru', 'meere', 'tho', 'lo', 'ki', 'ni', 'nunchi', 'tarvata', 'mundu', 'sari',
    'okkasari', 'okasari', 'marustayi', 'maradu', 'maaradu', 'emi', 'ee', 'aa', 'kotha', 'paata', 'ayithe', 'leda',
    'kuda', 'matrame', 'maatrame', 'chupistanu', 'chupinchu', 'teesesanu', 'teesestanu', 'pettandi', 'pettanu',
    'avutundi', 'avtundi', 'vastundi', 'vastaru', 'kontaru', 'chudaleru', 'kanipistundi', 'kanipinchatledu',
    'ayyaka', 'cheyali', 'cheyochu', 'chudochu', 'pampistanu', 'pampistundi', 'rojuki', 'rojulu', 'gantalu',
    'aagindi', 'aapu', 'okka', 'anni', 'enduku', 'ela', 'emiti', 'ayite', 'kosam', 'gurinchi', 'batti', 'laaga',
    'cheyyaledu', 'jaragaledu', 'jarugutondi', 'pattaledu', 'pattanivi', 'teesukoni', 'marchandi', 'adugadu',
    'chesi', 'chusi', 'unte', 'unnavi', 'waiting', 'dorakaledu', 'cheyyalekapoyindi', 'nammakanga', 'tayaru',
    'vachindi', 'vachaka', 'pampu', 'chesindi', 'chustanu', 'chestondi', 'cheppandi', 'migilindi', 'aipoyindi',
    'tappu', 'karanam', 'nunchi', 'sarlu', 'cheptondi', 'kaadu', 'virigindi', 'chadavaledu', 'podugu', 'daadapu',
    'kudaraledu', 'cheyadam', 'ivvandi', 'marchadu', 'cheyadu', 'ga', 'avtayi', 'cheyanu', 'untayi', 'cheyyadu', 'ivi', 'idi',
}
# Product / tool nouns the owner rule keeps in English; they are neither Telugu nor "English sentences".
NOUNS = {'pack', 'packs', 'draft', 'drafts', 'store', 'pin', 'pins', 'gumroad', 'telegram', 'github', 'pinterest',
         'google', 'search', 'console', 'website', 'site', 'channel', 'card', 'next', 'yes', 'no', 'ok', 'on', 'off'}
WORD = re.compile(r"[A-Za-z][A-Za-z'’-]*")


def _words(line):
    line = re.sub(r'https?://\S+', ' ', line)
    line = re.sub(r'(?<![\w])/[a-z][a-z0-9_]*', ' ', line)     # commands
    line = re.sub(r'#\d+|\b\d+\b|[A-Z_]{3,}', ' ', line)        # numbers, pack ids, ENV_NAMES
    return [w.lower().strip("'’-") for w in WORD.findall(line)]


def english_only(line):
    text = re.sub(r'^\s*Next:\s*', '', str(line or ''))
    if text.count('→') >= 2:
        return False   # an exact click path (Gumroad → Settings → ...) is the owner's step, not a sentence
    words = [w for w in _words(text) if w not in NOUNS]
    return len(words) >= 5 and not any(w in TELUGU for w in words)


def problems(text):
    import owner_words
    out, seen = [], set()
    for line in str(text or '').splitlines():
        if not line.strip():
            continue
        if english_only(line):
            out.append('english-only: ' + line.strip()[:80])
        bookish = owner_words.BANNED.search(line)
        if bookish:
            out.append('bookish: ' + bookish.group(0))
        key = ' '.join(line.lower().split())
        if key in seen:
            out.append('repeat: ' + line.strip()[:80])
        seen.add(key)
    return out


def _owner_strings(tree):
    """String constants (and f-string static parts joined) that are owner replies."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Dict):
            for key, value in zip(node.keys, node.values):
                if isinstance(key, ast.Constant) and key.value == 'text':
                    yield from _texts(value)
        elif isinstance(node, (ast.Constant, ast.JoinedStr)):
            for lineno, text in _texts(node):
                if 'Next:' in text:
                    yield lineno, text


def _texts(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        yield node.lineno, node.value
    elif isinstance(node, ast.JoinedStr):
        yield node.lineno, ''.join(v.value if isinstance(v, ast.Constant) else ' 1 ' for v in node.values)
    elif isinstance(node, ast.BinOp):
        for side in (node.left, node.right):
            yield from _texts(side)


def scan_sources(paths):
    found = []
    for path in paths:
        with open(path, encoding='utf-8') as handle:
            source = handle.read()
        seen = set()
        for lineno, text in _owner_strings(ast.parse(source)):
            if (lineno, text) in seen:
                continue
            seen.add((lineno, text))
            for line in text.splitlines():
                if english_only(line):
                    found.append((str(path), lineno, line.strip()[:90], 'english-only'))
                bookish = __import__('owner_words').BANNED.search(line)
                if bookish:
                    found.append((str(path), lineno, line.strip()[:90], 'bookish'))
    return found
