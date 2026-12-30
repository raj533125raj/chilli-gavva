"""Y6: the four shop gates of the finish line (system_gates.py): G1 first-sale rehearsal, G2 shop and robot's book, G3 two listings a day,
G4 the outside channels. Only saved results are read here; a result older than its limit is not measured any more.

A check saves its own result with save(gate, good, total). Nobody can save a gate as 'passed' in words: ok is worked out from the two numbers.
"""
import datetime as dt

import gumroad_autolist as auto

KEY, CASES = 'money_gate_', 'money_first_sale_cases'
FRESH = {'G1': 7, 'G2': 2, 'G3': 1, 'G4': 7}            # days a result stays true
NEEDS = {'G1': 40, 'G2': None, 'G3': 14, 'G4': 9}       # how many cases a full result has (G2: every product the shop shows)
# One daily step per gate: (module, function). A module that is not there yet is left out, its gate stays 'not measured'.
STEPS = (('money_watch', 'first_sale'), ('shop_day', 'run'), ('listing_days', 'run'), ('switch_board', 'run'))


def save(gate, good, total, db_path=None, now=None):
    """good of total cases passed. For G2 'good' is the number of products without a difference."""
    if gate not in NEEDS or type(good) is not int or type(total) is not int or not 0 <= good <= total:
        raise ValueError('unknown gate result')
    auto.put(KEY + gate, {'day': auto.local_day(now), 'good': good, 'total': total}, db_path)


def _fresh(gate, db_path=None, now=None):
    row = auto.get(KEY + gate, None, db_path)
    try:
        age = (dt.date.fromisoformat(auto.local_day(now)) - dt.date.fromisoformat(row['day'])).days
        good, total = int(row['good']), int(row['total'])
    except (TypeError, KeyError, ValueError):
        return None
    return (good, total) if 0 <= age < FRESH[gate] and total > 0 else None


def first_sale(db_path=None, now=None, play=None):
    """G1: a few of the 40 first-sale cases in every robot run, the oldest results first; all 40 again within a week.

    They are played by tools/sell_first_sale.py in a process of its own: a database of its own, no key, no network."""
    today = dt.date.fromisoformat(auto.local_day(now))
    kept = {int(n): row for n, row in (auto.get(CASES, {}, db_path) or {}).items()}
    age = lambda n: (today - dt.date.fromisoformat(kept[n][0])).days if n in kept else 99
    todo = sorted((n for n in range(1, NEEDS['G1'] + 1) if age(n) >= 3 or age(n) < 0 or not kept[n][1]), key=lambda n: (-age(n), n))
    if todo:
        for n, faults in (play or _play)(todo).items():
            kept[int(n)] = [today.isoformat(), not faults]
        auto.put(CASES, kept, db_path)
    fresh = [row for n, row in kept.items() if 0 <= age(n) < FRESH['G1']]
    if len(fresh) == NEEDS['G1'] or any(not good for _day, good in fresh):
        save('G1', sum(good for _day, good in fresh), len(fresh), db_path, now)
    return len(fresh)


def _play(todo):
    import json
    import os
    from pathlib import Path
    import subprocess
    import sys
    root = Path(__file__).resolve().parent
    clean = {k: os.environ[k] for k in ('PATH', 'HOME', 'SYSTEMROOT') if k in os.environ}
    clean.update(TZ='UTC', LANG='C.UTF-8', CHILLI_TEST='1', PYTHONPATH=str(root))
    done = subprocess.run([sys.executable, str(root / 'tools' / 'sell_first_sale.py'), '--small', '--json', '--seconds', '2.5',
                           '--order', ','.join(map(str, todo[:12]))], cwd=root, env=clean, capture_output=True, text=True, timeout=5)
    return json.loads(done.stdout.strip().splitlines()[-1])


def gates(db_path=None, now=None):
    found = []
    for gate, needed in NEEDS.items():
        result = _fresh(gate, db_path, now)
        if result is None:
            continue
        good, total = result
        if gate == 'G2':
            found.append({'id': gate, 'now': str(total - good), 'ok': good == total})
        else:
            found.append({'id': gate, 'now': f'{good} / {max(total, needed)}', 'ok': good == total >= needed})
    return found


def run(db_path=None, now=None):
    """Once per robot run. Every step keeps its own daily limit; one that fails never stops the next."""
    import importlib
    import importlib.util
    done = []
    for name, function in STEPS:
        try:
            if importlib.util.find_spec(name) is None:
                continue
            getattr(importlib.import_module(name), function)(db_path, now)
            done.append(name)
        except Exception as exc:
            print(f'money watch step {name} skipped: {type(exc).__name__}', flush=True)
    return done


def evening_line(db_path=None, now=None):
    """Money that went back, else what a person changed in the shop, else a review question that is ready, else a gate that is not good any more. Each is told once."""
    import aftersale_drafts
    import gumroad_sales
    import shop_day
    line = gumroad_sales.returns_line(db_path) or shop_day.evening_line(db_path, now) or aftersale_drafts.evening_line(db_path, now)
    if line:
        return line
    told = auto.get(KEY + 'told', {}, db_path)
    fallen = [row for row in gates(db_path, now) if row['ok'] is False and told.get(row['id']) == 'good']
    if not fallen:
        return ''
    return 'Shop check lo theda undi: ' + ', '.join(f"{row['id']} {row['now']}" for row in fallen) + ' (/system 6)'


def mark_reported(db_path=None, now=None):
    import gumroad_sales
    if gumroad_sales.returns_line(db_path):
        auto.put(gumroad_sales.RETURNS, [], db_path)
        return
    import shop_day
    if shop_day.evening_line(db_path, now):
        shop_day.mark_reported(db_path)
        return
    import aftersale_drafts
    if aftersale_drafts.evening_line(db_path, now):
        aftersale_drafts.mark_reported(db_path)
        return
    told = auto.get(KEY + 'told', {}, db_path)
    new = dict(told, **{row['id']: 'good' if row['ok'] else 'bad' for row in gates(db_path, now)})
    if new != told:
        auto.put(KEY + 'told', new, db_path)
