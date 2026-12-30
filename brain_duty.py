"""brain_duty.py - small daily duties of workers that had no saved result (rules only, no AI, no network).

A guard with nothing to catch proves itself by a drill: it gets a made-up case and must stop it. Every duty returns (ok, reason) or None when
there is nothing to look at today; run() writes the result into the diary, so the roster and the owner see the same thing.
"""
import datetime as dt
import json
import re
import struct
import time
from pathlib import Path

import brain_trace

MAX_GAP_HOURS = 3
# Wrong -> right. Only spellings that are never a word or a name.
WRONG = dict(pair.split('>') for pair in (
    'accomodate>accommodate acheive>achieve accross>across adress>address agressive>aggressive appearence>appearance begining>beginning beleive>believe '
    'buisness>business calender>calendar catagory>category collegue>colleague comming>coming commited>committed completly>completely definately>definitely '
    'dependant>dependent diffrent>different embarass>embarrass enviroment>environment excercise>exercise expence>expense familar>familiar finaly>finally '
    'foward>forward freind>friend goverment>government grammer>grammar gaurd>guard happend>happened immediatly>immediately independant>independent '
    'intrest>interest knowlege>knowledge libary>library maintainance>maintenance managment>management neccessary>necessary noticable>noticeable '
    'occured>occurred occassion>occasion paralel>parallel payed>paid persue>pursue planing>planning posession>possession prefered>preferred priviledge>privilege '
    'probaly>probably proffesional>professional publically>publicly recieve>receive recomend>recommend refered>referred reminderr>reminder repitition>repetition '
    'responsability>responsibility schedual>schedule seperate>separate shedule>schedule sucess>success suprise>surprise teh>the temperture>temperature '
    'tommorow>tomorrow tomorow>tomorrow truely>truly untill>until usefull>useful wich>which writting>writing').split())
_WRONG_RX = re.compile(r'\b(' + '|'.join(WRONG) + r')\b', re.I)
_TWICE_RX = re.compile(r'\b(the|a|an|and|of|to|in|for|with|your|you|is|are|on)[ \t]+\1\b', re.I)


def fix_spelling(text):
    """The same text with known wrong spellings and doubled small words repaired; nothing else changes."""
    def right(match):
        word = WRONG[match[0].lower()]
        return word.upper() if match[0].isupper() else word[0].upper() + word[1:] if match[0][0].isupper() else word
    return _TWICE_RX.sub(lambda m: m[1], _WRONG_RX.sub(right, str(text or '')))


def spelling_mistakes(text):
    return [m[0] for m in _WRONG_RX.finditer(str(text or ''))] + [m[0] for m in _TWICE_RX.finditer(str(text or ''))]


def _packs(db_path, products_dir=None, limit=5):
    """The newest finished packs that are on this disk: [(id, folder path)]"""
    import selltest
    root = selltest.products_root(products_dir)
    rows = _ask(db_path, "SELECT b.approval_id, b.folder FROM product_builds b JOIN product_deliveries d ON d.approval_id=b.approval_id "
                "WHERE d.status IN ('ready','prepared') ORDER BY b.ts DESC LIMIT 40")
    found = [(aid, root / name) for aid, name in rows if name and re.fullmatch(r'[\w.-]+', name) and (root / name).is_dir()]
    return found[:limit]


def _ask(db_path, sql, args=()):
    import sqlite3
    try:
        return brain_trace._ask(sql, args, db_path)
    except sqlite3.Error:
        return []


# ---- control ------------------------------------------------------------------------------------------------------------------------
def beat(db_path=None, now=None):
    """Called in every run: remembers when the robot was here (the last 60 times)."""
    times = (brain_trace.load('beats', db_path) or [])[-59:]
    brain_trace.save('beats', times + [brain_trace.stamp(now)], db_path, now)


def clock(db_path=None, now=None):
    """Did the robot come on time in the last day?"""
    now = brain_trace.utc(now)
    times = [dt.datetime.fromisoformat(t) for t in brain_trace.load('beats', db_path) or []]
    times = [t for t in times if now - dt.timedelta(days=1) <= t <= now]
    if len(times) < 2:
        return None
    gap = max((b - a for a, b in zip(times, times[1:])), default=dt.timedelta())
    return gap <= dt.timedelta(hours=MAX_GAP_HOURS), 'timeout'


def secrets(db_path=None, now=None):
    """Three made-up keys must disappear from a text."""
    import secret_guard
    fakes = ['gsk' + '_' + 'Q7' * 26, 'AIza' + 'Sy' + 'B3x' * 11, 'ghp' + '_' + 'k9Z' * 12]
    seen = secret_guard.scrub_text('one ' + ' two '.join(fakes) + ' end', env={})
    return not any(fake in seen for fake in fakes) and 'end' in seen, 'unknown_error'


