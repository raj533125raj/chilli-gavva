#!/usr/bin/env python3
"""V6-D-1/D-2: do the quick tests give the same answer at every hour, in every order and on a slow machine?

  python tools/test_clocks.py --out FILE.json [--files tests.test_a tests.test_b] [--limit 6] [--jobs 1] [--table FILE.md]

Every test file gets one process. In it the file runs first with the real clock; then at 24 clock times (the clock is
put back to that time before each test and goes on from there, so a longer test crosses midnight in its middle); then
in five random orders; then with half of the processor speed. A test whose answer differs is written down.
Goes on where it stopped. A file that needs more than --limit seconds for one round is not a quick one and is left out.

The clock is moved under Python (a small C library loaded before it), so datetime, time, sqlite and child processes all
see the same moment. File dates still come from the real machine: a test that compares both is reported as well.
"""
import argparse
import concurrent.futures
import ctypes
import datetime as dt
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import threading
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_net  # noqa: E402

CLOCKS = {'before midnight in UTC': '2027-01-12T23:59:59', 'before midnight in India': '2027-01-12T18:29:59',
          'just after 05:30 in India': '2027-01-13T00:00:01', '05:30 in UTC': '2027-01-13T05:30:00', 'a minute change': '2027-03-10T09:29:59.700',
          'end of January': '2027-01-31T23:59:58', '28 February': '2027-02-28T10:00:00', 'first of March': '2027-03-01T00:00:30',
          'end of March in India': '2027-03-31T18:29:58', 'month end': '2027-04-30T12:00:00', 'end of June': '2027-06-30T23:30:00',
          'end of September': '2027-09-30T18:45:00', 'end of October': '2027-10-31T00:15:00', 'end of November': '2027-11-30T23:59:58',
          'Sunday morning': '2027-01-03T02:00:00', 'Sunday evening in India': '2027-08-29T15:00:00', 'Sunday to Monday in UTC': '2027-05-09T23:59:59',
          'Saturday to Sunday in India': '2027-05-08T18:29:59', '31 December': '2026-12-31T18:29:59', 'new year in UTC': '2026-12-31T23:59:59',
          'last evening of 2027': '2027-12-31T18:00:00', 'second new year in UTC': '2027-12-31T23:59:59',
          '29 February': '2028-02-29T10:00:00', 'end of 29 February in India': '2028-02-29T18:29:59'}
ORDERS = 5
C_CODE = r'''
#define _GNU_SOURCE
#include <time.h>
#include <sys/time.h>
#include <stdlib.h>
#include <pthread.h>
static double shift = 0; static int ready = 0;
static void start(void) { if (!ready) { const char *text = getenv("V6_CLOCK_SHIFT"); ready = 1; if (text) shift = atof(text); } }
void v6_shift(double seconds) { ready = 1; shift = seconds; }
static void move(struct timespec *t, double by) {
  long long whole = (long long)by; long long nano = t->tv_nsec + (long long)((by - whole) * 1e9);
  t->tv_sec += whole; while (nano < 0) { nano += 1000000000LL; t->tv_sec--; } while (nano >= 1000000000LL) { nano -= 1000000000LL; t->tv_sec++; }
  t->tv_nsec = nano; }
#ifdef __APPLE__
#define SWAP(mine, real) __attribute__((used)) static struct { const void *a; const void *b; } swap_##real \
  __attribute__((section("__DATA,__interpose"))) = { (const void *)mine, (const void *)real };
int my_clock(clockid_t id, struct timespec *t) { int r = clock_gettime(id, t); start(); if (!r && id == CLOCK_REALTIME) move(t, shift); return r; }
int my_day(struct timeval *t, void *zone) { struct timespec s; int r = clock_gettime(CLOCK_REALTIME, &s); start(); move(&s, shift);
  if (t) { t->tv_sec = s.tv_sec; t->tv_usec = s.tv_nsec / 1000; } return r; }
time_t my_time(time_t *out) { struct timespec s; clock_gettime(CLOCK_REALTIME, &s); start(); move(&s, shift); if (out) *out = s.tv_sec; return s.tv_sec; }
int my_wait(pthread_cond_t *c, pthread_mutex_t *m, const struct timespec *until) { struct timespec s = *until; start(); move(&s, -shift); return pthread_cond_timedwait(c, m, &s); }
SWAP(my_clock, clock_gettime) SWAP(my_day, gettimeofday) SWAP(my_time, time) SWAP(my_wait, pthread_cond_timedwait)
#else
#include <dlfcn.h>
int clock_gettime(clockid_t id, struct timespec *t) { static int (*real)(clockid_t, struct timespec *); if (!real) real = dlsym(RTLD_NEXT, "clock_gettime");
  int r = real(id, t); start(); if (!r && id == CLOCK_REALTIME) move(t, shift); return r; }
int gettimeofday(struct timeval *t, void *zone) { struct timespec s; int r = clock_gettime(CLOCK_REALTIME, &s); if (t) { t->tv_sec = s.tv_sec; t->tv_usec = s.tv_nsec / 1000; } return r; }
time_t time(time_t *out) { struct timespec s; clock_gettime(CLOCK_REALTIME, &s); if (out) *out = s.tv_sec; return s.tv_sec; }
#endif
'''


