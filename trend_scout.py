"""P3-E-1: weekly trend scout for product ideas — public, no-login sources only.

Once a week (Sunday IST) the robot reads a few PUBLIC feeds with one plain GET each (no login, no cookies, no
API key, https and an allow-listed host only):
  - YouTube channel RSS (planning / money-habit creators; titles + descriptions only)
  - Google Trends daily RSS (US)
Every item is UNTRUSTED text: an item with a high-severity prompt-injection pattern, anything that looks like a
secret, an off-limits topic (food/recipes, fisheries), or a brand/money term is dropped before counting. The text
is never sent to an AI model and never shown verbatim to the owner; only short counted phrases are kept.

  rising     2-3 word phrases counted this week (number of items + number of sources) minus last week's count;
             only phrases that map to a format the robot can really build (sheets, planner, dated planner, resume)
  top 10     saved under STATE_KEY for /more and the evening card (topics(), card_lines())
  candidates each topic is scored with the EXISTING scout scorer (scout.score_candidate, /100 -> /35):
             demand from the counts (1-25), competition 12 = not measured (neutral), fit 25 (a real builder exists),
             effort 22 (existing builder). Only >= 25/35 becomes a niche proposal in /list (kind niche_proposal, the
             same table niche_scout uses), max 3 a week; nothing is drafted until the owner approves it.

    python3 trend_scout.py --dry      # fetch + print the top 10 (no state, no proposals)
"""
import datetime as dt
import json
import re
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from urllib.parse import urlsplit

STATE_KEY = 'trend_scout_week'
PASS_35 = 25
MAX_PROPOSALS = 3
MAX_ITEMS_PER_SOURCE = 30
TIMEOUT = 15
USER_AGENT = 'chilli-trend-scout/1.0 (+weekly public RSS read, no login)'
ALLOWED_HOSTS = ('www.youtube.com', 'trends.google.com')
YT = 'https://www.youtube.com/feeds/videos.xml?channel_id='
# Checked reachable 16 Dec 2026 (HTTP 200, Atom/RSS). Reddit RSS refused automated reads: not used.
SOURCES = (
    ('yt-abdaal', YT + 'UCoOae5nYA7VqaXzerajD0lg'),
    ('yt-thomasfrank', YT + 'UCG-KntY7aVnIGXYEBQvmBAQ'),
    ('yt-davella', YT + 'UCJ24N4O0bP7LGLBDvye7oCA'),
    ('yt-twocents', YT + 'UCL8w_A8p8P1HWI3k6PR5Z6w'),
    ('yt-financialdiet', YT + 'UCSPYNpQ2fHv9HJ-q6MIMaPw'),
    ('yt-grahamstephan', YT + 'UCV6KDgJskWaEckne5aPA0aQ'),
    ('google-trends-us', 'https://trends.google.com/trending/rss?geo=US'),
)
# phrase word -> buildable format (niche_scout.FORMATS keys)
FORMAT_WORDS = {
    'sheets': ('budget', 'budgeting', 'expense', 'expenses', 'spending', 'debt', 'savings', 'saving', 'bills',
               'invoice', 'invoices', 'subscription', 'subscriptions', 'tracker', 'spreadsheet', 'sinking',
               'freelance', 'freelancer', 'side', 'income', 'tax', 'taxes', 'money', 'finances', 'cost', 'costs'),
    'planner': ('planner', 'planning', 'routine', 'routines', 'habit', 'habits', 'goal', 'goals', 'focus',
                'productivity', 'productive', 'morning', 'weekly', 'checklist', 'study', 'time', 'reset', 'journal'),
    'dated_planner': ('2027', 'calendar', 'yearly', 'annual', 'new', 'year'),
    'resume': ('resume', 'cv', 'job', 'jobs', 'interview', 'interviews', 'career', 'hiring', 'application',
               'applications', 'cover', 'linkedin'),
}
STOP = set('''a an the and or but of to in on for with at by from is are was were be been it its this that these those
i you he she we they me my your our their his her them us as so if not no yes do does did done have has had
how what why when where who which will would can could should just get got make made more most less very really
about into over than then out up down off one two three all any some every own new vs ever never only also
video watch here there ft feat part ep episode shorts short official full live update today week day days
'''.split())
# 'new' and 'year' are stop words alone but kept inside the fixed phrase below
KEEP_PHRASES = ('new year',)


