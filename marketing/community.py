"""CXLE-1/2: drafts the OWNER posts or sends by hand — the robot never posts in communities, never sends
email, never sends private messages.

  community  3 helpful answer drafts per week (Sunday), one per place: Reddit, Quora, Facebook group.
             Helpful first. A link only where the place normally allows one (Quora, with disclosure);
             Reddit / Facebook drafts carry no link and no product pitch.
  email      one short update per newly listed pack for the shop's Gumroad followers (people who took a
             free sample follow the shop); the owner pastes it into Gumroad's update/post box.
  affiliate  docs/AFFILIATE-TENGLISH.md; the owner turns Gumroad's affiliate feature on, then /affiliate done.
No web scraping: questions come from the product's own topic and files.
"""
import datetime as dt
import json
import re
from pathlib import Path

import gumroad_autolist as auto

PLACES = (
    {'id': 'reddit', 'name': 'Reddit (topic subreddit)', 'links': False,
     'rule': 'Subreddit rules first chadavandi; link/product pettakandi, help matrame.'},
    {'id': 'quora', 'name': 'Quora', 'links': True,
     'rule': 'Quora lo relevant link ok, "I made this" ani cheppali.'},
    {'id': 'facebook', 'name': 'Facebook group', 'links': False,
     'rule': 'Group rules allow chesthene post; link vaddu, admin permission lekunda promotion vaddu.'},
)
OFF_LIMITS = re.compile(r'recipe|food|meal|cook|fish|aqua', re.I)

# T5-L-1: honest, complete answers written once by hand (community_answers.json): a direct first line, the steps, one example and
# where the advice stops. Each is offered once; no "it worked for me" from a robot, no series of near copies.
FAMILIES = (('money', r'sheet|budget|debt|sinking|fund|finance|couple|bill|saving'),
            ('business', r'business|log|freelan|invoice|expense|tax|client'), ('resume', r'resume|cv\b|cover letter|job'),
            ('notion', r'notion|dashboard|workspace'),
            ('planner', r'planner|habit|study|teacher|student|fitness|baby|event|chore|focus|time|wedding'))
ANSWERS = Path(__file__).resolve().parent.parent / 'community_answers.json'


def family(fmt):
    """(topic, [(question, answer)]) for a product's kind or title."""
    text = str(fmt or '')
    name = next((n for n, pattern in FAMILIES if re.search(pattern, text, re.I)), 'organizing')
    return name, [(a['question'], a['answer']) for a in json.loads(ANSWERS.read_text(encoding='utf-8')) if a['topic'] == name]


def used_questions(db_path=None, but=None):
    """Questions already offered to the owner in any week (the draft in place `but` = (week, slot) is being rewritten)."""
    with auto.connect(db_path) as conn:
        schema(conn)
        weekly = {q for w, n, q in conn.execute('SELECT week,slot,question FROM community_drafts') if (w, n) != but}
    return weekly | set((auto.get(DAILY_KEY, {}, db_path) or {}).get('given', []))


# ---- U5-J: one answer a day ---------------------------------------------------------------------------
DAILY_KEY = 'community_daily'
RULES = Path(__file__).resolve().parent / 'community_rules.json'      # places whose public rules were read, with address and date


def place_for(topic, number=0):
    """A place whose rules we read, for this topic; the general places when none fits."""
    rows = json.loads(RULES.read_text(encoding='utf-8')) if RULES.is_file() else []
    fits = [r for r in rows if topic in r['topics']]
    return fits[number % len(fits)] if fits else None


