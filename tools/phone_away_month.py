#!/usr/bin/env python3
"""Y3-F-2: thirty days without any answer of the owner, with the real shop code, real packs and every switch ON.

  python tools/phone_away_month.py [--days 30] [--packs 12] [--json FILE]       (about 15 seconds for each day)

tools/month_rehearsal.py plays shop, listings, samples, repairs, cards and limits against a stand-in shop. This adds what waits for him:
new Drafts and ideas every day, the 24-hour decisions and the away mode. Nobody writes, nobody presses.
"""
import argparse
import collections
import json
import os
import sys
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault('CHILLI_TEST', '1')
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools')]


def play(days=30, packs=12, log=print):
    import auto_approve
    import away_mode
    import cowork_channel
    import month_rehearsal as month
    import phone_later
    import phone_month
    real, seen, rows, ends = cowork_channel.queue, set(), [], {}

    def queue(db_path=None, now=None, path=None):
        day = (now - month.START).days
        if not seen:
            away_mode.seen(db_path, month.START)
        if day not in seen:
            seen.add(day)
            phone_month.arrive(day, db_path, now)
        auto_approve.auto_decide_drafts(db_path, now)
        out = real(db_path, now, path)
        phone_later._save([], db_path)
        rows.append((day, *phone_month.open_questions(db_path, now)))
        ends.update(state=away_mode.state(db_path), card=away_mode.card(db_path, now), kinds=dict(collections.Counter(i['kind'] for i in __import__('guardrails').pending(db_path))))
        return out
    with patch.object(cowork_channel, 'queue', side_effect=queue):
        found = month.play(days, packs, log=log)
    found.update({'away by itself': ends.get('state'), 'return card': ends.get('card'), 'open at the end': ends.get('kinds'), 'longest wait hours': round(max(h for _d, _n, h in rows)),
                  'open questions per day': [max(n for d, n, _h in rows if d == day) for day in range(days)]})
    return found


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--days', type=int, default=30)
    parser.add_argument('--packs', type=int, default=12)
    parser.add_argument('--json', type=Path)
    args = parser.parse_args(argv)
    found = play(args.days, args.packs, lambda text: print(text, flush=True))
    if args.json:
        args.json.write_text(json.dumps(found, indent=1, ensure_ascii=False, default=str))
    for name in ('new listings', 'products in the shop', 'messages', 'most messages in a day', 'longest wait hours', 'open questions per day', 'open at the end', 'never for sale', 'problems', 'return card'):
        print(f'{name}: {found[name]}')
    return 1 if found['problems'] else 0


if __name__ == '__main__':
    raise SystemExit(main())
