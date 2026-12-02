"""CNC-1: one evening-card line for the READY -> listed flow.

    Ready to list: 6 · listed today 2 · total 4

"Ready to list" counts the private upload packs (product.zip + listing.txt, the same discovery the robot's
autolist uses) that are not on the owner's store yet. "listed today" is the robot's Gumroad listings of the
owner's local day (free samples count, max 2/day). "total" is every pack with a saved store link. Read-only,
no network, no AI.
"""
from __future__ import annotations

from pathlib import Path


def counts(db_path=None, products_dir=None, now=None):
    import gumroad_autolist
    import sell_ready
    import selltest
    import tg_listed
    import guardrails
    listed = set(tg_listed.listed_ids(db_path))
    if products_dir is None and guardrails._TEST_DATABASE is not None:
        products_dir = Path(guardrails._TEST_DATABASE.name) / "products"   # tests never read the real packs
    products = Path(selltest.products_root(products_dir))
    try:
        ready = {aid for aid, _title, _path in sell_ready.find_all_ready_packs(products) if aid is not None}
    except OSError:
        ready = set()
    try:
        today = gumroad_autolist.listed_today(db_path, now)
    except Exception:
        today = 0
    return {"ready": len(ready - listed), "today": today, "total": len(listed)}


def line(db_path=None, products_dir=None, now=None):
    try:
        c = counts(db_path, products_dir, now)
    except Exception:
        return ""   # the evening card must never fail because of this line
    if not (c["ready"] or c["today"] or c["total"]):
        return ""
    return f"Ready to list: {c['ready']} · listed today {c['today']} · total {c['total']}"