def library(folder):
    """The small C library, made for this machine."""
    source, made = Path(folder) / 'clock.c', Path(folder) / 'clock.so'
    source.write_text(C_CODE)
    subprocess.run(['cc', '-shared', '-fPIC', '-O1', '-o', str(made), str(source)] + ([] if sys.platform == 'darwin' else ['-ldl']),
                   check=True, capture_output=True, timeout=60)
    return made


# ---- inside the process of one test file --------------------------------------------------------------------
def flat(suite):
    import unittest
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from flat(item)
        else:
            yield item


def rounds(name, limit):
    """{'tests', 'seconds', 'differs': [[test, round, why]]} of one test file."""
    import io
    import unittest
    clock = ctypes.CDLL(os.environ['V6_CLOCK_LIBRARY'])
    clock.v6_shift.argtypes = [ctypes.c_double]

    def put(moment):
        shift = 0.0
        clock.v6_shift(0.0)
        if moment:
            shift = dt.datetime.fromisoformat(moment).replace(tzinfo=dt.timezone.utc).timestamp() - time.time()
        clock.v6_shift(shift)
        os.environ['V6_CLOCK_SHIFT'] = repr(shift)

    class Result(unittest.TestResult):
        moment = None

        def startTest(self, test):
            super().startTest(test)
            put(self.moment)

    def forget():
        """A real process loads its files and runs its tests at the same time of day, so each clock time loads them again."""
        for key, module in list(sys.modules.items()):
            # a folder of modules without __init__.py has no file, but it remembers its old modules
            place = getattr(module, '__file__', None) or next(iter(getattr(module, '__path__', ())), None)
            if key != '__main__' and place and Path(place).resolve().is_relative_to(ROOT):
                del sys.modules[key]

    def play(moment=None, shuffle=None):
        if moment:
            put(moment)
            forget()
        suite = unittest.defaultTestLoader.loadTestsFromName(name)
        if shuffle is not None:      # test classes stay together (setUpClass), their order and the order inside them changes
            groups = {}
            for test in flat(suite):
                groups.setdefault(type(test), []).append(test)
            picked, kinds = random.Random(shuffle), list(groups)
            picked.shuffle(kinds)
            for kind in kinds:
                picked.shuffle(groups[kind])
            suite = unittest.TestSuite(test for kind in kinds for test in groups[kind])
        result = Result()
        result.moment, result.buffer = moment, True
        put(moment)
        began = time.monotonic()
        try:
            suite.run(result)
        finally:
            put(None)
        bad = {test.id(): text.strip().splitlines()[-1][:300] for test, text in result.failures + result.errors}
        return bad, result.testsRun, time.monotonic() - began

    out, err = sys.stdout, sys.stderr
    sys.stdout, sys.stderr = io.StringIO(), io.StringIO()
    try:
        first, count, seconds = play()
        again, _count, second = play()
        row = {'tests': count, 'seconds': round(seconds, 2), 'red': sorted(first), 'differs': []}
        plan = [('twice in one process', again)]
        if min(seconds, second) > limit:
            row['left_out'] = 'too slow for a quick test'
        else:
            plan += [(label, play(moment)[0]) for label, moment in CLOCKS.items()]
            forget()
            plan += [(f'order {number}', play(shuffle=number)[0]) for number in range(1, ORDERS + 1)]
            stop = threading.Event()

            def burn():     # Python runs one thread at a time: a second busy one takes half of the speed
                while not stop.is_set():
                    pass
            thread = threading.Thread(target=burn, daemon=True)
            thread.start()
            plan.append(('half speed', play()[0]))
            stop.set()
            thread.join()
        for label, bad in plan:
            row['differs'] += [[test, label, bad.get(test, 'was red, is now green')] for test in sorted(set(bad) ^ set(first))]
    finally:
        sys.stdout, sys.stderr = out, err
    return row


