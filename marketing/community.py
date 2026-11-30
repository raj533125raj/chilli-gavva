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
import re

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

FAMILIES = {
    'money': (r'sheet|budget|debt|sinking|fund|finance|business|log|freelan|couple|bill', [
        ('How do I start tracking my monthly spending without getting overwhelmed?',
         ['Start with one month and only three columns: date, what it was for, and how much.',
          'Write every spend for seven days before you change anything; awareness comes first.',
          'At the end of the week group the rows into a few categories and look for one easy change.',
          'Keep the sheet where you see it daily, and update it at the same time each evening.']),
        ('What is a simple way to see where my money goes each month?',
         ['List fixed bills first, then the things that change from month to month.',
          'Give every row one category so you can total each category at month end.',
          'Compare two months side by side instead of judging one month alone.',
          'Pick a single category to adjust next month and keep the rest the same.']),
        ('How can I keep a spreadsheet budget going after the first week?',
         ['Make updating tiny: two minutes, same time every day.',
          'Use a status or category drop-down so you never type the same words twice.',
          'Let formulas do the totals so the sheet stays quick to update.',
          'Review once a week, not every day, so it stays a habit and not a chore.'])]),
    'planner': (r'planner|habit|adhd|study|teacher|fitness|baby|event|chore|focus|time', [
        ('How do I plan my week when my days keep changing?',
         ['Plan only three must-do items per day and keep the rest as a flexible list.',
          'Block time for those three first, then fill the gaps.',
          'Leave one empty slot each day for things that run late.',
          'On Sunday move unfinished items forward instead of rewriting the whole plan.']),
        ('What helps me actually use a planner every day?',
         ['Keep it open on your desk or as the first page on your tablet.',
          'Use one page per day and stop when the page is full.',
          'Tick things off right away; the small win keeps you coming back.',
          'If you skip a day, just start on today\'s page; no catching up needed.']),
        ('How can I build a habit without tracking too many things?',
         ['Track two or three habits at most at the start.',
          'Mark each day with a simple tick so it takes seconds.',
          'Look at the week as a whole; one missed day is normal.',
          'Add a new habit only after the first ones feel easy.'])]),
    'resume': (r'resume|cv|cover', [
        ('How do I make my resume easier to read for a recruiter?',
         ['Put your most relevant role and skills in the top third of the first page.',
          'Use short bullet points that start with an action word.',
          'Keep one clear font and consistent spacing for every section.',
          'Save a copy as PDF before you send it so the layout stays the same.'])]),
    'notion': (r'notion|dashboard|workspace', [
        ('How should I set up a simple Notion workspace for daily tasks?',
         ['Start with one task list and one notes page; add more pages only when you need them.',
          'Use a status property (to do, doing, done) instead of many separate lists.',
          'Make one view for today and one for everything else.',
          'Review and archive finished items once a week so the list stays short.'])]),
}
DEFAULT = ('organizing', [
    ('How do I get organised when I do not know where to start?',
     ['Pick one area only, for example your desk or your weekly tasks.',
      'Write down everything in that area on one page before sorting it.',
      'Sort into three groups: do now, plan later, let go.',
      'Repeat for the next area only after the first one feels calm.'])])


def family(fmt):
    text = str(fmt or '')
    for name, (pattern, questions) in FAMILIES.items():
        if re.search(pattern, text, re.I):
            return name, questions
    return DEFAULT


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


def community_draft(slot, product, fmt, week, db_path=None):
    """One answer draft for PLACES[slot-1] about the product's topic."""
    import selltest_site
    import tg_listed
    place = PLACES[(slot - 1) % len(PLACES)]
    name, questions = family(fmt)
    question, steps = questions[(int(week.replace('-', '')) + slot) % len(questions)]
    lines = [f'{n}. {s}' for n, s in enumerate(steps, 1)]
    answer = '\n'.join(['What worked for me:'] + lines + ['Small and steady beats a perfect system.'])
    if place['links']:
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
    product = usable[(slot - 1) % len(usable)]
    place, question, answer = community_draft(slot, product, (formats or {}).get(product['id']), week, db_path)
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
