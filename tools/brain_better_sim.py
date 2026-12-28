"""python3 -m tools.brain_better_sim [--days 120] [--seeds 40] - does the one loop make the firm better, never worse, and does it forget?

A stand-in AI with good and bad habits: 45 of 100 first drafts pass. Every offered line has a hidden true effect: some help, most do nothing,
some do harm, and one helps only until day 60. The loop sees results only. Drafts a day: 12 (an assumption). It runs the real verdict().
"""
import argparse
import random
import statistics

import brain_better as better

BASE = 0.45
#        effect, stops on day (None = never)
IDEAS = ((.20, None), (0, None), (-.15, None), (.22, 60), (0, None), (.12, None), (-.10, None), (0, None), (.18, None), (0, None), (-.20, None), (.05, None), (0, None), (.15, None))


def firm(days=120, seed=1, a_day=12, loop=True):
    """[share that passed in each 30 days], bad days, states of the ideas"""
    rng, state = random.Random(seed), {n: 'waiting' for n in range(len(IDEAS))}
    order = list(state); rng.shuffle(order)
    cases, passed, kept_day = {n: [] for n in state}, [], {}
    for day in range(days):
        def effect(n):
            return IDEAS[n][0] if IDEAS[n][1] is None or day < IDEAS[n][1] else -.05
        for number in range(a_day):
            chance, sides = BASE, {}
            for n, s in state.items():
                if loop and s in ('trying', 'kept'):
                    sides[n] = better._uses(n, f'{seed}-{day}-{number}', s)
                    chance += effect(n) if sides[n] else 0
            ok = rng.random() < max(.02, min(.93, chance))
            passed.append((day, ok))
            for n, used in sides.items():
                cases[n].append((used, ok))
        for n, s in list(state.items()):
            done = better.verdict(s, cases[n]) if s in ('trying', 'kept') else ''
            if done:
                state[n], cases[n] = done, []; kept_day[n] = day
        busy, kept = (sum(s == w for s in state.values()) for w in ('trying', 'kept'))
        for n in [n for n in order if state[n] == 'waiting'][:max(0, min(better.AT_ONCE - busy, better.KEPT - kept - busy))]:
            state[n] = 'trying'
    return [statistics.mean(ok for day, ok in passed if a <= day < a + 30) for a in range(0, days, 30)], state


def single(effect, seed, base=BASE):
    """One line alone: (verdict, drafts it took)."""
    rng, cases = random.Random(seed), []
    while True:
        used = rng.random() < .5
        cases.append((used, rng.random() < base + effect * used))
        done = better.verdict('trying', cases)
        if done:
            return done, len(cases)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--days', type=int, default=120); parser.add_argument('--seeds', type=int, default=40)
    args = parser.parse_args(argv)
    for effect in (.20, .10, 0, -.10):
        runs = [single(effect, s) for s in range(600)]
        print(f'a line worth {round(100 * effect):+d} points: kept {round(100 * sum(r[0] == "kept" for r in runs) / 600)} of 100, after {round(statistics.mean(r[1] for r in runs))} drafts')
    firms = [firm(args.days, s) for s in range(args.seeds)]
    plain = [firm(args.days, s, loop=False)[0] for s in range(args.seeds)]
    print('passed first review, each 30 days, with the loop:', [round(100 * statistics.mean(f[0][k] for f in firms)) for k in range(args.days // 30)])
    print('without it:                                      ', [round(100 * statistics.mean(p[k] for p in plain)) for k in range(args.days // 30)])
    last = [f[0][-1] - p[-1] for f, p in zip(firms, plain)]
    print(f'firms worse than without the loop in the last 30 days: {sum(x < -.02 for x in last)} of {args.seeds}; worst {round(100 * min(last))} points')
    print(f'the line that stopped helping on day 60 still in use on day {args.days}: {sum(f[1][3] == "kept" for f in firms)} of {args.seeds}; harmful lines in use: {sum(f[1][n] == "kept" for f in firms for n in (2, 6, 10))} of {3 * args.seeds}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
