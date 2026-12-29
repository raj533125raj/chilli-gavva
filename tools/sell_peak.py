#!/usr/bin/env python3
"""Y6-G-1: the New Year peak day by day on a stand-in shop with 26 live products (nothing real is called).

    python3 tools/sell_peak.py                                  26 December, all four yes-buttons on the first day
    python3 tools/sell_peak.py --start 2026-12-31               the owner says yes on another day
    python3 tools/sell_peak.py --picture docs/y6-pictures/new-year-calendar.png

The four yes-buttons: new files (/autofiles on), new pictures (/pics sheet approve), the New Year code (/newyear) and the refund days (/refund).
Names need no button: the robot repairs a name that does not tell the truth. In this month EVERY product needs a new name, a new file and new pictures
(the worst case; how many of the real 26 still need them only the real shop can say). The daily steps are the robot's own, in its own order.
"""
import argparse
import datetime as dt
import json
import os
from pathlib import Path
import random
import shutil
import sys
import tempfile
from unittest import mock
import zipfile

os.environ.setdefault('CHILLI_TEST', '1')
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools')]
import sell_shop_day as base        # noqa: E402
import sell_second_shop as shops    # noqa: E402

UTC = dt.timezone.utc
TOPICS = ('Wardrobe', 'Meal', 'Reading', 'Garden', 'Travel', 'Cleaning', 'Water', 'Sleep', 'Laundry', 'Recipe', 'Fitness', 'Savings', 'Bills', 'Pantry', 'Birthday',
          'Homework', 'Music', 'Painting', 'Camping', 'Hiking', 'Craft', 'Car', 'Baby', 'Pet', 'Holiday', 'Study')
LAST = dt.date(2027, 1, 15)
WORDS = {'name': 'N', 'file': 'F', 'pictures': 'P', 'refund': 'R', 'other': 'o'}


class Shop(shops.First):
    """The first shop, and for every change the words a person would use."""
    def __init__(self):
        super().__init__()
        self.kinds = []

    def _wrote(self, pid, what):
        super()._wrote(pid, what)
        kind = {'image': 'pictures', 'files': 'file', 'on': 'other', 'off': 'other'}.get(what) if isinstance(what, str) else \
            'name' if 'name' in what else 'refund' if 'refund_period' in what else 'pictures' if 'cover_ids' in what else 'other'
        self.kinds.append((self.writes[-1][0], int(pid[1:]), kind))

    def update_product(self, pid, **fields):
        return self.update_listing(pid, **fields)

    def upload_image(self, pid, path, *, thumbnail=False):
        super().upload_image(pid, path, thumbnail=thumbnail)
        for n, cover in enumerate(self.items[pid]['covers']):
            cover.setdefault('id', f'{pid}-c{n}-{len(self.writes)}')

    def remove_picture(self, pid, picture):
        self.items[pid]['covers'] = [c for c in self.items[pid]['covers'] if c.get('id') != picture]

    def order_pictures(self, pid, ids):
        self.items[pid]['covers'].sort(key=lambda c: ids.index(c.get('id')) if c.get('id') in ids else 99)


