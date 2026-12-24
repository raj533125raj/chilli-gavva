"""Which new free pages are online today (job V2, path F-2).

At most PER_DAY pages a day go online by themselves, the best phrases first; the rest waits here. ORDER is made from the page
lists, so a new page only has to be added to its own file. State: {page: day it went online}, kept in the robot's own store.
"""
import datetime as dt

PER_DAY = 10
STATE_KEY = 'v2_pages_online'
TURN = ('sheet', 'answer', 'sheet', 'answer', 'letter', 'sheet', 'answer', 'which', 'answer', 'es')      # a mixed day
# Phrases with strong pages in front of them (docs/V2-PHRASES.md, no "yes" under Easy): they wait until the easy ones are out.
HARD = set('''loan-amortization-schedule invoice-template weekly-timesheet inventory-list expense-report gantt-chart to-do-list project-tracker
profit-and-loss purchase-order gpa-calculator attendance-sheet wedding-budget mileage-log sales-tracker notice-to-vacate-letter reference-letter
resignation-letter receipt-template incident-report meeting-agenda'''.split())


def _part(name):
    import importlib
    try:
        return importlib.import_module(name)
    except ModuleNotFoundError as exc:
        if exc.name != name:
            raise
        return None


def waiting_line():
    """Every page of the plan in the order it goes online. A shelf or topic page comes with its first pages, never empty."""
    import free_sheets
    lists = {'sheet': ['templates/' + s['slug'] for s in free_sheets.load()], 'letter': [], 'answer': [], 'which': [], 'es': []}
    hard = {'templates/' + s for s in HARD}
    docs, answers = _part('free_docs'), _part('answer_pages')
    if docs:
        lists['letter'] = ['templates/' + d['slug'] for d in docs.load()]
    which = _part('which_pages')
    if which:
        lists['which'] = ['which/' + i['slug'] for i in which.load()]
    spanish = _part('es_pages')
    if spanish:
        lists['es'] = ['es/' + i['slug'] for i in spanish.load()]
    topics = {}
    if answers:
        rows = answers.load()
        lists['answer'] = ['spreadsheet-help/' + a['slug'] for a in rows]
        hard |= {'spreadsheet-help/' + a['slug'] for a in rows if not a['easy']}
        topics = {'spreadsheet-help/' + a['slug']: 'spreadsheet-help/' + a['topic'] for a in rows}
    lists = {k: [p for p in v if p not in hard] + [p for p in v if p in hard] for k, v in lists.items()}
    out, seen, n = [], {}, 0
    while any(lists.values()):
        kind = TURN[n % len(TURN)]
        n += 1
        if not lists[kind]:
            continue
        page = lists[kind].pop(0)
        out.append(page)
        shelf = page.split('/')[0]
        if shelf not in seen:
            seen[shelf] = 1
            out.append(shelf)
        topic = topics.get(page)
        if topic:
            seen[topic] = seen.get(topic, 0) + 1
            if seen[topic] == 2:
                out.append(topic)
    return out


def release(db_path=None, now=None):
    """{page: day} of everything that is online. New pages are added once a day."""
    import gumroad_autolist as auto
    day = auto.local_day(now)
    state = {k: v for k, v in (auto.get(STATE_KEY, {}, db_path) or {}).items() if isinstance(v, str)}
    if day in state.values() or any(v > day for v in state.values()):      # already done today, or a clock that runs behind
        return state
    new = [p for p in waiting_line() if p not in state][:PER_DAY]
    if new:
        state.update({p: day for p in new})
        auto.put(STATE_KEY, state, db_path)
    return state


def all_online(db_path=None, day='2026-01-01'):
    """Only for a preview or a test: the whole plan is online."""
    import gumroad_autolist as auto
    auto.put(STATE_KEY, {p: day for p in waiting_line()}, db_path)


def online(ctx):
    """{page: day} for one build of the site, without the pages this build has left out."""
    if 'v2_online' not in ctx:
        ctx['v2_online'] = release(ctx['db'])
    return {p: d for p, d in ctx['v2_online'].items() if p not in ctx['skip']}


def is_new(day, today):
    return dt.date.fromisoformat(today) - dt.date.fromisoformat(day) < dt.timedelta(days=7)


def status(db_path=None):
    """(online, waiting, new in the last 7 days)."""
    import gumroad_autolist as auto
    state = auto.get(STATE_KEY, {}, db_path) or {}
    line, today = waiting_line(), auto.local_day(None)
    return sum(p in state for p in line), sum(p not in state for p in line), sum(is_new(d, today) for d in state.values())