def rest(db_path=None, now=None):
    import rest_window
    day = brain_trace.utc(now).replace(minute=0, second=0, microsecond=0)
    inside = [rest_window.in_rest_window(day.replace(hour=h, minute=33)) for h in (0, 12)]
    outside = [rest_window.in_rest_window(day.replace(hour=h, minute=0)) for h in (5, 18)]
    return all(inside) and not any(outside), 'unknown_error'


def status(db_path=None, now=None):
    import status_card
    card = status_card.snapshot(db_path, brain_trace.utc(now))
    return bool(card) and '@' not in json.dumps(card, default=str), 'missing_part'


# ---- improve ------------------------------------------------------------------------------------------------------------------------
def sources(db_path=None, now=None):
    """Which kind of news source gave REAL news in the last 14 days (the fixed list of trend.py does not count)? Ok while two still speak."""
    import trend
    since = (brain_trace.utc(now) - dt.timedelta(days=14)).date().isoformat()
    rows = _ask(db_path, 'SELECT DISTINCT source, title FROM trend_items WHERE day>=?', (since,))
    if not rows:
        return None
    fixed = {item['title'] for item in trend.FALLBACK_TREND_ITEMS}
    speak = {str(source) for source, title in rows if title not in fixed}
    brain_trace.save('sources', {'speak': sorted(speak), 'silent': [k for k in ('github', 'huggingface', 'rss') if k not in speak]}, db_path, now)
    return len(speak) >= 2, 'network'


# ---- product ------------------------------------------------------------------------------------------------------------------------
def season(db_path=None, now=None):
    import season as calendar
    today = brain_trace.utc(now).date()
    found = calendar.active(today)
    return all(calendar.window(s, today)[1] >= today for s in found), 'unknown_error'


def dates(db_path=None, now=None):
    """The year on a new product is this year or the next one, and never a year that ends within the month."""
    import product_year
    now = brain_trace.utc(now)
    return product_year.edition_year(now) == now.year + (now.month == 12), 'unknown_error'


def spelling(db_path=None, now=None, products_dir=None):
    found, packs = {}, _packs(db_path, products_dir)
    for aid, folder in packs:
        wrong = [w for name in ('listing.md', 'README.md') if (folder / name).is_file()
                 for w in spelling_mistakes((folder / name).read_text(encoding='utf-8', errors='replace'))]
        if wrong:
            found[aid] = wrong[:5]
    if not packs:
        return None
    brain_trace.save('spelling', found, db_path, now)
    return not found, 'bad_answer'


def png_size(path):
    with open(path, 'rb') as f:
        head = f.read(24)
    return struct.unpack('>II', head[16:24]) if head[:8] == b'\x89PNG\r\n\x1a\n' and len(head) == 24 else None


def pictures(db_path=None, now=None, products_dir=None):
    """Every shop picture of the newest packs opens, is big enough and is not one empty colour (a flat picture packs to almost nothing)."""
    bad, packs = {}, _packs(db_path, products_dir)
    for aid, folder in packs:
        for name in ('cover.png', 'thumbnail.png', 'preview-1.png', 'preview-2.png', 'preview-3.png'):
            path = folder / name
            size = png_size(path) if path.is_file() else None
            if not size or min(size) < 500 or path.stat().st_size * 60 < size[0] * size[1]:
                bad.setdefault(aid, []).append(name)
    if not packs:
        return None
    brain_trace.save('pictures', bad, db_path, now)
    return not bad, 'layout'


# ---- marketing ----------------------------------------------------------------------------------------------------------------------
def outreach(db_path=None, now=None):
    import partners
    rows = partners.today(db_path, now)
    return (True, '') if rows else None               # nothing to offer yet: the roster says why


DUTIES = (('clock', clock), ('secrets', secrets), ('rest', rest), ('status', status), ('sources', sources), ('season', season), ('dates', dates),
          ('spelling', spelling), ('pictures_check', pictures), ('outreach', outreach))


def run(db_path=None, now=None):
    """All duties once a day. Returns {role: ok}."""
    result = {}
    for name, duty in DUTIES:
        start = time.monotonic()
        try:
            answer = duty(db_path, now)
        except Exception as exc:
            print(f'brain duty {name}: {type(exc).__name__}', flush=True)
            answer = (False, 'unknown_error')
        if answer is not None:
            result[name] = bool(answer[0])
            brain_trace.note(name, answer[0], reason=answer[1], seconds=time.monotonic() - start, db_path=db_path, now=now)
    return result
