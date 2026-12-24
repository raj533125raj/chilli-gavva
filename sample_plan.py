"""T5-J-1: which paid products get the next free sample (season first), and one weekly line about samples.

The sample files themselves are made by gumroad_samples / free_sample (another team): docs/T5-HANDOFF-samples.patch lets it use
next_parents() when the owner switched the plan on. Every sample still needs the normal checks and one of the 2 daily places.
"""
import datetime as dt

import gumroad_autolist as auto
import store_write

SWITCH = 'sample_plan_on'
COUNT = 8


def missing(db_path=None, now=None):
    """[(aid, title)] of listed paid products without a live sample: the products buyers look for now come first."""
    import free_sample
    import season
    have = {int(a) for a in free_sample.links(db_path)}
    rows = sorted((aid, title) for aid, _pid, title in store_write.targets(db_path, now) if aid not in have)
    day = dt.date.fromisoformat(auto.local_day(now))
    ordered = season.peak_first(rows, lambda r: r[1], day)
    picked, late, seen = [], [], set()
    for aid, title in ordered:                      # one of each kind first, so the first samples show different things
        peak = season.peak_of(title, day)
        key = peak['key'] if peak else title.lower().split()[0]
        (late if key in seen else picked).append((aid, title))
        seen.add(key)
    return picked + late


def next_parents(db_path=None, now=None):
    return [aid for aid, _t in missing(db_path, now)[:COUNT]] if auto.get(SWITCH, False, db_path) is True else []


def card_text(db_path=None, now=None):
    rows = missing(db_path, now)
    total = len(store_write.targets(db_path, now))
    names = '; '.join(f'#{aid} {title[:34]}' for aid, title in rows[:COUNT])
    on = auto.get(SWITCH, False, db_path) is True
    return (f'Free samples: {total - len(rows)}/{total} paid products ki unnayi. Plan ' + ('ON' if on else 'OFF') + '.\n'
            + (f'Tarvata {min(COUNT, len(rows))}: ' + names if names else 'Anni products ki sample undi ✅')
            + '\nNext: ' + ('/samples off (aapali ante)' if on else '/samples on'))


def weekly_line(db_path=None, now=None):
    """'Samples 7 rojulu: views ?, downloads 0; paid views 60' ('?' = the store gave no number)."""
    import free_sample
    import gumroad_samples
    from marketing import pack_numbers
    since, until = _window(now)
    samples = {r['aid'] for r in gumroad_samples.rows(db_path)}
    if not samples and not free_sample.links(db_path):
        return ''
    views = {True: None, False: None}
    with auto.guardrails.connect(db_path) as conn:
        pack_numbers.schema(conn)
        found = {}
        for aid, count in conn.execute('SELECT aid,views FROM pack_numbers WHERE day>=? AND day<=? AND views IS NOT NULL '
                                       'ORDER BY day', (since, until)):
            found.setdefault(aid, []).append(int(count))
        for aid, counts in found.items():
            if len(counts) >= 2:
                views[aid in samples] = (views[aid in samples] or 0) + max(0, counts[-1] - counts[0])
        downloads = 0
        if samples and conn.execute("SELECT 1 FROM sqlite_master WHERE name='gumroad_sales'").fetchone():
            marks = ','.join('?' * len(samples))
            downloads = conn.execute(f'SELECT COALESCE(SUM(active),0) FROM gumroad_sales WHERE aid IN ({marks}) AND day>=? AND day<=?',
                                     (*samples, since, until)).fetchone()[0]
    def word(n):
        return '?' if n is None else str(n)
    return f"Samples 7 rojulu: views {word(views[True])}, downloads {downloads}; paid product views {word(views[False])}"


def _window(now=None):
    day = dt.date.fromisoformat(auto.local_day(now))
    return (day - dt.timedelta(days=6)).isoformat(), day.isoformat()


def evening_line(db_path=None, now=None):
    """Once a week, on Sunday."""
    day = auto.local_day(now)
    if dt.date.fromisoformat(day).weekday() != 6 or auto.get('sample_week', '', db_path) == day:
        return ''
    return weekly_line(db_path, now)


def mark_reported(db_path=None, now=None):
    auto.put('sample_week', auto.local_day(now), db_path)
