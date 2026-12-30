"""brain_better.py - one door for every idea that wants to make the firm better.

Rejects (L1), weekly review (L2), sales and views (L3), the Doctor (L4) and the prompt improver hand in ONE line each: offer(). The line is tried on
half of the next drafts. The other half is written as before. What counts is one thing: did the draft pass its FIRST review?

How many cases are enough? 20 on each side for a first look, 60 for the last. With fewer than 20 a lucky row of three or four drafts already looks
like a win; with 60 a line that lifts 45 % to 65 % is found 84 times in 100,
and a line that does nothing slips in 13 times in 100 (tools/brain_better_sim.py) - those are found by the fifth draft below.
Kept lines are never finished: every fifth draft is still written without them. A line that stopped helping is taken back by itself.
Code changes never come through here; they stay proposals for the owner. OFF until /cube better on.
"""
import hashlib
import math

import brain_trace

SWITCH = 'switch:better'
LOOKS, FULL = (20, 30, 40, 60), 60        # cases on the smaller side
AT_ONCE, KEPT = 3, 5                      # lines on trial / lines in use
SURE, FAIR = 2.0, 1.3                     # how clear a win must be: early / at the last look
CONTROL = 25                              # fresh cases without a kept line before it is judged again
WINDOW = 160                              # a kept line is judged by its newest cases only


def connect(db_path=None):
    conn = brain_trace.connect(db_path)
    conn.execute("CREATE TABLE IF NOT EXISTS brain_trials(id INTEGER PRIMARY KEY, area TEXT NOT NULL, text TEXT NOT NULL, source TEXT, state TEXT NOT NULL DEFAULT 'waiting', "
                 'ts TEXT NOT NULL, decided TEXT, why TEXT, told INTEGER NOT NULL DEFAULT 0, UNIQUE(area, text))')
    conn.execute('CREATE TABLE IF NOT EXISTS brain_trial_cases(id INTEGER PRIMARY KEY, trial INTEGER NOT NULL, item TEXT NOT NULL, used INTEGER NOT NULL, ok INTEGER, ts TEXT, UNIQUE(trial, item))')
    return conn


def _stamp(now=None):
    return brain_trace.stamp(brain_trace.utc(now))


def is_on(db_path=None):
    return brain_trace.load(SWITCH, db_path) == 'on'


def switch(on, db_path=None):
    brain_trace.save(SWITCH, 'on' if on else 'off', db_path)


def offer(area, text, source, db_path=None, now=None):
    """Hand in one line. True when it is new. Each line gets one chance."""
    text = ' '.join(str(text or '').split())
    if not 10 <= len(text) <= 400:
        return False
    with connect(db_path) as conn:
        return bool(conn.execute('INSERT OR IGNORE INTO brain_trials(area,text,source,ts) VALUES(?,?,?,?)', (area, text, source, _stamp(now))).rowcount)


def _uses(trial, item, state):
    """The same draft always lands on the same side."""
    number = int(hashlib.sha256(f'{trial}|{item}'.encode()).hexdigest()[:8], 16)
    return number % 2 == 0 if state == 'trying' else number % 5 != 0


def lines(area, item, db_path=None, now=None):
    """The lines for this one draft; the side it is on is written down."""
    if not is_on(db_path):
        return []
    found = []
    with connect(db_path) as conn:
        for trial, text, state in conn.execute("SELECT id,text,state FROM brain_trials WHERE area=? AND state IN ('trying','kept') ORDER BY id", (area,)).fetchall():
            used = _uses(trial, item, state)
            conn.execute('INSERT OR IGNORE INTO brain_trial_cases(trial,item,used,ts) VALUES(?,?,?,?)', (trial, str(item), int(used), _stamp(now)))
            if used:
                found.append(text)
    return found


def block(area, item, db_path=None, now=None):
    found = lines(area, item, db_path, now)
    return '\nTeam lines (follow them):\n' + '\n'.join('- ' + line for line in found) if found else ''


def result(item, ok, db_path=None):
    """The first review of this draft. Later ones do not count."""
    with connect(db_path) as conn:
        return conn.execute('UPDATE brain_trial_cases SET ok=? WHERE item=? AND ok IS NULL', (int(bool(ok)), str(item))).rowcount


def drop(item, db_path=None):
    """Written by the robot's own rules, not by an AI: says nothing about a line for the AI."""
    with connect(db_path) as conn:
        conn.execute('DELETE FROM brain_trial_cases WHERE item=? AND ok IS NULL', (str(item),))


def compare(cases):
    """cases = [(used, ok)] -> (n with, share with, n without, share without, how clear). Clear = difference / its normal wobble."""
    yes, no = [ok for used, ok in cases if used], [ok for used, ok in cases if not used]
    if not yes or not no:
        return len(yes), 0, len(no), 0, 0
    a, b = (sum(yes) + 1) / (len(yes) + 2), (sum(no) + 1) / (len(no) + 2)
    return len(yes), sum(yes) / len(yes), len(no), sum(no) / len(no), (a - b) / math.sqrt(a * (1 - a) / (len(yes) + 2) + b * (1 - b) / (len(no) + 2))


