"""brain_models.py - which AI model does which work: by exam marks, by who still answers, and who comes when a model is stopped.

- order() / models(): used by llm_router for every question. Without marks nothing changes. A few answers move a mark only a little.
- A stopped model (the company says so in its own error words) goes to the end the same day; a new one from the company's own list sits the
  entrance exam and works only after it passed.
- gate B2: two or more free AI companies answered today.
"""
import datetime as dt

import brain_exam
import brain_trace

# work of the router -> kinds of the exam that show it
SHOWS = {'review': ('promise', 'judge'), 'draft': ('listing', 'buyer'), 'large': ('listing', 'judge'), 'research': ('buyer', 'form'), 'small': ('form', 'tenglish'),
         'general': ('form', 'tenglish'), 'code': ('form',)}
STEP = 0.15               # smaller differences are chance: the model that answered last stays first
UNKNOWN = 0.7            # what we think of a model before its exam ...
TRUST = 4                # ... counts as much as so many answers
SLOW = 20                 # seconds for one short answer
NEWCOMERS = 2             # new models of one company that may sit the exam at the same time
LISTS = {'Groq': 'groq_model_names', 'Gemini': 'gemini_model_names'}      # companies whose own list the robot can read with its key


def _file(path):
    return path if isinstance(path, str) or hasattr(path, '__fspath__') else None      # the in-memory state of tests has no marks


def value(kinds, task):
    """0..1 for this kind of work; few answers move it only a little."""
    picked = [kinds[k] for k in SHOWS.get(task, ()) if k in kinds] or ([kinds['all']] if 'all' in kinds else [])
    count = sum(n for _, n, _ in picked)
    if not count:
        return UNKNOWN
    share = (sum(s * n for s, n, _ in picked) + UNKNOWN * TRUST) / (count + TRUST)
    return max(0, share - (STEP if sum(t * n for _, n, t in picked) / count > SLOW else 0))


def _bucket(number):
    return -round(number / STEP)


def order(providers, task, path=None):
    """Companies: the recent-success order stays; inside it the better mark for this work comes first."""
    if not _file(path):
        return providers
    best = {}
    bad = brain_exam.nonsense(path)
    for key, kinds in brain_exam.marks(path).items():
        best[key[0]] = max(best.get(key[0], 0), 0 if key in bad else value(kinds, task))
    if not best:
        return providers
    import llm_provider_state
    failing = {}
    for company, _model, state in llm_provider_state.snapshots(path):
        failing.setdefault(company, []).append(not state.get('last_ok') and state.get('streak', 0) > 0)
    return sorted(providers, key=lambda item: (all(failing.get(item[0], [False])), _bucket(best.get(item[0], UNKNOWN))))


def models(company, names, task, path=None):
    """Models of one company, best mark first; stopped ones last, nonsense never; newcomers only after the entrance exam."""
    if not _file(path):
        return names
    found, gone = brain_exam.marks(path), {model for who, model in stopped(path) if who == company}
    names = [model for model in names if (company, model) not in brain_exam.nonsense(path)]      # no answer (then the rules work) is better than nonsense
    new = [m for m in brain_trace.load('new_models', path, default={}).get(company, []) if m not in names and brain_exam.passed_entrance(company, m, path)]
    if not found and not gone:
        return names
    return sorted([*names, *new], key=lambda model: (model in gone, _bucket(value(found.get((company, model), {}), task))))


def stopped(db_path=None):
    """[(company, model)] whose last answer was: this model does not exist any more."""
    import llm_provider_state
    return [(company, model) for company, model, state in llm_provider_state.snapshots(db_path)
            if state.get('last_kind') == 'invalid_model' and not state.get('last_ok')]


def alive(db_path, allowed):
    """Companies whose newest answer worked, or that were never asked."""
    import llm_provider_state
    newest = {}
    for company, _model, state in llm_provider_state.snapshots(db_path):
        if state.get('observed_seq', 0) > newest.get(company, (0, True))[0]:
            newest[company] = (state['observed_seq'], bool(state.get('last_ok')))
    return {company for company, _ in allowed if newest.get(company, (0, True))[1]}


def configured():
    """[(company, model)] that have a key and are switched on."""
    import llm_router
    return [(row['provider'], model) for row in llm_router.provider_status() if row['configured'] and row['provider'] != 'FreeLLMAPI'
            for model in llm_router._provider_models(row['provider'])]


def sitting(db_path=None):
    gone = set(stopped(db_path))
    new = [(company, model) for company, names in brain_trace.load('new_models', db_path, default={}).items() for model in names
           if brain_exam.passed_entrance(company, model, db_path) is not False]
    return [key for key in dict.fromkeys([*new, *configured()]) if key not in gone]


def look_for_new(db_path=None, now=None, names=None):
    """Reads the company's own list of models: on the day a model stops, else once a week. Returns the new names. One network call each."""
    import llm_router
    known, found = configured(), brain_trace.load('new_models', db_path, default={}) or {}
    gone, fresh = stopped(db_path), []
    for company in {c for c, _ in known if c in LISTS}:
        ours = [m for c, m in known if c == company]
        lost = [m for c, m in gone if c == company]
        if brain_trace.load(f'model_list:{company}', db_path, now, 1 if lost else 7) == lost:
            continue
        brain_trace.save(f'model_list:{company}', lost, db_path, now)
        listed = [n for n in (names or getattr(llm_router, LISTS[company]))() if not n.startswith('(')]
        if company == 'Gemini':
            listed = [n for n in listed if 'flash' in n]                # the strong ones are not free
        still = [m for m in found.get(company, []) if m in listed]
        waiting = [m for m in still if brain_exam.passed_entrance(company, m, db_path) is None]
        for name in listed:
            if len(waiting) >= NEWCOMERS:
                break
            if name not in ours and name not in still and (company, name) not in gone:
                still.append(name); waiting.append(name); fresh.append((company, name))
        found[company] = still
    brain_trace.save('new_models', found, db_path, now)
    return fresh


def answered(db_path=None, now=None):
    """Companies that gave at least one answer today (UTC)."""
    day = brain_trace.utc(now).date().isoformat()
    return sorted(row[0] for row in brain_trace._ask('SELECT provider FROM provider_log WHERE day=? AND ok>0', (day,), db_path))


def gate(db_path=None, now=None):
    """B2. Early in the day the last 24 hours count, so that the gate does not turn red every night."""
    when = brain_trace.utc(now)
    names = set(answered(db_path, when))
    if len(names) < 2 and when.hour < 12:
        names |= set(answered(db_path, when - dt.timedelta(days=1)))
    if not names and not brain_trace._ask('SELECT 1 FROM provider_log LIMIT 1', (), db_path):
        return None
    return {'id': 'B2', 'now': f"{len(names)} AI companies answered ({', '.join(sorted(names)) or 'none'})", 'ok': len(names) >= 2}


def line(db_path=None, now=None):
    """One evening line for the owner, only while fewer than two companies are left."""
    row = gate(db_path, now)
    if not row or row['ok']:
        return ''
    names = answered(db_path, now)
    return f"AI: ee roju {names[0]} okkate pani chesindi; inkoti kaavali (/health)." if names else 'AI: ee roju evaru javabu ivvaledu; robot rules tho pani chestondi (/health).'
