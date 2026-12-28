"""brain_watch.py - the AI team inside every robot run: small daily jobs, four gates, at most one evening line.

JOBS: (module, function, every how many days). A module that is not there yet is silent. All together at most MAX_SECONDS per run: what does
not fit today goes first next time. The gates read saved results only (brain_trace.brain_state).
"""
import importlib
import importlib.util
import time

import brain_trace

MAX_SECONDS = 5
JOBS = (('brain_trace', 'tidy', 1),)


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
            brain_trace.save(key, 'ok', db_path, now)
            done.append(module + '.' + function)
        except Exception as exc:                       # one broken job never stops the others
            print(f'brain job {key} skipped: {type(exc).__name__}', flush=True)
    return done


def gates(db_path=None, now=None):
    return []


def evening_line(db_path=None, now=None):
    return ''


def mark_reported(db_path=None):
    return None
