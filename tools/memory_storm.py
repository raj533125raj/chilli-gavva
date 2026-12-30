#!/usr/bin/env python3
"""Months of saves with random failures (Y1 list): one save a day, and about every third day something goes wrong.

  python3 tools/memory_storm.py --months 1000 [--workers 5] [--seed 1]

After every single day a new machine must open one whole pair: the save of that day, or, when the program died or two savers
met, one of the two last ones. At the end of the month a day of that month must come back from the release. Failures: the
program is killed at a random moment, the disk is full, GitHub does not answer, the line breaks, a second saver, a wrong clock.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
import datetime as dt
from pathlib import Path
import random
import shutil
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import state_store as store                      # noqa: E402
from tools import memory_back, memory_plug as plug    # noqa: E402

FAULTS = ('dead', 'full', 'away', 'cut', 'second saver', 'clock')


def month(seed, days=30):
    """(what is wrong or '', {fault: how often}) for one month."""
    dice, count = random.Random(seed), dict.fromkeys(FAULTS, 0)
    mode = dice.choice(plug.MODES)
    with tempfile.TemporaryDirectory(prefix='memory-storm-') as folder:
        place, known = plug.Place(folder), 8
        place.make(mode)
        machine = place.machine()
        for day in range(1, days + 1):
            now, number = plug.DAY + dt.timedelta(days=day), 100 + day
            hub = lambda now=now, **fault: place.client(now=lambda: now, **fault)               # noqa: E731
            fault, allowed = dice.choice(FAULTS) if dice.random() < 0.33 else '', (number,)
            try:
                store.restore_archive(machine, hub())
                if fault in ('dead', 'full'):
                    plug.accident(lambda: place.save(machine, number, mode, now, hub()), dice.randint(1, 45), fault)
                    allowed = (known, number)
                elif fault == 'second saver':
                    other = place.machine()
                    store.restore_archive(other, hub())
                    place.save(machine, number, mode, now, hub())
                    if place.save(other, 900, mode, now, hub()):
                        return f'day {day}: the second saver was not stopped', count
                else:
                    broken = {'away': {'away': True}, 'cut': {'break_after': dice.randint(0, 3000)}}.get(fault, {})
                    place.save(machine, number, mode, now + dt.timedelta(days=dice.randint(-900, 900)) if fault == 'clock' else now, hub(**broken))
                if fault:
                    count[fault] += 1
                found = place.number(hub())
            except Exception as exc:                    # any error on a day is what this tool looks for
                return f'day {day} ({mode}, {fault or "normal day"}): {type(exc).__name__}: {exc}', count
            if found not in allowed:
                return f'day {day} ({mode}, {fault or "normal day"}): opens save {found}, expected {allowed}', count
            known = found
            for path in Path(folder).glob('machine-*'):
                shutil.rmtree(path)                     # every run is a new machine
            machine = place.machine()
        if mode == 'release':
            days_back = memory_back.in_release(hub())
            if not days_back:
                return 'no day of the month can come back', count
    return '', count


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--months', type=int, default=20)
    parser.add_argument('--workers', type=int, default=5)
    parser.add_argument('--seed', type=int, default=1)
    args = parser.parse_args(argv)
    total, bad = dict.fromkeys(FAULTS, 0), []
    with ProcessPoolExecutor(args.workers) as pool:
        for seed, (wrong, count) in zip(range(args.seed, args.seed + args.months), pool.map(month, range(args.seed, args.seed + args.months))):
            for name, often in count.items():
                total[name] += often
            if wrong:
                bad.append(seed)
                print(f'month {seed}: {wrong}', flush=True)
    print(f'{args.months} months, {len(bad)} with a problem; failures made: ' + ', '.join(f'{n} {c}' for n, c in total.items()))
    return int(bool(bad))


if __name__ == '__main__':
    raise SystemExit(main())
