"""Y6-C-1: every pack's way from idea to shop, day by day, on the robot's real code (tools/supply_sim.py: stand-in clock, AI and shop).

    python3 tools/sell_way.py --days 60 --seeds 7,11,23     one process per seed
"""
import argparse
import collections
import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools')]


def play(days, seed, mode='good', down=(5, 6)):
    import supply_sim as sim
    out = {'days': [], 'wrong': [], 'stood': {}, 'why': {}, 'ends': {}}
    with tempfile.TemporaryDirectory(prefix='sell-way-') as keep:
        db, products, last = str(Path(keep) / 'robot.db'), Path(keep) / 'products', {}

        def evening(row):
            import listing_days
            import product_repair
            import repair_holds
            now = sim.Clock.now
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                repair_holds.auto_resolve(db, str(products), now)
                product_repair.run_daily(db, str(products), now=now)
                stands = listing_days.run(db, now)
            ways = listing_days.ways(db)
            for aid, (state, why) in ways.items():
                if aid <= 25:
                    continue
                if state != last.get(aid) and state not in listing_days.STEPS[last.get(aid)]:
                    out['wrong'].append([row['day'], last.get(aid), state])
                last[aid] = state
            for aid, state, for_days, why in listing_days.still(db, now, more_than=3):
                if aid > 25:
                    out['stood'][aid] = [state, for_days, why]
            out['days'].append(dict(row, stock=listing_days.stock(db), still=len(stands), gate=listing_days.measured(db, now)))
            print(json.dumps(out['days'][-1]), file=sys.stderr, flush=True)
        result = sim.simulate(days, seed, mode, 3, down, log=evening, keep=keep)
        out['ends'] = dict(collections.Counter(last.values()))
        out['why'], out['holds'] = result['why'], result['holds']
        for aid, row in out['stood'].items():
            row.append(last[aid])
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--days', type=int, default=60)
    parser.add_argument('--seeds', default='7,11,23')
    parser.add_argument('--ai', default='good')
    parser.add_argument('--down', default='5,6', help='days without AI')
    parser.add_argument('--one', action='store_true')
    parser.add_argument('--out', help='folder for the results')
    args = parser.parse_args(argv)
    if args.one:
        print(json.dumps(play(args.days, int(args.seeds), args.ai, tuple(int(d) for d in args.down.split(',') if d))))
        return 0
    jobs = [(seed, subprocess.Popen([sys.executable, __file__, '--one', '--days', str(args.days), '--seeds', seed, '--ai', args.ai, '--down', args.down],
                                    stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)) for seed in args.seeds.split(',')]
    for seed, job in jobs:
        text = job.communicate()[0]
        if job.returncode:
            print(f'seed {seed}: stopped with an error')
            continue
        out = json.loads(text.strip().splitlines()[-1])
        if args.out:
            (Path(args.out) / f'way-{args.ai}-{seed}.json').write_text(text)
        days = out['days']
        print(f"seed {seed}: ideas {sum(d['idea'] for d in days)}, listed {sum(d['listed'] for d in days)}, days with 2 listed {sum(d['listed'] >= 2 for d in days)}/{len(days)}, "
              f"stock least after day 4 {min(d['stock'] for d in days[4:] or days)}, days with 4 in stock {sum(d['stock'] >= 4 for d in days)}, gate at the end {days[-1]['gate']}")
        print('   ends', out['ends'], '| steps that are not on the map', collections.Counter(f'{a}->{b}' for _d, a, b in out['wrong']).most_common(6))
        tally = collections.Counter((state, why.split(':')[0][:60] + (': ' + why.split(':', 1)[1][:50] if ':' in why else ''), end) for state, _n, why, end in out['stood'].values())
        for (state, why, end), n in tally.most_common(12):
            print(f'   stood more than 3 days: {n} x {state} ({why}) -> now {end}')
        print('   refused', dict(list(out['why'].items())[:8]))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
