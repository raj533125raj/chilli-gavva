"""V5-I: Sunday, "what did my hour bring". Real counts only; a number nobody counted is said to be missing, never 0."""
import datetime as dt

import today_card


def span(now=None):
    day = today_card._date(now)
    return (day - dt.timedelta(days=6)).isoformat(), day.isoformat()


def work(db_path=None, now=None):
    """(minutes, how many tasks, {words: times}) of the last seven days."""
    since, until = span(now)
    rows = [r for r in today_card.state(db_path).get('log') or [] if since <= r['day'] <= until]
    names = {}
    for r in rows:
        if r['how'] == 'done':
            names[r['words'].split(', bhagam')[0]] = names.get(r['words'].split(', bhagam')[0], 0) + 1
    return sum(r['minutes'] for r in rows), sum(names.values()), names


def results(db_path=None, now=None):
    """[(words, number or None)]: visitors, partner answers, ratings, sales."""
    import money_card
    since, until = span(now)
    out = []

    def add(words, count):
        try:
            out.append((words, count()))
        except Exception:
            out.append((words, None))
    add('visits', lambda: money_card.visitors(since, until, db_path)[0])
    add('sales', lambda: money_card.sales(since, until, db_path)['count'])

    def answers():
        import partners
        rows = partners.log(db_path).values()
        return sum(since <= (r['answer_day'] or '') <= until for r in rows) if any(r['sent_day'] for r in rows) else None
    add('partner answers', answers)
    return out


def _number(words, count):
    return f'{words} teliyadu' if count is None else f'{count} {words}'


def best(db_path=None, now=None, products_dir=None):
    return [r['words'] for r in today_card.open_tasks(db_path, now, products_dir, resting=True)[:3]]


def text(db_path=None, now=None, products_dir=None):
    minutes, count, names = work(db_path, now)
    if not count and not minutes:
        first = 'Ee vaaram panulu emi avvaledu. Parledu, eppudaina malli modalu pettochu.'
    else:
        top = sorted(names, key=lambda k: -names[k])[:3]
        first = f"Mee {minutes} nimishalu (naa lekka): {count} panulu ayyayi" + (': ' + ', '.join(top) if top else '') + '.'
    second = 'Ee 7 rojullo: ' + ', '.join(_number(*r) for r in results(db_path, now)) + '. Edi mee pani valla vachindo naaku teliyadu.'
    coming = best(db_path, now, products_dir)
    third = 'Vachhe vaaram ki manchivi: ' + '; '.join(coming) + '.' if coming else 'Vachhe vaaram ki mee pani emi ledu.'
    return f'{first}\n{second}\n{third}\nNext: /today'


def line(db_path=None, now=None):
    minutes, count, _names = work(db_path, now)
    return f'Mee {minutes} nimishalu: {count} panulu ayyayi (/today week)' if count else ''
