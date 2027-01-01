"""Lead, 1 January 2027: what he writes back under the card of the day.

He answered "1 and 3 vadhu total ga vadeliye / 2 nvvi chesiye" and "Present codes eme vadhu"; the robot took the 1 for Draft #1 and the
second one for /reject. The numbers of a list belong to that list. Only these are read here:
  "1 and 3 vaddu", "2 tarvata", "1 ayyindi", "2 nuvve chey"     the numbers of today's card
  "codes vaddu", "ivi vaddu"                                    a task of today by its name, or the step that is open
Everything else goes on to the other readers. A "no" can be taken back in /today list.
"""
import re

NO = r"(?:v[ao]d+h?u|oddu|v[ao]d+h?ileyy?[ei]?\w*|vad+h?[ei]liy\w*|vad+h?elis\w*|akkarl?edu|avasaram\s+ledu|skip|no)"
ROBOT = r"(?:n(?:u?v+|u)[uei]?|robot|meere|meeru|you)\s+(?:\w+\s+)?(?:che[sy]\w*|do)"
DONE = r"(?:ayy?i?poy?indi|ayyindi|ayindi|chesa(?:nu)?|chesesa(?:nu)?|done)"
LATER = r"(?:tarvata|taruvata|tarvatha|repu|later)"
MEANS = ((re.compile(rf'\b{ROBOT}\b', re.I), 'robot'), (re.compile(rf'\b{NO}\b', re.I), 'never'), (re.compile(rf'\b{DONE}\b', re.I), 'done'),
         (re.compile(rf'\b{LATER}\b', re.I), 'later'))
OTHER = re.compile(r'[/#@%]|https?:|\b(?:drafts?|packs?|products?\s+\d|percent|price|rs|rupees|dollars?|approve|reject|unlist)\b', re.I)
NUMBERS = re.compile(r'(?<![\w.])\d{1,2}(?:\s*(?:,|&|\+|and|mariyu|inka)\s*\d{1,2})*(?![\w.]*\d)', re.I)
FILL = {'ivi', 'idi', 'adi', 'avi', 'anni', 'ani', 'motham', 'total', 'ga', 'eme', 'emi', 'em', 'present', 'ippudu', 'naku', 'naaku', 'ee', 'aa', 'inka', 'please', 'asalu', 'kuda', 'andi', 'ok', 'sare', 'assalu'}


def _what(text):
    return next((what for pattern, what in MEANS if pattern.search(text)), '')


def numbered(text, most):
    """[(number, what)] when the whole message speaks about the numbers of a list with `most` rows; else []."""
    said = ' '.join(str(text or '').replace('\n', ' ; ').split())
    if not most or len(said) > 200 or OTHER.search(said):
        return []
    found = list(NUMBERS.finditer(said))
    if not found or _what(said[:found[0].start()]) or len(said[:found[0].start()].split()) > 3:
        return []
    out = []
    for place, match in enumerate(found):
        tail = said[match.end():found[place + 1].start() if place + 1 < len(found) else len(said)]
        what, numbers = _what(tail), [int(n) for n in re.findall(r'\d+', match[0])]
        if not what or any(not 1 <= n <= most for n in numbers) or len(tail.split()) > 9:
            return []
        out += [(n, what) for n in numbers]
    return out if len({n for n, _w in out}) == len(out) else []


def named(text, rows, current=None):
    """The open tasks he names together with a "no"; without any name the step that is open, when only filler words stand there."""
    said = ' '.join(str(text or '').lower().split()).strip(' .!')
    if len(said) > 80 or OTHER.search(said) or re.search(r'\d', said) or _what(said) != 'never':
        return []
    rest = [w for w in re.findall(r'[a-z]+', re.sub(rf'\b{NO}\b', ' ', said)) if w not in FILL]
    if not rest:
        return [current] if current else []
    stems = {w[:-1] if w.endswith('s') and len(w) > 4 else w for w in rest}
    hits = [r for r in rows if stems & {w.lower()[:-1] if w.lower().endswith('s') and len(w) > 4 else w.lower() for w in re.findall(r'[A-Za-z]{4,}', r['words'] + ' ' + r['key'].replace(':', ' '))}]
    return hits if len(hits) == 1 else []


def _no(row, db_path, now):
    import today_card as card
    card.remember(row['key'], db_path, never=True, words=row['words'])
    if row['key'] == 'newyear':
        import newyear_offer
        newyear_offer.say_no(db_path, now)


def _mine(row):
    """Why the robot cannot do this one alone, said plainly."""
    step = (row['steps'] or [{}])[0]
    if step.get('choices'):
        return 'mee okka nokku kavali (Start nokkandi)'
    return 'mee login kavali, robot cheyaledu. Vaddu ante ade number tho "vaddu" ani cheppandi'


def answer(text, db_path=None, now=None, products_dir=None):
    """The reply, or None when this message is not about the card of the day."""
    if not str(text or '').strip() or str(text).lstrip().startswith('/'):
        return None
    import today_card as card
    import today_tasks
    day, state = card._date(now).isoformat(), card.state(db_path)
    shown = next((p for p in (state.get('listed') or {}, state.get('plan') or {}) if p.get('day') == day), {})
    here = state.get('current') or {}
    if not shown.get('keys') and here.get('day') != day:
        return None
    asked = numbered(text, len(shown.get('keys') or []))
    if not asked and not re.search(rf'\b{NO}\b', str(text), re.I):
        return None
    rows = {r['key']: r for r in today_tasks.collect(db_path, now, products_dir)}
    lines = []
    if asked:
        for number, what in sorted(asked):
            key = shown['keys'][number - 1]
            row = rows.get(key)
            if row is None or row['done'] or card.memory(key, db_path).get('never'):
                lines.append(f'{number}. ippatike ayipoyindi ✅')
            elif what == 'never':
                _no(row, db_path, now)
                lines.append(f"{number}. {row['words']}: inka adaganu ✅")
            elif what == 'later':
                card.remember(key, db_path, rest=card._plus(now, 1))
                lines.append(f"{number}. {row['words']}: repu chepta")
            elif what == 'done':
                card.remember(key, db_path, words=row['words'], rest=card._plus(now, card.CHECK_REST))
                lines.append(f"{number}. {row['words']} ✅")
            else:
                lines.append(f"{number}. {row['words']}: {_mine(row)}")
    else:
        open_row = rows.get(here.get('key')) if here.get('day') == day else None
        chosen = named(text, [r for r in rows.values() if not r['done'] and not card.memory(r['key'], db_path).get('never')], open_row)
        if not chosen:
            return None
        for row in chosen:
            _no(row, db_path, now)
            lines.append(f"Sari, {row['words']}: inka adaganu ✅")
    if here.get('key') and card.memory(here['key'], db_path).get('never'):
        card.save(db_path, current={})
    return '\n'.join(lines + ['Next: /today (migilinavi), /today list (malli kavali ante)'])
