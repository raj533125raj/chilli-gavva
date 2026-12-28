"""python3 -m tools.brain_reader_train [--save] - learns the weights of brain_reader from the OPEN part of the exam and says how good they are.

Checked by leaving out one fifth at a time. The unseen part is only counted (--unseen), never shown and never used for learning.
"""
import argparse
import json
import math
import random
import zlib
from pathlib import Path

import brain_reader as reader

EXAM = Path(__file__).with_name('brain_reader_exam.json')
OWN = ('community_answers.json', 'pin_texts.json', 'short_scripts.json', 'short_scripts_january.json')
LIGHT = 1.0                    # an own sentence counts as much as an exam sentence


def load(part='open'):
    data = json.loads(EXAM.read_text())
    # 'street': 300 sentences in the tone of reviews and shop pages; the even numbers are learned from, the odd ones only counted
    rows = data['open'] + [s for s in data['street'] if s['id'] % 2 == 0] if part == 'open' else [s for s in data['street'] if s['id'] % 2] if part == 'street' else data[part]
    return [(s['text'], facts(data['packs'][s['pack']]), s['risky'], s['kind']) for s in rows]


def _strings(value):
    if isinstance(value, str):
        yield value
    else:
        for part in value.values() if isinstance(value, dict) else value if isinstance(value, list) else ():
            yield from _strings(part)


def own():
    """Honest sentences the shop already uses (page texts, pins, scripts, answers): they must never be stopped."""
    found = dict.fromkeys(json.loads(EXAM.read_text())['own'])
    for name in OWN:
        for text in _strings(json.loads((EXAM.parents[1] / name).read_text())):
            found.update(dict.fromkeys(p for line in reader.split(text) for p in line if len(p.split()) > 3))
    return [(text, '', False, 'own') for text in found]


def held(text):
    """Every fourth own sentence is kept back from learning."""
    return zlib.crc32(text.encode()) % 4 == 0


def facts(pack):
    names = pack['files']
    return {'files': [*names, 'README.md', 'LICENSE.txt'], 'buyer_files': names, 'formats': list(dict.fromkeys(n.rsplit('.', 1)[-1] for n in names)), 'about': pack['about'],
            'sheets': {names[0]: pack['sheets']} if pack.get('sheets') else {}, 'sheet_count': len(pack.get('sheets') or []), 'pages': {names[0]: pack['pages']} if pack.get('pages') else {},
            'headings': {}, 'nested': {}, 'topic': pack['topic'], 'product_name': pack['topic'], 'buyer': pack['buyer']}


def learn(rows, rounds=60, rate=0.25, hold=0.01, seed=3):
    """Plain logistic regression; rare features count little (hold back = l2)."""
    rows = [(reader.features(text, about), 1.0 if risky else 0.0, LIGHT if kind == 'own' else 1) for text, about, risky, kind in rows]
    seen, w, speed, rng = {}, {}, {}, random.Random(seed)
    for f, _, _ in rows:
        for name in f:
            seen[name] = seen.get(name, 0) + 1
    rows = [({n: v for n, v in f.items() if seen[n] >= 2}, y, much) for f, y, much in rows]
    for _ in range(rounds):
        rng.shuffle(rows)
        for f, y, much in rows:
            p = 1 / (1 + math.exp(-max(-30, min(30, sum(w.get(n, 0) * v for n, v in f.items())))))
            for n, v in f.items():
                g = much * (p - y) * v + hold * w.get(n, 0) * (1 if n != 'bias' else 0)
                speed[n] = speed.get(n, 1e-6) + g * g
                w[n] = w.get(n, 0) - rate * g / math.sqrt(speed[n])
    return {n: round(v, 3) for n, v in w.items() if abs(v) >= 0.02}


def judge(weights, rows):
    reader._CACHE.clear(); reader._CACHE.update(weights=weights, limit=.5, strict=.5)
    return [(reader.weigh(text, about), risky, text, kind) for text, about, risky, kind in rows]


def limit_for(scored, share):
    """The lowest limit that stops at most `share` of the honest sentences."""
    honest = sorted((s for s, risky, *_ in scored if not risky), reverse=True)
    return round(honest[int(len(honest) * share)] + 1e-4, 4)


def caught(scored, limit):
    risky, honest = [s for s, r, *_ in scored if r], [s for s, r, *_ in scored if not r]
    return sum(s >= limit for s in risky) / len(risky), sum(s >= limit for s in honest) / len(honest)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--save', action='store_true')
    parser.add_argument('--unseen', action='store_true', help='count the unseen part with the saved weights')
    parser.add_argument('--misses', action='store_true')
    args = parser.parse_args(argv)
    if args.unseen:
        model = reader._model()
        for part in ('unseen', 'street'):
            scored = [(reader.weigh(t, f), r, t, k) for t, f, r, k in load(part)]
            print(part, 'part: caught %.0f%%, honest stopped %.1f%%' % tuple(100 * x for x in caught(scored, model['limit'])), '| strict: %.0f%%, %.1f%%' % tuple(100 * x for x in caught(scored, model['strict'])))
        return 0
    rows, ours = load(), own()
    known, kept_back = [r for r in ours if not held(r[0])], [r for r in ours if held(r[0])]
    random.Random(5).shuffle(rows)
    scored, extra = [], []
    for part in range(5):
        weights = learn([r for i, r in enumerate(rows) if i % 5 != part] + known)
        scored += judge(weights, [r for i, r in enumerate(rows) if i % 5 == part])
        extra += judge(weights, kept_back)
    limit = max(limit_for(scored, 0.01), limit_for(extra, 0.001))      # surer than for 99 of 100 honest sentences that were left out
    strict = sorted(s for s, r, *_ in scored if r)[int(sum(r for _, r, *_ in scored) * 0.04)]
    print('left-out fifths: caught %.0f%%, honest stopped %.1f%%' % tuple(100 * x for x in caught(scored, limit)), '| strict: %.0f%%, %.1f%%' % tuple(100 * x for x in caught(scored, strict)), limit, round(strict, 4))
    print(f'own sentences: {len(ours)}, kept back {len(kept_back)}, of these stopped {sum(s >= limit for s, *_ in extra) / 5:.1f}')
    if args.misses:
        for s, risky, text, kind in [r for r in sorted(scored) if r[1] and r[0] < limit][:45] + [r for r in sorted(scored, reverse=True) if not r[1]][:20]:
            print(f'{s:.2f} {"RISKY " if risky else "honest"} {kind[:9]:9} {text}')
    if args.save:
        model = dict(limit=limit, strict=round(strict, 4), weights=learn(rows + known))
        reader.WEIGHTS.write_text(json.dumps(model, separators=(',', ':'), sort_keys=True) + '\n')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
