"""P3-F-1: monthly "free earning" digest — which zero-cost ways to reach buyers the creators talk about, and how
well each fits THIS robot.

Once a month (first run on or after the 1st, IST) the robot reads the public YouTube RSS of 10 creator channels
(titles + short descriptions only; one plain GET each; no login, no key; trend_scout's https host allow-list).
Every item is untrusted: the trend scout guards drop injection patterns, secrets, off-limits topics, brand or money
terms; the text never goes to an AI model and is never quoted to the owner.

Items are matched against a FIXED list of free methods (nothing paid: ads, paid tools and courses are not methods
here). Each method has a fit score out of 10 for this robot (free tools only, nothing posts without the owner's
switch, no invented reviews, no emails sent by the robot) and names the feature the robot already has. The digest
keeps the 5 methods with the best (fit x 2 + creator mentions) and says honestly when a method was not mentioned.

  more_line(db)   ONE /more line (wired by docs/P3-HANDOFF-card.patch)
  card_lines(db)  max 5 Tenglish lines for the monthly card
No income numbers, no promises: a method is a way to be seen, not a result.
"""
import datetime as dt
import re

import trend_scout

STATE_KEY = 'earning_digest_month'
YT = trend_scout.YT
# 10 creator channels; IDs read from each public channel page and feed checked 16 Dec 2026.
CHANNELS = (
    ('patflynn', YT + 'UCGk1LitxAZVnqQn0_nt5qxw'),
    ('marieforleo', YT + 'UCuoxrRDDgk3UUnxR4tlkJYQ'),
    ('amyporterfield', YT + 'UCFiHv7RUQxSIY7ktYNBJ2AQ'),
    ('chrisdo', YT + 'UCWqGiF72rubTwZLNoKT9Y1A'),
    ('thefutur', YT + 'UC-b3c7kxa5vU-bnmaROgvog'),
    ('tiagoforte', YT + 'UCmvYCRYPDlzSHVNCI_ViJDQ'),
    ('jeffsu', YT + 'UCwAnu01qlnVg1Ai2AbtTMaA'),
    ('thomasfrank', YT + 'UCG-KntY7aVnIGXYEBQvmBAQ'),
    ('aliabdaal', YT + 'UCoOae5nYA7VqaXzerajD0lg'),
    ('davella', YT + 'UCJ24N4O0bP7LGLBDvye7oCA'),
)
# key, name (Tenglish-friendly), fit /10 for this robot, what we already have, words that count as a mention
METHODS = (
    ('pins', 'Pinterest Pins', 9, 'Pin designs + RSS feed (/pinterest rss)', r'\bpinterest\b|\bpins?\b'),
    ('sample', 'Free sample / freebie', 9, 'free sample pages (/site, gumroad samples)',
     r'\bfree(?:bie|bies)?\b.{0,20}\b(?:sample|download|guide|checklist|template)s?\b|\blead magnets?\b|\bopt-?in\b'),
    ('seo', 'Search (SEO) articles', 8, 'how-to articles + sitemap + IndexNow', r'\bseo\b|\bsearch engine\b|\bblog(?:ging|s)?\b|\bgoogle search\b'),
    ('bundle', 'Bundles', 8, 'bundles (/bundle)', r'\bbundles?\b'),
    ('season', 'Seasonal launch', 7, 'season peaks (Jan-Mar first)', r'\bnew year\b|\bseasonal\b|\blaunch(?:es|ing)?\b|\bjanuary\b'),
    ('shorts', 'Short videos', 6, 'shorts scripts (owner posts by hand)', r'\bshorts?\b|\bshort-form\b|\breels?\b'),
    ('repurpose', 'Reuse one piece many ways', 6, 'one pack -> pins, article, channel post', r'\brepurpos\w*\b|\bone (?:video|post) into\b'),
    ('community', 'Helpful community answers', 5, 'community drafts (owner posts)', r'\bcommunit(?:y|ies)\b|\bforums?\b'),
    ('followup', 'Follow-up with real buyers', 4, 'owner can message buyers on the store; robot sends no email',
     r'\bfollow[- ]?up\b|\bemail list\b|\bnewsletter\b'),
)
EXCLUDED = r'\bads?\b|\badvertis\w*\b|\bpaid (?:traffic|tools?|course)\b|\bsponsor\w*\b'   # costs money: never a method


