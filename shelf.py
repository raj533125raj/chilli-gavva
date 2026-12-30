"""U6-F-1: the order on the shelf. first(db) = the 8 products a stranger should see first; doubles(db) = products that say the
same as a better one, for ONE question to the owner. Reading only, except run(), which takes off what the owner said yes to
(at most 3 products a day together with every other change; /relist N brings one back).

    python3 shelf.py --out shelf.json        # titles, links and pack numbers only; no prices
"""
import json
import sys

import gumroad_autolist as auto

COUNT, KEY, PICTURES = 8, 'shelf_answers', 'shelf_pictures'


def refresh(live, db_path=None):
    """Remember which live products have a picture of their own (live = the store's product list)."""
    from listing_audit import image_urls
    auto.put(PICTURES, {str(p.get('id')): bool(image_urls(p)) for p in live}, db_path)


def _rows(db_path=None, products_dir=None, now=None):
    import datetime as dt
    import next_step
    import price_advice
    import public_store
    import season
    day = dt.date.fromisoformat(auto.local_day(now))
    pictures = auto.get(PICTURES, {}, db_path) or {}
    hidden = {str(h.get('id')) for h in (auto.get(public_store.STATE_KEY, {}, db_path) or {}).get('hidden') or []}
    peaks = {p['key']: n for n, p in enumerate(season.active_peaks(day))}
    records, out = auto.records(db_path), []
    for row in price_advice.table(db_path, products_dir):
        if row['product_id'] in hidden:
            continue
        peak = season.peak_of(row['title'], day)
        size = 0
        try:
            folder = price_advice._folder(row['aid'], db_path, products_dir)
            size = {'small': 0, 'full': 1, 'deep': 2}[price_advice.step_for(price_advice.evidence(folder))] if folder else 0
        except (OSError, ValueError, KeyError, TypeError):
            pass
        out.append(dict(aid=row['aid'], product_id=row['product_id'], title=row['title'], url=str(records[row['aid']].get('url') or ''),
                        season=peaks.get(peak['key'], 99) if peak else 99, size=2 if row['step'] == 'bundle' else size,
                        picture=pictures.get(row['product_id']), topic=next_step.topic(row['title']) or f'#{row["aid"]}'))
    return out


def _best(row):
    """Picture first (a grey box sells nothing), then season, then how much is inside, then the older link."""
    return ({True: 0, None: 1, False: 2}[row['picture']], row['season'] == 99, -row['size'], row['season'], row['aid'])


def _same(a, b):
    import listing_crosssell
    one, two = listing_crosssell._words(a), listing_crosssell._words(b)
    return bool(one and two) and len(one & two) / len(one | two) >= 0.75


def groups(rows, bundles):
    """[[best, double, ...]] of single packs whose names say the same."""
    out = []
    for row in sorted((r for r in rows if r['aid'] not in bundles), key=lambda r: (-r['size'], *_best(r))):
        home = next((g for g in out if _same(g[0]['title'], row['title'])), None)
        home.append(row) if home else out.append([row])
    return [g for g in out if len(g) > 1]


def first(db_path=None, products_dir=None, now=None, rows=None):
    """The 8 rows a stranger should see first: different topics before a second one of the same topic, no doubles."""
    import gumroad_bundles
    rows = _rows(db_path, products_dir, now) if rows is None else rows
    bundles = {b['aid'] for b in gumroad_bundles.rows(db_path)}
    twins = {r['aid'] for g in groups(rows, bundles) for r in g[1:]}
    ordered, new, more, seen = sorted((r for r in rows if r['aid'] not in twins), key=_best), [], [], set()
    for row in ordered:
        topic = 'bundle' if row['aid'] in bundles else row['topic']
        (more if topic in seen else new).append(row)
        seen.add(topic)
    front = auto.get('shelf_front', [], db_path) or []             # what was really sold, and its neighbours (money_card)
    # a second pack of a topic with a picture still comes before a new topic that is only a grey box
    return sorted(new + more, key=lambda r: (r['aid'] not in front, front.index(r['aid']) if r['aid'] in front else 0, r['picture'] is False))[:COUNT]


def public_rows(db_path=None, products_dir=None, now=None):
    return [{'pack': r['aid'], 'title': r['title'], 'url': r['url']} for r in first(db_path, products_dir, now)]


def doubles(db_path=None, products_dir=None, now=None, rows=None):
    """(kept row, [rows to take off]) for the ONE open question, or None. A pack inside a live bundle is never offered."""
    import gumroad_bundles
    rows, live = _rows(db_path, products_dir, now) if rows is None else rows, auto.records(db_path)
    bundles = gumroad_bundles.rows(db_path)
    inside = {m for b in bundles if (live.get(b['aid']) or {}).get('state') == 'listed' for m in b['members']}
    keep = set((auto.get(KEY, {}, db_path) or {}).get('keep') or [])
    for group in groups(rows, {b['aid'] for b in bundles}):
        off = [r for r in group[1:] if r['aid'] not in inside and r['aid'] not in keep]
        if off:
            return group[0], off[:3]
    return None


def answer(yes, aids, db_path=None):
    """Save the owner's answer for exactly the packs that were shown."""
    saved = auto.get(KEY, {}, db_path) or {}
    name = 'off' if yes else 'keep'
    auto.put(KEY, dict(saved, **{name: sorted(set(saved.get(name) or []) | {int(a) for a in aids})}), db_path)


def run(db_path=None, now=None, client=None, products_dir=None):
    """Take off what the owner said yes to. Returns the pack numbers taken off now."""
    import store_write
    saved = auto.get(KEY, {}, db_path) or {}
    todo = [a for a in saved.get('off') or [] if (auto.records(db_path).get(a) or {}).get('state') == 'listed']
    if not todo or not store_write.repairs.allowed(db_path) or store_write.waiting(db_path):
        return []
    client, day, done = client or store_write.client_for(db_path), auto.local_day(now), []
    if client is None:
        return []
    for aid in todo:
        pid = str(auto.records(db_path)[aid]['product_id'])
        with store_write.repairs.connect(db_path) as conn:
            conn.execute('BEGIN IMMEDIATE')
            used = store_write.repairs.used_products(conn, day)
            if pid not in used and len(used) >= store_write.DAILY:
                break
            conn.execute('INSERT OR IGNORE INTO listing_repairs(key,product_id,day,state,expected) VALUES(?,?,?,?,?)', (f'{pid}:shelf:{day}', pid, day, 'done', 'shelf'))
        try:
            auto.change_listing(aid, False, db_path, products_dir, now, client)
        except store_write.ERRORS:
            break
        if auto.records(db_path)[aid]['state'] != 'disabled':      # taking off twice is harmless: the next run tries again
            break
        done.append(aid)
    if done:
        auto.put('shelf_done', (auto.get('shelf_done', [], db_path) or []) + done, db_path)
    return done


def evening_line(db_path=None, now=None):
    done = auto.get('shelf_done', [], db_path) or []
    return ('Mee yes tho teesesanu: ' + ', '.join(f'#{a}' for a in done) + ' (/relist N tho tirigi)') if done else ''


def mark_reported(db_path=None):
    auto.put('shelf_done', [], db_path)


def main(argv=None):
    import argparse
    parser = argparse.ArgumentParser(description='First 8 products as public JSON (no prices).')
    parser.add_argument('--out')
    args = parser.parse_args(argv)
    text = json.dumps(public_rows(), indent=1, ensure_ascii=False)
    if args.out:
        with open(args.out, 'w', encoding='utf-8') as handle:
            handle.write(text + '\n')
    else:
        print(text)
    return 0


if __name__ == '__main__':
    sys.exit(main())
