"""S1-K-1: the New Year days, 26 December to 10 January: what is READY for each day, from real drafts only.

Read-only. It never lists, posts, approves or queues anything: every part still waits for its own switch.
  packs     ready packs that are not listed and not on hold, January topics first, 2 a day (the listing cap)
  articles  checked articles with a live product (site_articles state), 3 a day (its release cap)
  pins      checked Pin texts of listed products, one per product a day, 5 a day (pin_queue caps)
  channel   the next buyer channel posts, 1 a day (channel_queue, exactly what it would send)
A day without a ready item says so; nothing is invented to fill it.
"""
import datetime as dt
import re

START, END = (12, 26), (1, 10)
PACKS_A_DAY = 2
WORDS = re.compile(r'(?i)new.?year|january|20\d\d|budget|debt|habit|planner|savings|job|resume')


def _today(now=None):
    import gumroad_autolist as auto
    return dt.date.fromisoformat(auto.local_day(now))


def days(now=None):
    """The days still left of the current (or, from 1 December, the coming) New Year period; [] in other months."""
    today = _today(now)
    year = today.year if today.month == 12 else today.year - 1
    first, last = dt.date(year, *START), dt.date(year + 1, *END)
    if today > last or today < dt.date(year, 12, 1):
        return []
    first = max(first, today)
    return [first + dt.timedelta(days=n) for n in range((last - first).days + 1)]


def ready_packs(db_path=None, products_dir=None):
    """[(id, title)] of built, approved, unlisted packs that are not held; January topics first."""
    import file_facts
    import listing_truth
    import product_builder
    import product_counts
    import repair_holds
    import selltest
    import tg_listed
    products = selltest.products_root(products_dir)
    view = product_counts.snapshot(db_path, products)
    held = {int(h['aid']) for h in repair_holds.held(db_path)}
    listed = set(tg_listed.listed_ids(db_path))
    out = []
    for aid, title, path, _evaluation in (view or {}).get('packs', []):
        if aid in listed or aid in held or product_builder.is_held(aid, db_path):
            continue
        try:
            title = listing_truth.true_title(file_facts.read(path)) or title
        except (OSError, ValueError, KeyError):
            continue
        out.append((aid, title))
    return sorted(out, key=lambda row: (not WORDS.search(row[1]), row[0]))


def pin_texts(db_path=None, products_dir=None):
    """{listed pack id: [titles]} of checked Pin texts that were not released yet."""
    import gumroad_autolist as auto
    import pin_queue
    import product_counts
    import selltest
    import tg_listed
    state = auto.get(pin_queue.STATE_KEY, {}, db_path) or {}
    view = product_counts.snapshot(db_path, selltest.products_root(products_dir), include=set(tg_listed.listed_ids(db_path)))
    out = {}
    for aid, _title, path, _evaluation in (view or {}).get('packs', []):
        pairs = pin_queue.checked_pairs(aid, pin_queue.facts_for({'folder': path.name}, products_dir))
        used = {r.get('i') for r in state.get(str(aid)) or []}
        left = [title for i, (title, _d) in enumerate(pairs) if i not in used]
        if left:
            out[aid] = left
    return out


def plan(db_path=None, products_dir=None, now=None):
    """[{'day', 'packs', 'articles', 'pins', 'channel'}], one row per day that is left."""
    import channel_queue
    import gumroad_autolist as auto
    import pin_queue
    import site_articles
    left = days(now)
    if not left:
        return []
    packs = ready_packs(db_path, products_dir)
    listed_today = auto.listed_today(db_path, now)
    state = auto.get(site_articles.STATE_KEY, {}, db_path) or {}
    articles = list(state.get('titles') or [])
    pins = {aid: list(titles) for aid, titles in pin_texts(db_path, products_dir).items()}
    posts = [text for _post, text in channel_queue.plan(db_path, len(left))]
    rows = []
    for day in left:
        room = max(0, PACKS_A_DAY - (listed_today if day == _today(now) else 0))
        row = {'day': day, 'packs': packs[:room], 'articles': articles[:site_articles.RELEASE_PER_DAY], 'pins': [],
               'channel': posts.pop(0) if posts else ''}
        packs, articles = packs[room:], articles[site_articles.RELEASE_PER_DAY:]
        for aid in sorted(pins, key=lambda a: -len(pins[a]))[:pin_queue.DAILY_MAX]:
            row['pins'].append((aid, pins[aid].pop(0)))
        pins = {aid: titles for aid, titles in pins.items() if titles}
        rows.append(row)
    return rows


def switches_off(db_path=None):
    """The switches without which a part of the plan stays a draft."""
    import gumroad_autolist as auto
    import owner_todo
    import public_channel
    import site_articles
    off = []
    if not auto.enabled(db_path):
        off.append('packs: /autolist on')
    if site_articles.plan(db_path) != 'yes':
        off.append('articles: Todo yes articles')
    if ('pinsrss', 'connect') not in owner_todo._done(db_path):
        off.append('pins: /setup')
    if not public_channel.username(db_path):
        off.append('channel: /channel @name')
    return off


def text(db_path=None, products_dir=None, now=None):
    """/more newyear: one short line per day; a part with nothing ready is '-'."""
    rows = plan(db_path, products_dir, now)
    if not rows:
        return 'New Year plan Dec 1 - Jan 10 lo matrame untundi.\nNext: /more'
    lines = ['New Year plan (ready drafts matrame; evi kuda switch lekunda post avvavu):']
    for row in rows:
        lines.append(f"{row['day'].strftime('%d %b')}: packs " + (' '.join(f'#{aid}' for aid, _t in row['packs']) or '-')
                     + ' · articles ' + (str(len(row['articles'])) if row['articles'] else '-')
                     + (' (' + row['articles'][0][:40].rstrip() + ')' if row['articles'] else '')
                     + f" · pins {len(row['pins']) or '-'} · channel {'1' if row['channel'] else '-'}")
    off = switches_off(db_path)
    if off:
        lines.append('OFF: ' + '; '.join(off))
    empty = sum(1 for row in rows if len(row['packs']) < PACKS_A_DAY)
    lines.append('Next: ' + (off[0].split(': ', 1)[1] if off else f'{empty} rojulaki packs inka tayaru cheyyali; robot chestundi.'
                             if empty else '/todo'))
    return '\n'.join(lines)


def sunday_line(now=None):
    left = days(now)
    return f'New Year plan: inka {len(left)} rojulu — /more newyear' if left else ''
