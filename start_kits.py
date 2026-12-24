"""U6-C-1: three "Start <year>" kits (money, job, study) from listed, checked packs that do DIFFERENT jobs.

gumroad_bundles builds and lists them exactly like every other bundle (same gates, same 2 listings a day, private price below
the parts). This file only chooses: one pack per job, deep packs only, never the same set of packs as another bundle.
"""
import datetime as dt
import re

SEASON = ((12, 1), (2, 10))      # new kits are made only in these weeks; a listed kit simply stays
# slug: (name, least packs, [(what this pack is for, words in its name)])
KITS = {
    'start-money': ('Money Kit', 3, [
        ('plan the month', r'^(?!.*(?:student|college|pet|wedding|event)).*(?:budget|bills)'),
        ('plan the debts', r'debt|credit card|loan'),
        ('save for a goal', r'saving|sinking fund'),
        ('see where money goes', r'^(?!.*(?:student|college|textbook|pet|wedding|event)).*(?:expense|subscription|receipt)')]),
    'start-job': ('Job Kit', 2, [
        ('write the resume', r'resume|\bcv\b'),
        ('follow every application', r'(?:job|application) .*(?:tracker|search)|application tracker'),
        ('sign your e-mails', r'signature'),
        ('plan the week', r'\b(?:weekly|daily|focus|goal)\b.*planner')]),
    'start-study': ('Study Kit', 2, [
        ('plan the study weeks', r'study|semester|exam|assignment'),
        ('watch student costs', r'(?:student|college|textbook|semester).*(?:expense|budget|rent)'),
        ('learn with cards', r'flash ?card'),
        ('keep small habits', r'habit|goal')]),
}


def _today(now=None):
    import gumroad_autolist as auto
    return dt.date.fromisoformat(auto.local_day(now))


def year(now=None):
    """The year a kit is made for now, or None outside the season."""
    today = _today(now)
    if (today.month, today.day) >= SEASON[0]:
        return today.year + 1
    return today.year if (today.month, today.day) <= SEASON[1] else None


def label(slug, now=None, saved=''):
    """'Start 2027 Money Kit'. A kit that exists keeps the year in its slug ('start-money-2027')."""
    kind, _, made = slug.rpartition('-')
    return f'Start {made} {KITS[kind][0]}' if kind in KITS else saved


def why(slug, members):
    """One sentence: what each pack in THIS kit is for, in the order to use them. '' when it is no kit."""
    kind = slug.rpartition('-')[0]
    if kind not in KITS:
        return ''
    jobs = [job for job, _m in _choose(kind, members)]
    if len(jobs) != len(members):
        return ''
    return 'Why together: first ' + jobs[0] + ', then ' + (', '.join(jobs[1:-1]) + ' and ' if len(jobs) > 2 else '') + jobs[-1] + '.'


def _choose(kind, items):
    """[(job, item)]: every item at most once, every job at most once; the narrow jobs pick before the wide ones."""
    jobs = KITS[kind][2]
    fits = {job: [i for i in items if re.search(rx, i.name, re.I)] for job, rx in jobs}
    taken, chosen = set(), {}
    for job, _rx in sorted(jobs, key=lambda j: len(fits[j[0]])):
        pick = next((i for i in fits[job] if i.aid not in taken), None)
        if pick:
            taken.add(pick.aid)
            chosen[job] = pick
    return [(job, chosen[job]) for job, _rx in jobs if job in chosen]


def _deep(item):
    import price_advice
    try:
        return price_advice.step_for(price_advice.evidence(item.pack)) != 'small'
    except (OSError, ValueError, TypeError):
        return False


def groups(paid, now=None, taken=(), deep=_deep, first=()):
    """{slug: (label, [members])}. taken: member sets of bundles that exist already; first: packs the weekly decision wants in a kit."""
    made_for = year(now)
    if made_for is None:
        return {}
    good = [p for p in sorted(paid, key=lambda p: (p.aid not in first, p.aid)) if p.price > 0 and not p.sample_parent and not p.bundle_members
            and all(int(y) == made_for for y in re.findall(r'\b20\d\d\b', p.name)) and deep(p)]
    out, sets = {}, {frozenset(t) for t in taken}
    for kind, (_name, least, _jobs) in KITS.items():
        members = [m for _job, m in _choose(kind, good)]
        ids = frozenset(m.aid for m in members)
        if len(members) < least or ids in sets or len({m.currency for m in members}) != 1:
            continue
        sets.add(ids)
        slug = f'{kind}-{made_for}'
        out[slug] = (label(slug), members)
    return out