def play(start=dt.date(2026, 12, 26), last=LAST, count=26, seed=3, views_first=True, names=True, pictures=True):
    import cover_shop
    import design_review
    import file_upgrade
    import gumroad_autolist as auto
    import gumroad_retitle
    import live_rebuild
    import listing_repairs
    import money_count
    import newyear_offer
    import refund_choice
    import shop_day
    import shop_pictures
    from marketing import pack_numbers
    luck, out = random.Random(seed), dict(days=[], problems=[])
    packs = {n + 1: f'{t} Log Sheet' for n, t in enumerate(TOPICS[:count])}
    first_day = dt.datetime.combine(start, dt.time(4, 30), UTC)
    with tempfile.TemporaryDirectory(prefix='sell-peak-') as folder, mock.patch.multiple(base, PACKS=packs, SAMPLE=900, BUNDLES={}, START=first_day):
        w = base.World(folder, Shop())
        shop = w.shop
        with mock.patch.object(base, 'SAMPLE', 1000):
            w.prepare()
        with auto.connect(w.db) as conn:                               # no free sample in this month: 26 products are for sale
            for table, column in (('gumroad_samples', 'aid'), ('gumroad_attempts', 'aid'), ('approvals', 'id')):
                conn.execute(f'DELETE FROM {table} WHERE {column}=1000')
            conn.execute('DELETE FROM sell_test_sample_links')
        del shop.items['p1000']

        def quick(source, target, name='', members=(), sample=False):
            """Plain coloured pictures of the right size: this month asks WHEN a page changes, not how it looks (tests/test_cxhc* draw the real ones)."""
            from PIL import Image
            target = Path(target)
            target.mkdir(parents=True, exist_ok=True)
            seed_colour = sum(map(ord, name)) % 200
            made = [target / f'{n}.png' for n in range(7)]
            for n, path in enumerate(made):
                Image.new('RGB', (1280, 720) if n < 6 else (1200, 1200), (seed_colour, 30 * n, 90)).save(path)
            return {'style': cover_shop.STYLE, 'covers': made[:6], 'thumb': made[6], 'pin': made[6]}
        # what people opened in the 30 days before, in numbers of the stand-in
        running = {aid: 0 for aid in packs}
        pull = {aid: luck.choice((0, 0, 1, 2, 4, 9)) for aid in packs}
        with auto.connect(w.db) as conn:
            pack_numbers.schema(conn)
            for back in range(31, 0, -1):
                day = (start - dt.timedelta(days=back)).isoformat()
                for aid in packs:
                    running[aid] += luck.randrange(pull[aid] + 1)
                    conn.execute('INSERT INTO pack_numbers VALUES(?,?,?,0)', (aid, day, running[aid]))
        if names:
            for aid, title in packs.items():
                shop.items[f'p{aid}']['name'] = title.replace('Log Sheet', 'Work Spreadsheet')
                with auto.connect(w.db) as conn:
                    conn.execute('UPDATE gumroad_attempts SET title=? WHERE aid=?', (shop.items[f'p{aid}']['name'], aid))
        # the four yes-buttons
        auto.put(file_upgrade.SWITCH, True, w.db)
        if pictures:
            auto.put(design_review.STYLE_KEY, {'version': cover_shop.STYLE, 'state': 'approved'}, w.db)
        newyear_offer.say_yes(20, w.db, first_day)
        refund_choice.choose('14', w.db, first_day)
        done, order = {aid: {} for aid in packs}, money_count.busiest(w.db, first_day) if views_first else {}
        # the stand-in files are tiny; whether a real new file is good is file_upgrade.problems' question, not this calendar's
        with mock.patch.object(file_upgrade, 'problems', lambda *a, **k: []), mock.patch.object(cover_shop, 'write', quick), mock.patch.object(money_count, 'busiest', (lambda *a, **k: order) if not views_first else money_count.busiest):
            for n in range((last - start).days + 1):
                now = shop.now = first_day + dt.timedelta(days=n)
                day, before = auto.local_day(now), len(shop.kinds)
                ready = sorted(packs, key=lambda a: (money_count.turn(a, order), a))[n * live_rebuild.MAX_PER_DAY:(n + 1) * live_rebuild.MAX_PER_DAY]
                for aid in ready:                                             # live_rebuild.run_daily makes three new packs a day
                    here = w.products / live_rebuild.NEW_FILES / str(aid) / 'upload' / f'{aid}-pack'
                    shutil.copytree(w.products / 'upload' / f'{aid}-pack', here, ignore=shutil.ignore_patterns('premium'))
                    with zipfile.ZipFile(here / 'product.zip', 'w') as z:
                        z.writestr('workbook.xlsx', base.workbook(packs[aid].rsplit(' ', 1)[0], tabs=7, rows=14))
                        z.writestr('README.md', f'# {packs[aid]}\n\nOpen the workbook and type in it.\n')
                    shutil.copytree(here, here.parent.parent / here.name)     # the robot stages the pack folder and the upload folder
                    with live_rebuild.connect(w.db) as conn:
                        conn.execute("INSERT INTO live_rebuilds(aid,revision,day,state,reason) VALUES(?,?,?,'ready','')", (aid, 'peak', day))
                for step in (lambda: file_upgrade.run(w.db, w.products, now, shop), lambda: gumroad_retitle.run(w.db, w.products, now, shop),
                             lambda: listing_repairs.run(w.db, w.products, now, shop), lambda: shop_pictures.run(w.db, w.products, now, shop),
                             lambda: refund_choice.run(w.db, now, shop), lambda: newyear_offer.run(w.db, now, shop), lambda: shop_day.run(w.db, now, shop, w.products)):
                    step()
                today = {}
                for _day, aid, kind in shop.kinds[before:]:
                    today.setdefault(aid, set()).add(kind)
                    done[aid].setdefault(kind, day)
                if len(today) > 3:
                    out['problems'].append(f'{len(today)} products changed on {day}')
                out['days'].append(dict(day=day, code=bool(newyear_offer.active(w.db, now)), changed={aid: sorted(kinds) for aid, kinds in sorted(today.items(), key=lambda r: money_count.turn(r[0], order))}))
                for aid in packs:
                    running[aid] += luck.randrange(pull[aid] + 1)
                    with auto.connect(w.db) as conn:
                        conn.execute('INSERT OR REPLACE INTO pack_numbers VALUES(?,?,?,0)', (aid, day, running[aid]))
        codes = [c for rows in shop.codes.values() for c in rows]
        out.update(order=order, done=done, codes=[(c['name'], c['valid_at'], c['expires_at']) for c in codes], pull=pull,
                   left={aid: sorted({'name', 'file', 'pictures'} - set(kinds)) for aid, kinds in done.items() if {'name', 'file', 'pictures'} - set(kinds)})
        return out


def finished(out, share=1.0):
    """The first day on which this share of the products had everything."""
    days = sorted(max(k[x] for x in ('name', 'file', 'pictures')) for k in out['done'].values() if {'name', 'file', 'pictures'} <= set(k))
    need = -(-len(out['done']) * share // 1)
    return days[int(need) - 1] if len(days) >= need else 'not in this time'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--start', default='2026-12-26', type=dt.date.fromisoformat)
    parser.add_argument('--count', default=26, type=int)
    parser.add_argument('--picture')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args(argv)
    out = play(args.start, count=args.count)
    if args.json:
        print(json.dumps(out))
        return 0
    for row in out['days']:
        print(row['day'], 'code ON ' if row['code'] else 'code off', ' '.join(f"#{a}:{''.join(WORDS[k] for k in kinds)}" for a, kinds in row['changed'].items()) or '-')
    print(f"half of the products finished {finished(out, .5)}, all {finished(out)}; not finished {out['left']}; code {out['codes']}; problems {out['problems']}")
    if args.picture:
        import sell_peak_picture
        sell_peak_picture.draw(out, args.picture)
    return 1 if out['problems'] else 0


if __name__ == '__main__':
    raise SystemExit(main())