def month_of(now=None):
    from status_card import IST
    return (now or dt.datetime.now(dt.timezone.utc)).astimezone(IST).strftime('%Y-%m')


def count(fetch, channels=CHANNELS):
    """({method key: {'mentions': n, 'channels': set}}, report)."""
    found = {key: {'mentions': 0, 'channels': set()} for key, *_ in METHODS}
    report = {'channels_ok': 0, 'channels_failed': 0, 'dropped': 0, 'paid_skipped': 0}
    for name, url in channels:
        try:
            items = trend_scout.parse_feed(fetch(url))
        except (OSError, ValueError):
            report['channels_failed'] += 1
            continue
        report['channels_ok'] += 1
        for item in items:
            ok, why = trend_scout.safe(item)
            if not ok and why != 'brand or money':   # counted only, never shown: a brand name ("Pinterest") is fine
                report['dropped'] += 1
                continue
            if re.search(r'\b(?:get rich|passive income|guarantee\w*|make money fast)\b', item['title'], re.I):
                report['dropped'] += 1   # hype titles never count
                continue
            text = (item['title'] + ' ' + item['snippet'][:200]).lower()
            if re.search(EXCLUDED, text):
                report['paid_skipped'] += 1
                continue
            for key, _name, _fit, _have, words in METHODS:
                if re.search(words, text):
                    found[key]['mentions'] += 1
                    found[key]['channels'].add(name)
    return found, report


def top5(found):
    """[{key, name, fit, have, mentions, channels}] best 5 by fit x 2 + mentions (mentions capped at 10)."""
    rows = []
    for key, name, fit, have, _words in METHODS:
        row = found.get(key) or {'mentions': 0, 'channels': set()}
        rows.append({'key': key, 'name': name, 'fit': fit, 'have': have, 'mentions': row['mentions'],
                     'channels': len(row['channels']), 'rank': fit * 2 + min(row['mentions'], 10)})
    rows.sort(key=lambda r: (-r['rank'], -r['fit'], r['key']))
    return rows[:5]


def monthly(db_path=None, now=None, fetch=None, force=False):
    """Once a month. Returns the saved row or None (not due, offline tests, or every channel failed)."""
    import gumroad_autolist as auto
    month = month_of(now)
    saved = auto.get(STATE_KEY, {}, db_path) or {}
    if not force and saved.get('month') == month:
        return None
    if fetch is None:
        import llm_provider_state
        if llm_provider_state.running_tests():
            return None
        fetch = trend_scout.http_get
    found, report = count(fetch)
    if not report['channels_ok']:
        return None
    row = {'month': month, 'methods': top5(found), 'report': report}
    auto.put(STATE_KEY, row, db_path)
    return row


def _saved(db_path=None):
    import gumroad_autolist as auto
    row = auto.get(STATE_KEY, {}, db_path) or {}
    return row if row.get('methods') else {}


def more_line(db_path=None):
    """ONE line for /more ('' before the first digest)."""
    row = _saved(db_path)
    if not row:
        return ''
    return (f"Free earning ({row['month']}): " + ', '.join(f"{m['name']} {m['fit']}/10" for m in row['methods'])
            + ' (fit = mana robot ki entha saripotundi; result promise kaadu)')


def card_lines(db_path=None):
    """Max 5 Tenglish lines: the 5 methods, fit score, creator mentions, what we already have."""
    row = _saved(db_path)
    if not row:
        return []
    lines = []
    for m in row['methods'][:5]:
        said = (f"{m['channels']} creators cheppaaru" if m['mentions'] else 'ee nela evaru cheppaledu')
        lines.append(f"{m['name']}: fit {m['fit']}/10 ({said}); manaki: {m['have']}")
    return lines


if __name__ == '__main__':
    import sys
    if '--dry' in sys.argv:
        f, rep = count(trend_scout.http_get)
        for m in top5(f):
            print(f"{m['name']:<30} fit {m['fit']}/10 mentions={m['mentions']} channels={m['channels']}")
        print(rep)