def daily(db_path=None, now=None):
    """Today's answer (the same one all day): a weekly draft nobody has seen yet, else the next answer of the file. After all of
    them were given once, None."""
    state = auto.get(DAILY_KEY, {}, db_path) or {}
    given, day = list(state.get('given', [])), auto.local_day(now)
    rows = json.loads(ANSWERS.read_text(encoding='utf-8'))
    by_question = {r['question']: r for r in rows}
    if state.get('day') == day and state.get('question') in by_question:
        return _daily_text(by_question[state['question']], len(given), len(rows), db_path)
    weekly = [r['question'] for r in community_rows(db_path)]
    last = by_question[given[-1]]['topic'] if given and given[-1] in by_question else ''
    used = used_questions(db_path)
    fresh = [q for q in weekly if q not in given and q in by_question]
    rest = [r['question'] for r in rows if r['question'] not in used]
    rest.sort(key=lambda q: by_question[q]['topic'] == last)         # not the same topic two days in a row
    question = next(iter(fresh + rest), None)
    if question is None:
        return None
    given.append(question)
    auto.put(DAILY_KEY, {'day': day, 'question': question, 'given': given}, db_path)
    return _daily_text(by_question[question], len(given), len(rows), db_path)


def _daily_text(row, number, total, db_path=None):
    """{'answer': the text to copy, 'place', 'url', 'rule', 'number', 'total'}; our free page only where a link is allowed
    and only when that page is online, always with the open note that it is ours."""
    import partners
    place = place_for(row['topic'], number)
    answer = row['answer']
    if place and place['links_allowed'] == 'yes':
        url = partners.free_url(row['page'], db_path)
        if url in (auto.get(partners.ONLINE, {}, db_path) or {}).get('urls', []):
            answer += '\n\nDisclosure: this free page is from my own small shop, no sign-up needed: ' + url
    return dict(question=row['question'], answer=_safe(answer), place=place['place'] if place else PLACES[0]['name'], url=place['url'] if place else '',
                rule=place['rule_te'] if place else PLACES[0]['rule'], number=number, total=total)


def schema(conn):
    conn.execute('CREATE TABLE IF NOT EXISTS community_drafts (week TEXT NOT NULL, slot INTEGER NOT NULL, place TEXT NOT NULL, '
                 'aid INTEGER NOT NULL, question TEXT NOT NULL, answer TEXT NOT NULL, link_allowed INTEGER NOT NULL, '
                 'PRIMARY KEY(week,slot))')
    conn.execute('CREATE TABLE IF NOT EXISTS email_drafts (aid INTEGER PRIMARY KEY, day TEXT NOT NULL, subject TEXT NOT NULL, '
                 'body TEXT NOT NULL)')


def week_of(now=None):
    day = dt.date.fromisoformat(auto.local_day(now))
    return (day - dt.timedelta(days=(day.weekday() + 1) % 7)).isoformat()   # the Sunday that starts the week


def _safe(text):
    import secret_guard
    import sell_ready
    if sell_ready.check_money_text(text) or secret_guard.scan_text(text):
        raise ValueError('draft has money or private data')
    return text


def community_draft(slot, product, fmt, week, db_path=None, about_product=True):
    """One answer draft for PLACES[slot-1] about the product's topic; None when every answer of the topic was already used."""
    import selltest_site
    import tg_listed
    place = PLACES[(slot - 1) % len(PLACES)]
    name, questions = family(fmt)
    used = used_questions(db_path, (week, slot))
    question, answer = next(((q, a) for q, a in questions if q not in used), (None, None))
    if question is None:
        return None
    if place['links'] and about_product:
        row = tg_listed.get_listed(int(product['id']), db_path)
        if row:
            import gumroad_samples
            target = gumroad_samples.lead_link(int(product['id']), db_path) or row['url']
            answer += ('\n\nDisclosure: I made a ready-made version, ' + row['title'] + ', if you prefer not to build it '
                       'yourself: ' + selltest_site.tracked_link(target, 'community'))
    return place, question, _safe(answer)


def make_community(slot, products, db_path=None, now=None, formats=None):
    """Save draft number `slot` (1-3) of this week. Returns the saved row or None when nothing fits."""
    week = week_of(now)
    usable = [p for p in products if not OFF_LIMITS.search(str((formats or {}).get(p['id'], '')) + ' ' + str(p.get('title', '')))]
    if not usable:
        return None
    first = (slot - 1) % len(usable)
    draft = product = None
    for product in usable[first:] + usable[:first]:      # another product's topic when this one has no new answer left
        draft = community_draft(slot, product, str((formats or {}).get(product['id'], '')) + ' ' + str(product.get('title', '')), week, db_path)
        if draft:
            break
    else:                                                # general topics everybody asks about; then no product link at all
        product = usable[first]
        draft = next((d for d in (community_draft(slot, product, topic, week, db_path, False) for topic in ('organizing', 'planner')) if d), None)
    if not draft:
        return None
    place, question, answer = draft
    with auto.connect(db_path) as conn:
        schema(conn)
        conn.execute('INSERT OR REPLACE INTO community_drafts VALUES(?,?,?,?,?,?,?)',
                     (week, slot, place['id'], int(product['id']), question, answer, int(place['links'])))
    return {'week': week, 'slot': slot, 'place': place['id'], 'question': question, 'answer': answer}


