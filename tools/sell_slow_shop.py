#!/usr/bin/env python3
"""Y6 endless list: a month in which every second answer of the shop is slow.

The workflow gives the money step 300 seconds and then cuts it. Here the clock is made up: every second question to the stand-in shop costs --seconds, the steps run in
the order of gumroad_autolist.main, and a run is cut at 300 seconds. Counted: on how many days the run reached today's listing, the sales and the daily look.

  python3 tools/sell_slow_shop.py --days 31 --products 34 --seconds 0,5,10,20
"""
import argparse
import contextlib
import io
from pathlib import Path
import sys
import time
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools')]
import sell_year                    # noqa: E402

LIMIT = 300


class Cut(BaseException):
    """The workflow ends the step; no line of the robot can catch it."""


def play(days=31, products=34, seconds=10.0, limit=LIMIT):
    import gumroad_autolist as auto
    clock = {'run': 0.0, 'all': 0.0, 'asks': 0}
    real, up = time.monotonic, sell_year.Shop._up

    def slow_up(shop):
        clock['asks'] += 1
        spend(seconds if clock['asks'] % 2 else .3)
        up(shop)

    def spend(some):
        clock['run'] += some
        clock['all'] += some
        if clock['run'] > limit:
            raise Cut()
    reached, cut, longest = {name: set() for name in ('listing', 'sales', 'daily look')}, 0, 0.0
    with mock.patch.object(sell_year.Shop, '_up', slow_up), mock.patch('time.monotonic', lambda: real() + clock['all']), contextlib.redirect_stdout(io.StringIO()):
        with sell_year.world(products) as (w, shop):
            for day in range(days):
                for hour in (0, 10):
                    now = shop.now = sell_year.START + sell_year.dt.timedelta(days=day, hours=hour)
                    clock['run'] = 0.0
                    try:
                        for name, call in steps(auto, w, shop, now):
                            call()
                            if name in reached:
                                reached[name].add(day)
                    except Cut:
                        cut += 1
                    longest = max(longest, clock['run'])
            import shop_day
            looked = (auto.get(shop_day.KEY, {}, w.db) or {})
            when = {**(looked.get('last') or {}), **dict.fromkeys(looked.get('seen') or [], looked.get('day', ''))}
    return dict(seconds=seconds, days=days, products=products, runs=days * 2, cut=cut, longest=round(longest), asks_a_run=round(clock['asks'] / days / 2),
                **{name: len(rows) for name, rows in reached.items()}, last_look=looked.get('day') if looked.get('complete') else 'not complete',
                looked_at=len(when), oldest_look=min(when.values(), default=''), last_day=looked.get('day', ''))


def module_run(auto, module, w, shop, now):
    if getattr(auto, 'care_over', lambda: False)():
        return
    with contextlib.suppress(auto.APIError):
        module.run(w.db, w.products, now, shop)


def steps(auto, w, shop, now):
    """The shop steps in the order of gumroad_autolist.main; today's listing is a stand-in of eight questions (create, file, pictures, switch on, read back)."""
    import file_upgrade
    import gumroad_retitle
    import gumroad_sales
    import listing_repairs
    import shop_day
    import shop_pictures
    work = (('files', file_upgrade), ('names', gumroad_retitle), ('repairs', listing_repairs), ('pictures', shop_pictures))

    def old_pages():
        with auto.care() if hasattr(auto, 'care') else contextlib.nullcontext():
            for _name, module in work:
                module_run(auto, module, w, shop, now)
    rows = [('old pages', old_pages), ('listing', lambda: [shop.list_products() for _ in range(8)]), ('sales', lambda: gumroad_sales.watch(w.db, now, shop, lambda text: True))]
    return rows + [('daily look', lambda: shop_day.run(w.db, now, shop, w.products))]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--days', type=int, default=31)
    parser.add_argument('--products', type=int, default=34)
    parser.add_argument('--seconds', default='0,5,10,20')
    args = parser.parse_args(argv)
    for some in args.seconds.split(','):
        row = play(args.days, args.products, float(some))
        print(' | '.join(f'{k} {v}' for k, v in row.items()), flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
