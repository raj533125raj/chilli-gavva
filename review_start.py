"""U5-I: the first 20 honest ratings. Twenty full copies for people who really want to try a pack.

We ask for an honest rating, good or bad. Never for stars, never for money, never from ourselves or friends. The owner
makes the free link in the shop and sends it; the robot keeps the list of copies (no names, only where they went) and
turns the answers into repairs for the lead (review_miner themes).
"""
import re

import gumroad_autolist as auto

GOAL, WAVE = 20, 10
BANNED = re.compile(r'\b(5|five)[- ]?stars?\b|\bgood (?:rating|review)\b|\bpositive (?:rating|review)\b|\bin exchange\b|\breward\b', re.I)

INVITE = ('Hello,\n\nI am looking for {left} people who would really use {what} and tell me honestly how it went. You get the full files free. '
          'Please use them for a week with your own things.\n\nAfter that I have four short questions. If you like, you can also leave a rating in the shop: an honest one, good or bad. '
          'You may also leave none. If you write about it, please say that your copy was free.\n\n{link}\n\nThank you,\nChilli Gavva')
FORM = ('Four short questions about {what} (one line each is enough):\n1. What did you want to do with it, and did it work?\n2. Where did you get stuck, or what was unclear?\n'
        '3. What is missing, or what did you not need?\n4. Which device and program did you use?\n\n'
        'If you like, leave an honest rating in the shop, good or bad: open your library there, choose the file, then "Reviews". It is fine if you do not.')
THANKS = ('Thank you for trying it and for being open. I have written down every point, and I will change what I can. Your files stay yours, '
          'and new versions of this pack are free for you.\n\nKind regards,\nChilli Gavva')
RULES = ('Copies ki dabbu, gift, discount emi ivvamu. Family, friends, mana sontha accounts vaddu. Stars adagoddu, honest ga ani matrame adagandi.')


def _schema(conn):
    conn.execute('CREATE TABLE IF NOT EXISTS review_copies (id INTEGER PRIMARY KEY, aid INTEGER NOT NULL, place TEXT NOT NULL, day TEXT NOT NULL, '
                 'answer TEXT, answer_day TEXT)')


def rows(db_path=None):
    with auto.connect(db_path) as conn:
        _schema(conn)
        return [dict(zip(('id', 'aid', 'place', 'day', 'answer', 'answer_day'), r))
                for r in conn.execute('SELECT id,aid,place,day,answer,answer_day FROM review_copies ORDER BY id')]


def title_of(aid, db_path=None):
    import tg_listed
    listed = tg_listed.get_listed(aid, db_path)
    return listed['title'] if listed else ''


def invite(aid, link, db_path=None):
    """(message, form) for a pack that is in the shop, else None. The link is the owner's own free link."""
    title = title_of(aid, db_path)
    if not title or not re.fullmatch(r'https://(?:[a-z0-9-]+\.)?gumroad\.com/l/[A-Za-z0-9_-]+(?:/[A-Za-z0-9]+)?', link or ''):
        return None
    left = min(WAVE, max(0, GOAL - len(rows(db_path))))
    if not left:
        return None
    return INVITE.format(left=left, what='"' + title + '"', link=link), FORM.format(what='"' + title + '"')


def sent(aid, count, place, db_path=None, now=None):
    """`count` copies went to one place (a group or a partner, never a person's name). At most GOAL in all, WAVE at a time."""
    have = rows(db_path)
    day = auto.local_day(now)
    today = sum(1 for r in have if r['day'] == day)
    count = min(int(count), GOAL - len(have), WAVE - today)
    if count < 1 or not title_of(aid, db_path):
        return 0
    with auto.connect(db_path) as conn:
        _schema(conn)
        conn.executemany('INSERT INTO review_copies(aid,place,day) VALUES(?,?,?)', [(aid, str(place).strip()[:60] or 'group', day)] * count)
    return count


def answered(aid, text, db_path=None, now=None):
    """Keep what one tester said; the themes become improvement tasks. Returns the themes, or None without an open copy."""
    import review_miner
    import secret_guard
    open_rows = [r for r in rows(db_path) if r['aid'] == aid and not r['answer']]
    if not open_rows:
        return None
    clean = secret_guard.scrub_text(str(text))[:1500]
    with auto.connect(db_path) as conn:
        conn.execute('UPDATE review_copies SET answer=?,answer_day=? WHERE id=?', (clean, auto.local_day(now), open_rows[0]['id']))
    review_miner.add_item('owner_question', aid, clean, db_path=db_path, now=now)
    review_miner.mine(db_path, now)
    return review_miner.themes_of(clean)


def repairs(db_path=None):
    """[(aid, theme, how many testers)] for the lead: the same problem named most often comes first."""
    import review_miner
    from collections import Counter
    count = Counter((r['aid'], theme) for r in rows(db_path) if r['answer'] for theme in review_miner.themes_of(r['answer']))
    return [(aid, theme, n) for (aid, theme), n in count.most_common()]


def card_text(db_path=None):
    have = rows(db_path)
    done = sum(1 for r in have if r['answer'])
    found = '; '.join(f'#{aid} {theme} ({n})' for aid, theme, n in repairs(db_path)[:3])
    return (f'First ratings: {len(have)}/{GOAL} free copies meeru ichincharu, {done} answers vachayi.\n'
            'Gumroad → Checkout → Discounts → New discount: okka product, 100, Limit quantity 10. Aa link copy cheyandi.\n'
            + RULES + (f'\nMarchalsinavi: {found}' if found else '') + '\nNext: /reviews start <Pack number> <free link>')