def community_rows(db_path=None, week=None):
    with auto.connect(db_path) as conn:
        schema(conn)
        if week is None:
            row = conn.execute('SELECT MAX(week) FROM community_drafts').fetchone()
            week = row[0]
        rows = conn.execute('SELECT week,slot,place,aid,question,answer,link_allowed FROM community_drafts WHERE week=? '
                            'ORDER BY slot', (week,)).fetchall()
    return [dict(zip(('week', 'slot', 'place', 'aid', 'question', 'answer', 'link_allowed'), r)) for r in rows]


def community_text(row):
    place = next(p for p in PLACES if p['id'] == row['place'])
    return (f"COMMUNITY DRAFT {row['slot']}/3 — {place['name']} (meeru post cheyandi)\n"
            f"Rule: {place['rule']}\nQuestion: {row['question']}\n\n{row['answer']}")


# ---- email followers ----------------------------------------------------------------------------------
def has_followers(db_path=None):
    """Followers come from free samples: at least one free sample listed in the shop."""
    import gumroad_samples
    return bool(gumroad_samples.rows(db_path))


def make_email(product, pack_dir, db_path=None, now=None):
    import gumroad_samples
    import pin_ready
    import selltest_site
    import tg_listed
    row = tg_listed.get_listed(int(product['id']), db_path)
    if not row:
        return None
    listing = pin_ready.read_listing(pack_dir) if pack_dir else {}
    items = pin_ready.buyer_items(listing, 4) if listing else []
    steps = pin_ready.use_steps(listing) if listing else []
    sample = gumroad_samples.lead_link(int(product['id']), db_path)
    link = selltest_site.tracked_link(sample or row['url'], 'email')
    subject = 'New: ' + row['title']
    body = '\n'.join(['Hi, thank you for following the shop.', '',
                      'A new pack is ready: ' + row['title'] + '.']
                     + (['What is inside:'] + ['- ' + i for i in items] if items else [])
                     + (['', 'A quick way to start: ' + steps[0] + '.'] if steps else [])
                     + ['', ('Try the free sample first: ' if sample else 'See the previews and file list: ') + link,
                        '', 'Thank you for reading. Reply any time if a page is unclear.'])
    _safe(subject + '\n' + body)
    with auto.connect(db_path) as conn:
        schema(conn)
        conn.execute('INSERT OR REPLACE INTO email_drafts VALUES(?,?,?,?)', (int(product['id']), auto.local_day(now), subject, body))
    return {'aid': int(product['id']), 'subject': subject, 'body': body}


def email_rows(db_path=None, limit=3):
    with auto.connect(db_path) as conn:
        schema(conn)
        rows = conn.execute('SELECT aid,day,subject,body FROM email_drafts ORDER BY day DESC,aid DESC LIMIT ?', (limit,)).fetchall()
    return [dict(zip(('aid', 'day', 'subject', 'body'), r)) for r in rows]


def email_text(row):
    return (f"EMAIL UPDATE DRAFT — Pack #{row['aid']} (Gumroad → Emails/Posts → followers; meere send cheyandi)\n"
            f"Subject: {row['subject']}\n\n{row['body']}")


# ---- affiliate ----------------------------------------------------------------------------------------
AFFILIATE_KEY = 'affiliate_owner_done'


def affiliate_done(db_path=None):
    return auto.get(AFFILIATE_KEY, False, db_path) is True


def set_affiliate_done(done, db_path=None):
    auto.put(AFFILIATE_KEY, bool(done), db_path)
    return affiliate_done(db_path)