def verdict(state, cases):
    """'kept', 'dropped' or '' (go on). cases oldest first."""
    n_with, _, n_without, _, clear = compare(cases if state == 'trying' else cases[-WINDOW:])
    if state == 'kept':
        return 'dropped' if n_without >= CONTROL and clear < 0.25 else ''
    small = min(n_with, n_without)
    if small < LOOKS[0]:
        return ''
    if small >= FULL:
        return 'kept' if clear >= FAIR else 'dropped'
    return 'kept' if clear >= SURE else 'dropped' if clear <= -0.3 else ''


def gather(db_path=None, now=None):
    """L1 to L4 and the prompt improver, once a day. Only lines for texts; the rest stays with the owner."""
    new = 0
    import improver
    for tweak in improver.MUTATIONS:
        new += offer('writer', tweak, 'prompt', db_path, now)
    import improver_loop
    seen = improver_loop.analyze_database(db_path, 30, now)                                # rejects, checker, truth check, retries (L1, L2, L4)
    with improver_loop.connect(db_path) as conn:
        for cand in improver_loop.group_candidates(seen)[:5]:
            change = improver_loop.concrete_change(cand, conn)
            if change and cand['category'] in ('writer', 'checker', 'general'):
                new += offer('writer', change['rule'], 'rejects', db_path, now)
    import learning_loop                                                                   # sales, views and approvals (L3)
    for dimension, words in (('format', 'When the topic leaves the format open, prefer: '), ('audience', 'When the topic leaves the buyer open, write for: ')):
        good = [name for name, weight in learning_loop.get_dimension_weights(dimension, db_path=db_path).items() if weight >= 1.15]
        if good:
            new += offer('writer', words + str(good[0]).replace('_', ' ') + '.', 'sales', db_path, now)
    return new


def review(db_path=None, now=None):
    """Once a day: take in new ideas, decide what is ripe, start the next trial."""
    if not is_on(db_path):
        return []
    try:
        gather(db_path, now)
    except Exception as exc:
        print(f'better: no new ideas ({type(exc).__name__})', flush=True)
    stamp, moved = _stamp(now), []
    with connect(db_path) as conn:
        for trial, text, state in conn.execute("SELECT id,text,state FROM brain_trials WHERE state IN ('trying','kept') ORDER BY id").fetchall():
            cases = conn.execute('SELECT used,ok FROM brain_trial_cases WHERE trial=? AND ok IS NOT NULL ORDER BY id', (trial,)).fetchall()
            done = verdict(state, cases)
            if done:
                n1, a, n2, b, _ = compare(cases if state == 'trying' else cases[-WINDOW:])
                conn.execute('UPDATE brain_trials SET state=?, decided=?, why=?, told=0 WHERE id=?', (done, stamp, f'{round(100 * a)}% of {n1} with, {round(100 * b)}% of {n2} without', trial))
                conn.execute('DELETE FROM brain_trial_cases WHERE trial=?', (trial,))      # a kept line starts a fresh count
                moved.append((trial, done))
        busy, kept = (conn.execute('SELECT COUNT(*) FROM brain_trials WHERE state=?', (s,)).fetchone()[0] for s in ('trying', 'kept'))
        for (trial,) in conn.execute("SELECT id FROM brain_trials WHERE state='waiting' ORDER BY CASE source WHEN 'rejects' THEN 0 WHEN 'sales' THEN 1 ELSE 2 END, id LIMIT ?",
                                     (max(0, min(AT_ONCE - busy, KEPT - kept - busy)),)).fetchall():
            conn.execute("UPDATE brain_trials SET state='trying' WHERE id=?", (trial,))
            moved.append((trial, 'trying'))
    for trial, state in moved:
        if state != 'trying':
            brain_trace.note('prompts', state == 'kept', f'line:{trial}', '' if state == 'kept' else 'score_low', now=now, db_path=db_path)
    return moved


def line(db_path=None):
    """One owner line when something was decided, else ''."""
    rows = brain_trace._ask("SELECT state,why FROM brain_trials WHERE told=0 AND state IN ('kept','dropped') ORDER BY decided DESC, id DESC", (), db_path)
    if not rows:
        return ''
    words = {'kept': 'unchanu, baaga panichesindi', 'dropped': 'teesesanu, help avvaledu'}
    return f'Team kotha rule try chesindi: {words[rows[0][0]]} ({rows[0][1]}).'


def told(db_path=None):
    with connect(db_path) as conn:
        conn.execute("UPDATE brain_trials SET told=1 WHERE state IN ('kept','dropped')")


def status(db_path=None):
    rows = brain_trace._ask('SELECT state,COUNT(*) FROM brain_trials GROUP BY state', (), db_path)
    return dict(rows)
