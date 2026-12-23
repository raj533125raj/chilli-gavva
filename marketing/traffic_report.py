"""Q3-H-1: weekly traffic report by source — site, pins, channel, sample (counts only, never money).

Numbers come only from what the robot already stores (no new tracking, no scraping):
  visits  marketing.analytics channel_visits: Pinterest outbound clicks from the official API when the owner's
          Pinterest token exists. Our site has NO visit counter (no tracking script, see the Privacy page), so
          site / channel / sample visits are UNKNOWN and shown as '?', never guessed.
  sales   marketing.analytics sale_channels: each sale's Gumroad referrer -> utm_source (site, pins, channel,
          sample) or the referring host; 'other' and 'direct' are counted apart.
  views   marketing.pack_numbers: Gumroad's running view count per listed pack when the API gives one; the
          week's views = newest known value minus the oldest known value inside the 7 days (needs 2 readings).

    weekly(db_path, now)       -> dict (private)
    sunday_line(db_path, now)  -> ONE Tenglish line for the Sunday extras ('' when nothing is known)

Card wiring (message_diet.sunday_extras is a Q4 file): docs/Q3-HANDOFF-card.patch.
"""
from __future__ import annotations

import datetime as dt

import gumroad_autolist as auto

SOURCES = (('site', 'Site'), ('pinterest', 'Pins'), ('telegram', 'Channel'), ('sample', 'Sample'))
DAYS = 7


def _window(now=None):
    day = dt.date.fromisoformat(auto.local_day(now))
    return (day - dt.timedelta(days=DAYS - 1)).isoformat(), day.isoformat()


def store_views(db_path=None, now=None):
    """Views of all listed packs this week (int), or None when fewer than two readings exist for every pack."""
    from marketing import pack_numbers
    since, until = _window(now)
    total, known = 0, False
    with auto.connect(db_path) as conn:
        pack_numbers.schema(conn)
        aids = [a for (a,) in conn.execute('SELECT DISTINCT aid FROM pack_numbers WHERE day>=? AND day<=?', (since, until))]
        for aid in aids:
            values = [v for (v,) in conn.execute('SELECT views FROM pack_numbers WHERE aid=? AND day>=? AND day<=? '
                                                 'AND views IS NOT NULL ORDER BY day', (aid, since, until))]
            if len(values) >= 2:
                total += max(0, int(values[-1]) - int(values[0]))
                known = True
    return total if known else None


def weekly(db_path=None, now=None):
    from marketing import analytics
    since, until = _window(now)
    table = analytics.table(db_path, since, until)
    sources = {key: {'visits': table.get(key, {}).get('visits'), 'sales': int(table.get(key, {}).get('sales') or 0)}
               for key, _label in SOURCES}
    rest = sum(int(v.get('sales') or 0) for k, v in table.items() if k not in sources)
    return {'since': since, 'until': until, 'sources': sources, 'other_sales': rest,
            'store_views': store_views(db_path, now)}


def sunday_line(db_path=None, now=None):
    """'Traffic 7 rojulu: Pins 34 clicks/0 sales · Site ?/0 · ...' — '' when no number is known at all."""
    data = weekly(db_path, now)
    numbers = data['sources']
    if not any(v['visits'] or v['sales'] for v in numbers.values()) and not data['other_sales'] \
            and data['store_views'] is None:
        return ''
    parts = []
    for key, label in SOURCES:
        visits = numbers[key]['visits']
        word = 'clicks' if key == 'pinterest' else 'visits'
        parts.append(f"{label} {'?' if visits is None else visits} {word}/{numbers[key]['sales']} sales")
    if data['other_sales']:
        parts.append(f"other {data['other_sales']} sales")
    if data['store_views'] is not None:
        import robot_visits   # T5-K-1: views the store counted, with our own page reads told apart
        real = robot_visits.words(data['store_views'], data['since'], data['until'], db_path)
        parts.append(f"store views {data['store_views']}" + (', ' + real if real else ''))
    return 'Traffic 7 rojulu: ' + ' · '.join(parts) + " ('?' = counter ledu, guess cheyanu)"
