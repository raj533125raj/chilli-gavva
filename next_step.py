"""U6-D-1: one honest line at the end of a paid pack: which of our packs fits after this one.

The packs come first; this is one sentence and one link on the last page of the guide, on the Instructions tab and in
START-HERE.txt. Only a listed, paid, visible single pack for a DIFFERENT job is named. The choice is kept per pack, so the same
pack always builds the same files. Default OFF (/second on). Nothing here writes to the store.
"""
import re

import gumroad_autolist as auto

SWITCH, KEY, SOURCE = 'next_step_on', 'next_step_picks', 'pack'
# what a pack is for (first match wins) and which job usually comes after it
TOPICS = [('student', r'student|college|textbook'), ('study', r'study|semester|exam|assignment|flash ?card'),
          ('jobsearch', r'(?:job|application) .*(?:tracker|search)'), ('resume', r'resume|\bcv\b|cover letter'),
          ('setaside', r'set[- ]aside'), ('invoice', r'invoice|receipt book'), ('orders', r'order|inventory|client'),
          ('books', r'bookkeep|small business'), ('debt', r'debt|credit card|loan'), ('savings', r'saving|sinking fund'),
          ('event', r'event|wedding|party|travel'), ('home', r'home|repair|cleaning|household'), ('pet', r'\bpets?\b|\bdogs?\b'),
          ('budget', r'budget|bills'), ('expense', r'expense|subscription|mileage'), ('habit', r'habit|goal'),
          ('social', r'social|content'), ('planner', r'planner')]
AFTER = {'student': ('study', 'habit', 'budget'), 'study': ('student', 'habit', 'planner'), 'jobsearch': ('resume', 'budget', 'planner'),
         'resume': ('jobsearch', 'planner', 'budget'), 'setaside': ('invoice', 'orders', 'expense'), 'invoice': ('setaside', 'orders', 'expense'),
         'orders': ('invoice', 'books', 'setaside'), 'books': ('invoice', 'setaside', 'orders'), 'debt': ('budget', 'savings', 'expense'),
         'savings': ('budget', 'debt', 'expense'), 'event': ('budget', 'savings'), 'home': ('budget', 'planner', 'savings'),
         'pet': ('budget', 'expense'), 'budget': ('savings', 'debt', 'expense'), 'expense': ('budget', 'savings'),
         'habit': ('planner', 'study', 'budget'), 'social': ('orders', 'invoice', 'planner'), 'planner': ('habit', 'budget')}


def topic(title):
    return next((key for key, rx in TOPICS if re.search(rx, str(title or ''), re.I)), '')


def is_on(db_path=None):
    return auto.get(SWITCH, False, db_path) is True


def live(db_path=None, now=None):
    """{aid: (title, url)} of single paid packs a stranger can open today."""
    import gumroad_bundles
    import public_store
    import store_write
    hidden = {str(h.get('id')) for h in (auto.get(public_store.STATE_KEY, {}, db_path) or {}).get('hidden') or []}
    bundles, records = {r['aid'] for r in gumroad_bundles.rows(db_path)}, auto.records(db_path)
    return {aid: (title, str(records[aid].get('url') or '')) for aid, pid, title in store_write.targets(db_path, now)
            if aid not in bundles and pid not in hidden and str(records[aid].get('url') or '').startswith('https://')}


def pick(aid, title, db_path=None, now=None):
    """(pack number, title, url) of the next pack, or None. Kept while that pack stays listed."""
    packs, kept = live(db_path, now), auto.get(KEY, {}, db_path) or {}
    old = kept.get(str(aid))
    if old in packs and old != aid:
        return (old, *packs[old])
    mine = topic(title)
    for wanted in AFTER.get(mine, ()):
        found = sorted(n for n, (name, _u) in packs.items() if n != aid and topic(name) == wanted)
        if found:
            auto.put(KEY, dict(kept, **{str(aid): found[0]}), db_path)
            return (found[0], *packs[found[0]])
    return None


def link(url):
    """The product link with ONLY utm_source=pack, so it stays short enough to be typed from paper."""
    import utm
    from urllib.parse import urlsplit, urlunsplit
    parts = urlsplit(utm.product_url(url, 'site'))              # the canonical checks: https, a Gumroad product, no personal data
    return urlunsplit((parts.scheme, parts.netloc, parts.path, 'utm_source=' + SOURCE, ''))


def words(aid, title, db_path=None, now=None):
    """(sentence, link), or ('', '') when it is off, nothing fits, or anything is unclear. Never stops a build."""
    try:
        if not is_on(db_path):
            return '', ''
        found = pick(int(aid), title, db_path, now)
        return (f'When this works for you, the next one is: {" ".join(found[1].split())}.', link(found[2])) if found else ('', '')
    except Exception:
        return '', ''


def for_spec(spec, db_path=None):
    """The same for a builder: spec has approval_id and title."""
    spec = spec or {}
    return words(spec.get('approval_id'), spec.get('title') or spec.get('name') or '', db_path) if spec.get('approval_id') else ('', '')


def start_lines(folder_name, title, db_path=None):
    """The last lines of START-HERE.txt for a pack folder like '61-debt-payoff' ('' = nothing to add)."""
    number = re.match(r'(\d+)-', str(folder_name or ''))
    sentence, url = words(number.group(1), title, db_path) if number else ('', '')
    return f'\nNEXT\n- {sentence}\n  {url}\n' if sentence else ''