def _hosts_ok(url):
    parts = urlsplit(str(url))
    return parts.scheme == 'https' and (parts.hostname or '') in ALLOWED_HOSTS


def http_get(url, timeout=TIMEOUT):
    """Body text of one plain https GET to an allow-listed host (bounded). Raises OSError on any failure."""
    if not _hosts_ok(url):
        raise OSError('host not allowed')
    request = urllib.request.Request(url, headers={'User-Agent': USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            if not _hosts_ok(response.geturl()):
                raise OSError('redirect to another host')
            return response.read(1024 * 1024).decode('utf-8', 'replace')
    except urllib.error.URLError as exc:
        raise OSError(type(exc).__name__) from None


def parse_feed(text):
    """[{'title','snippet'}] from RSS 2.0 or Atom (YouTube adds media:description). Bad XML -> []."""
    try:
        root = ET.fromstring(text)
    except ET.ParseError:
        return []
    atom = '{http://www.w3.org/2005/Atom}'
    media = '{http://search.yahoo.com/mrss/}'
    items = []
    for item in root.iter('item'):
        items.append({'title': (item.findtext('title') or '').strip(),
                      'snippet': (item.findtext('description') or '').strip()[:400]})
    for entry in root.iter(atom + 'entry'):
        desc = ''
        for el in entry.iter(media + 'description'):
            desc = (el.text or '').strip()
            break
        items.append({'title': (entry.findtext(atom + 'title') or '').strip(),
                      'snippet': (desc or entry.findtext(atom + 'summary') or '').strip()[:400]})
    return [i for i in items if i['title']][:MAX_ITEMS_PER_SOURCE]


def safe(item):
    """(True, '') when the item may be counted; (False, reason) otherwise. Reasons never echo the text."""
    import injection_guard
    import keyword_bank
    import secret_guard
    import workforce
    text = item['title'] + '\n' + item['snippet']
    try:
        if any(f.severity == 'high' for f in injection_guard.scan_text(text)):
            return False, 'injection'
    except Exception:
        return False, 'guard error'
    if secret_guard.scan_text(text, env_secrets=[]):
        return False, 'private data'
    if workforce.off_limits(text):
        return False, 'off-limits topic'
    if keyword_bank.contains_brand_or_money(item['title']):
        return False, 'brand or money'
    return True, ''


BLOCKED_WORDS = set('''income incomes rich richer wealth wealthy millionaire millionaires invest investing investment
investments investor stock stocks crypto bitcoin passive earn earning earnings hustle hustles profit profits trading
trade trader sponsorship sponsorships deals deal app apps software ai course courses coaching medical therapy adhd
diet weight best easy easiest ultimate fast quick secret secrets hack hacks ranking ranked windows mac iphone android
free cheap viral'''.split())


def phrases(text):
    """Lower-case 2-3 word phrases of the TITLE: no stop words, no numbers (but 2027), no blocked words, no brands,
    and every phrase passes the Cowork truth gate (no promise / condition / money words)."""
    import cowork_gate
    import keyword_bank
    words = re.findall(r"[a-z0-9][a-z0-9'-]*", re.sub(r'https?://\S+|#\w+|@\w+', ' ', str(text).lower()))
    out = set()
    for n in (2, 3):
        for i in range(len(words) - n + 1):
            gram = words[i:i + n]
            joined = ' '.join(gram)
            if joined not in KEEP_PHRASES and any(w in STOP or len(w) < 2 for w in gram):
                continue
            if any(re.search(r'\d', w) and w != '2027' for w in gram) or BLOCKED_WORDS & set(gram):
                continue
            if keyword_bank.contains_brand_or_money(joined) or cowork_gate.sentence_problems(joined):
                continue
            out.add(joined)
    return out


def format_of(phrase):
    words = phrase.split()
    best = None
    for fmt in ('resume', 'dated_planner', 'sheets', 'planner'):
        hits = sum(1 for w in words if w in FORMAT_WORDS[fmt])
        if fmt == 'dated_planner' and not ('2027' in words or phrase == 'new year' or 'calendar' in words):
            continue
        if hits and best is None:
            best = fmt
    return best


def collect(fetch, sources=SOURCES):
    """({phrase: {'items': n, 'sources': set}}, report). One failing source never stops the others."""
    counts, report = {}, {'sources_ok': 0, 'sources_failed': 0, 'dropped': {}}
    for name, url in sources:
        try:
            items = parse_feed(fetch(url))
        except (OSError, ValueError):
            report['sources_failed'] += 1
            continue
        report['sources_ok'] += 1
        for item in items:
            ok, why = safe(item)
            if not ok:
                report['dropped'][why] = report['dropped'].get(why, 0) + 1
                continue
            for phrase in phrases(item['title']):   # titles only: repeated channel boilerplate never counts
                row = counts.setdefault(phrase, {'items': 0, 'sources': set()})
                row['items'] += 1
                row['sources'].add(name)
    return counts, report


def rising(counts, last=None, limit=10):
    """Top `limit` buildable phrases by (this week - last week), then by sources and items."""
    last = last or {}
    rows = []
    for phrase, row in counts.items():
        fmt = format_of(phrase)
        if not fmt:
            continue
        score = row['items'] + 2 * len(row['sources'])
        rows.append({'topic': phrase, 'format': fmt, 'items': row['items'], 'sources': len(row['sources']),
                     'score': score, 'rise': score - int(last.get(phrase, 0))})
    rows.sort(key=lambda r: (-r['rise'], -r['sources'], -r['items'], r['topic']))
    chosen, seen = [], set()
    for row in rows:
        words = frozenset(row['topic'].split())
        if any(words <= s or s <= words for s in seen):
            continue   # 'budget tracker' and 'simple budget tracker' are one topic
        seen.add(words)
        chosen.append(row)
        if len(chosen) == limit:
            break
    return chosen


BUYERS = {'sheets': 'people who track their own money', 'planner': 'adults who plan their week on paper',
          'dated_planner': 'planners who want a dated 2027 layout', 'resume': 'job seekers applying online'}


def candidate(row):
    """The topic scored with the existing scout scorer (+ /35 view)."""
    import scout
    demand = max(1, min(25, 4 * row['sources'] + 2 * row['items']))
    result = scout.score_candidate({'category': 'Templates', 'idea': row['topic'].title() + ' ' + (
        'Planner' if 'planner' in row['format'] else 'Resume Kit' if row['format'] == 'resume' else 'Tracker'),
        'audience': BUYERS[row['format']], 'format': row['format'], 'demand_score': demand,
        'competition_score': 12, 'fit_score': 25, 'effort_score': 22,
        'reason': f"public trend: {row['items']} items in {row['sources']} sources this week; competition not measured"})
    score_35 = round(result['total_score'] * 35 / 100)
    return dict(result, topic=row['topic'], score_35=score_35, passed=score_35 >= PASS_35)


def proposal(cand):
    """niche_scout proposal dict (cleaned by niche_scout.clean) or None."""
    import niche_scout
    return niche_scout.clean({'buyer': BUYERS[cand['format']][:100],
                              'job': 'organize ' + cand['topic'] + ' with a reusable sheet or page',
                              'format': cand['format'],
                              'why': f"Trend scout: {cand['score_35']}/35; " + cand['reason'][:150],
                              'first_product_idea': cand['idea'][:150]})


def week_of(now=None):
    from status_card import IST
    now = now or dt.datetime.now(dt.timezone.utc)
    day = now.astimezone(IST).date()
    return (day - dt.timedelta(days=(day.weekday() + 1) % 7)).isoformat()   # the Sunday that starts the week


def weekly(db_path=None, now=None, fetch=None, force=False):
    """Run once per week (Sunday IST, or force). Returns the saved row or None when not due / tests offline."""
    import gumroad_autolist as auto
    from status_card import IST
    now = now or dt.datetime.now(dt.timezone.utc)
    week = week_of(now)
    saved = auto.get(STATE_KEY, {}, db_path) or {}
    if not force and (saved.get('week') == week or now.astimezone(IST).weekday() != 6):
        return None
    if fetch is None:
        import llm_provider_state   # offline tests never reach the internet
        if llm_provider_state.running_tests():
            return None
        fetch = http_get
    counts, report = collect(fetch)
    if not report['sources_ok']:
        return None   # every source failed: try again next run, keep last week's numbers
    last = saved.get('scores') or {}
    top = rising(counts, last)
    cands = [candidate(r) for r in top]
    proposed = propose(cands, db_path, now)
    row = {'week': week, 'topics': [dict(r, score_35=c['score_35']) for r, c in zip(top, cands)],
           'proposed': proposed, 'report': report,
           'scores': {r['topic']: r['score'] for r in rising(counts, last, limit=200)}}
    auto.put(STATE_KEY, row, db_path)
    return row


def propose(cands, db_path=None, now=None):
    """Passing candidates (>= 25/35) into /list as niche proposals, max 3, never twice. Returns approval ids."""
    import niche_scout
    now = now or dt.datetime.now(dt.timezone.utc)
    ids = []
    with niche_scout.connect(db_path) as conn:
        for cand in cands:
            if not cand['passed'] or len(ids) >= MAX_PROPOSALS:
                continue
            prop = proposal(cand)
            if not prop:
                continue
            key = niche_scout.identity(prop)
            if conn.execute('SELECT 1 FROM niche_scout_proposals WHERE identity=?', (key,)).fetchone():
                continue
            cur = conn.execute("INSERT INTO approvals(ts,kind,title,payload,review) VALUES(?,'niche_proposal',?,?,?)",
                               (now.isoformat(), 'Niche: ' + prop['buyer'][:100], json.dumps(prop),
                                niche_scout.owner_text(prop)))
            conn.execute('INSERT INTO niche_scout_proposals(identity,approval_id,week,data) VALUES(?,?,?,?)',
                         (key, cur.lastrowid, 'trend-' + week_of(now), json.dumps(prop)))
            ids.append(cur.lastrowid)
    return ids


def topics(db_path=None):
    import gumroad_autolist as auto
    return list((auto.get(STATE_KEY, {}, db_path) or {}).get('topics') or [])


def card_lines(db_path=None):
    """Max 5 Tenglish lines: the week's top topics and how many went to /list."""
    import gumroad_autolist as auto
    row = auto.get(STATE_KEY, {}, db_path) or {}
    if not row.get('topics'):
        return []
    top = ', '.join(t['topic'] for t in row['topics'][:5])
    lines = [f"Trend scout ({row['week']}): ee vaaram perugutunnavi — {top}"]
    passed = [t for t in row['topics'] if t.get('score_35', 0) >= PASS_35]
    lines.append(f"{len(passed)} topics 25/35 paina; {len(row.get('proposed') or [])} /list lo niche proposal ga pettanu"
                 if passed else 'Ee vaaram 25/35 daatina topic ledu; emi propose cheyaledu')
    lines.append('Next: /list lo Approve leda Reject (meeru cheppakunda Draft avvadu)')
    return lines


if __name__ == '__main__':
    import sys
    if '--dry' in sys.argv:
        c, rep = collect(http_get)
        for r in rising(c):
            print(f"{r['topic']:<32} {r['format']:<14} items={r['items']} sources={r['sources']} "
                  f"/35={candidate(r)['score_35']}")
        print(rep)
