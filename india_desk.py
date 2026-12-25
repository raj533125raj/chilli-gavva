"""V4-H-1: one thing a day for the owner to forward in India: picture, text, link. The owner sends, the robot only counts.

run(db_path, now)           once per robot run: one Indian idea for the sheet agents, and are our India pages online?
today(db_path, now)         {'person', 'language', 'text', 'picture', 'who'} or None
done / later                the owner's answer; only a number is kept, never to whom
evening_line, mark_reported one line a week for the evening card
"""
import datetime as dt

import gumroad_autolist as auto
import india_forward as forward

STATE, ONLINE, REPORTED = 'india_forward_state', 'india_pages_online', 'india_line_reported'


def _day(now=None):
    return dt.date.fromisoformat(auto.local_day(now))


def _state(db_path=None):
    return {'done': [], 'later': {}, 'days': [], **(auto.get(STATE, {}, db_path) or {})}


def base(db_path=None):
    import selltest_site
    return selltest_site.base_url(db_path)


def queue(day):
    """All things in their order: people in Telugu, then in Hindi; while the year is new the calendar comes first and again after six days."""
    out = [(person, language) for language in ('te', 'hi') for person in forward.PEOPLE]
    new_year = [('calendar', 'te'), ('calendar', 'hi')]
    return [new_year[0]] + out[:6] + [new_year[1]] + out[6:] if day.month in (12, 1) else out


def refresh_online(db_path=None, now=None, is_up=None):
    """Which of our own India pages answer. Asked once a day; never in a test."""
    import os
    day, saved = str(_day(now)), auto.get(ONLINE, {}, db_path) or {}
    if saved.get('day') == day or (is_up is None and os.environ.get('CHILLI_TEST')):
        return saved.get('people', [])
    if is_up is None:
        import partners
        is_up = partners._is_up
    people = [p for p in ['calendar', *forward.PEOPLE] if is_up(forward.link(p, base(db_path)))]
    auto.put(ONLINE, {'day': day, 'people': people}, db_path)
    return people


def run(db_path=None, now=None):
    import india_packs
    india_packs.offer_next(db_path, now)
    refresh_online(db_path, now)


def _key(person, language):
    return f'{person}-{language}'


def pick(person, language, db_path=None):
    return dict(person=person, language=language, who=forward.row_of(person)[0], text=forward.text(person, language, forward.link(person, base(db_path))), picture=str(forward.picture(person, language)))


def today(db_path=None, now=None):
    """Today's one thing whose page is online, or None. 'Later' brings it back after three days."""
    day, state, online = _day(now), _state(db_path), set(refresh_online(db_path, now))
    if str(day) in state['days']:
        return None
    for person, language in queue(day):
        key = _key(person, language)
        if person in online and key not in state['done'] and state['later'].get(key, '') <= str(day):
            return pick(person, language, db_path)
    return None


def done(db_path=None, now=None):
    """The owner forwarded today's thing. Returns how many in all."""
    item, state = today(db_path, now), _state(db_path)
    if item:
        state['done'].append(_key(item['person'], item['language']))
        state['days'].append(str(_day(now)))
        auto.put(STATE, state, db_path)
    return bool(item), len(state['done'])


def later(db_path=None, now=None):
    item, state = today(db_path, now), _state(db_path)
    if item:
        state['later'][_key(item['person'], item['language'])] = str(_day(now) + dt.timedelta(days=3))
        auto.put(STATE, state, db_path)
    return bool(item)


def why_none(db_path=None, now=None):
    """'today' = already done today, 'offline' = our pages are not online yet, 'all' = everything was forwarded, 'later' = all wait."""
    state, online = _state(db_path), refresh_online(db_path, now)
    if str(_day(now)) in state['days']:
        return 'today'
    if not online:
        return 'offline'
    return 'later' if any(_key(p, l) not in state['done'] for p, l in queue(_day(now)) if p in online) else 'all'


def evening_line(db_path=None, now=None):
    """'' or one line, at most once in seven days, only when something waits."""
    last = auto.get(REPORTED, '', db_path) or ''
    if last and (_day(now) - dt.date.fromisoformat(last)).days < 7 or not today(db_path, now):
        return ''
    since = str(_day(now) - dt.timedelta(days=7))
    week = sum(1 for day in _state(db_path)['days'] if day > since)
    return f'India: ee vaaram {week} forward chesaru, inkoti ready. /india'


def mark_reported(db_path=None, now=None):
    auto.put(REPORTED, str(_day(now)), db_path)
