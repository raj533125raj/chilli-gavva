"""Spoken owner wording, shared by template renderers and final transports."""
import re

REPLACEMENTS = {
    'udaharana': 'ila', 'udaharanalu': 'ila', 'udaharanaki': 'ila',
    'vivaralu': 'details', 'vivaram': 'details', 'vivarana': 'help',
    'prakaram': 'batti', 'sambandhinchina': 'gurinchi',
    'krupaya': 'please', 'dayachesi': 'please', 'gamaninchandi': 'Oka vishayam',
    'suchanalu': 'tips', 'suchana': 'tip', 'nirdharinchandi': 'check cheyandi',
    'paristhithi': 'status', 'sthithi': 'status', 'saramsham': 'summary',
    'jabita': 'list', 'nirnayam': 'decision', 'vijayavanthanga': 'baaga',
}
BANNED = re.compile(r'\b(' + '|'.join(REPLACEMENTS) + r')\b', re.I)


def clean(text):
    """Keep commands and facts; remove repeated sentences and fixed paired endings."""
    text = BANNED.sub(lambda match: REPLACEMENTS[match[0].lower()], str(text))
    text = re.sub(r'(Next:\s*/[\w]+(?:\s+[^;\n]+)?)\s+pampandi;\s*([^\n]+?)\s+chudandi\.',
                  r'\1 — \2 chudochu.', text, flags=re.I)
    rows, seen, next_seen = [], set(), False
    for line in text.splitlines():
        key = ' '.join(line.lower().split())
        if key and key in seen:
            continue
        if line.lstrip().startswith('Next:'):
            if next_seen:
                continue
            next_seen = True
        if key:
            seen.add(key)
        rows.append(line)
    return '\n'.join(rows)


def card(text, max_lines=5):
    """Fold adjacent short rows without dropping status facts or commands."""
    rows = [row for row in clean(text).splitlines() if row.strip()]
    while len(rows) > max_lines:
        candidates = [(len(rows[i])+len(rows[i+1]),i) for i in range(1,len(rows)-1)
                      if not rows[i+1].startswith('Next:')]
        if not candidates:
            candidates = [(len(rows[0])+len(rows[1]),0)]
        _, index = min(candidates)
        rows[index:index+2] = [rows[index]+' · '+rows[index+1]]
    return '\n'.join(rows)
