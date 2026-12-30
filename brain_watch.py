"""brain_watch.py - the AI team inside every robot run: small daily jobs, four gates, at most one evening line.

JOBS: (module, function, every how many days). A module that is not there yet is silent. All together at most MAX_SECONDS per run: what does
not fit today goes first next time. The gates read saved results only (brain_trace.brain_state).
"""
import importlib
import importlib.util
import time

import brain_trace

MAX_SECONDS = 5
JOBS = (('brain_duty', 'beat', 0), ('brain_duty', 'run', 1), ('brain_trace', 'tidy', 1), ('brain_memory', 'harvest', 1), ('brain_board', 'tidy', 1), ('brain_roster', 'measure', 1), ('brain_better', 'review', 1), ('brain_buyers', 'daily', 1))

GATES = ('brain_roster', 'brain_models', 'brain_reader', 'brain_judges')      # B1, B2, B3, B4


def run(db_path=None, now=None):
    """Once per robot run. Returns the names of the jobs that ran."""
    start, done = time.monotonic(), []
    for module, function, days in JOBS:
        key = f'job:{module}.{function}'
        if time.monotonic() - start >= MAX_SECONDS:
            break
        if importlib.util.find_spec(module) is None or (days and brain_trace.load(key, db_path, now, days - 0.05)):
            continue
        try:
            getattr(importlib.import_module(module), function)(db_path, now=now)
            if days:
                brain_trace.save(key, 'ok', db_path, now)
            done.append(module + '.' + function)
        except Exception as exc:                       # one broken job never stops the others
            print(f'brain job {key} skipped: {type(exc).__name__}', flush=True)
    return done


def gates(db_path=None, now=None):
    found = []
    for module in GATES:
        try:
            if importlib.util.find_spec(module) is not None:
                found.append(importlib.import_module(module).gate(db_path, now))
        except Exception as exc:
            print(f'brain gate {module} skipped: {type(exc).__name__}', flush=True)
    return [row for row in found if row]


def evening_line(db_path=None, now=None):
    import brain_better
    import brain_models
    return brain_models.line(db_path, now) or brain_better.line(db_path)


def mark_reported(db_path=None):
    import brain_better
    brain_better.told(db_path)