# ---- outside -----------------------------------------------------------------------------------------------
def measure(name, clock, limit, wait):
    env = dict(test_net.without_keys(os.environ), V6_CLOCK_LIBRARY=str(clock), V6_CLOCK_SHIFT='0', CHILLI_TEST='1',
               PYTHONPATH=os.pathsep.join((str(ROOT), str(ROOT / 'tests'))))
    env['DYLD_INSERT_LIBRARIES' if sys.platform == 'darwin' else 'LD_PRELOAD'] = str(clock)
    with tempfile.TemporaryDirectory(prefix='clock_') as home:
        env.update(HOME=home, TMPDIR=home)
        env = test_net.install(env, Path(home) / 'watch')      # no internet, as in every test run
        try:
            done = subprocess.run([sys.executable, str(Path(__file__).resolve()), '--inside', name, '--limit', str(limit)], cwd=ROOT, env=env,
                                  capture_output=True, text=True, timeout=wait)
            return json.loads(done.stdout.strip().splitlines()[-1])
        except subprocess.TimeoutExpired:
            return {'left_out': f'more than {wait} seconds for all rounds'}
        except (ValueError, IndexError):
            return {'left_out': 'did not finish: ' + (done.stderr.strip().splitlines() or ['no answer'])[-1][:200]}


def table(rows):
    whole = {name: row for name, row in rows.items() if 'left_out' not in row}
    lines = ['# Tests that fail by chance', '', f"{len(whole)} quick test files with {sum(row['tests'] for row in whole.values())} tests, each played "
             f"{len(CLOCKS) + ORDERS + 3} times: real clock twice, {len(CLOCKS)} clock times, {ORDERS} random orders, half speed. {len(rows) - len(whole)} files left out (slow).",
             '', '| Test | When it differs | What it says |', '|---|---|---|']
    found = {}
    for row in rows.values():
        for test, label, why in row.get('differs', []):
            found.setdefault(test, ([], why))[0].append(label)
    lines += [f"| {test} | {', '.join(labels)} | {why.replace('|', '/')[:160]} |" for test, (labels, why) in sorted(found.items())]
    return '\n'.join(lines) + '\n'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--inside')
    parser.add_argument('--files', nargs='*')
    parser.add_argument('--out', type=Path)
    parser.add_argument('--table', type=Path)
    parser.add_argument('--limit', type=float, default=6)
    parser.add_argument('--wait', type=int, default=900)
    parser.add_argument('--jobs', type=int, default=1)
    args = parser.parse_args(argv)
    if args.inside:
        print(json.dumps(rounds(args.inside, args.limit)))
        return 0
    rows = json.loads(args.out.read_text()) if args.out and args.out.exists() else {}
    names = args.files if args.files is not None else sorted('tests.' + path.stem for path in (ROOT / 'tests').glob('test_*.py'))
    with tempfile.TemporaryDirectory(prefix='clock_library_') as folder:
        clock = library(folder)
        with concurrent.futures.ThreadPoolExecutor(args.jobs) as pool:
            waiting = {pool.submit(measure, name, clock, args.limit, args.wait): name for name in names if name not in rows}
            for done in concurrent.futures.as_completed(waiting):
                rows[waiting[done]] = done.result()
                print(waiting[done], json.dumps(done.result())[:400], flush=True)
                if args.out:
                    args.out.write_text(json.dumps(rows, indent=1, sort_keys=True))
    if args.table:
        args.table.write_text(table(rows))
    return int(any(row.get('differs') for row in rows.values()))


if __name__ == '__main__':
    raise SystemExit(main())
