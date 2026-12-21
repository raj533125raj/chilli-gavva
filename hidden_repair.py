"""Republish robot-owned unpublished listings through existing guards and daily slots."""
import gumroad_autolist as auto


def run(db_path=None, products_dir=None, now=None, client=None, send=None):
    import guardrails
    import public_store
    if not auto.enabled(db_path) or not guardrails.automation_allowed(db_path) or client is None:
        return []
    snapshot = auto.get(public_store.STATE_KEY, {}, db_path) or {}
    if snapshot.get('day') != auto.local_day(now):
        return []  # old store evidence never authorizes a new publish
    records = auto.records(db_path)
    out = []
    for entry in snapshot.get('hidden') or []:
        if not str(entry.get('reason', '')).startswith('unpublished'):
            continue
        aid = next((a for a, r in records.items() if r.get('product_id') == entry.get('id') and r.get('state') == 'listed'), None)
        if aid is None:
            continue  # never revive intentionally disabled or foreign products
        result = auto.change_listing(aid, True, db_path, products_dir, now, client, send, repair_hidden=True)
        out.append((aid, result))
        # Existing notice queue obeys the same card/dedup policy as all listing actions.
        if 'malli pettanu ✅' in result:
            with auto.connect(db_path) as conn:
                conn.execute('INSERT OR IGNORE INTO gumroad_notices(event_key,text,sent) VALUES(?,?,0)',
                             ('hidden-repair:'+auto.local_day(now)+':'+str(aid), result))
    return out
