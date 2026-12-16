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


def empty_reasons(db_path=None):
    """B12-F: why nothing is ready to list, from saved state only: {'truth': packs held by the truth / quality
    gates, 'council': packs waiting for the buyer council (AI), 'approval': product Drafts waiting for a decision}."""
    import sqlite3
    import guardrails
    import gumroad_autolist
    out = {"truth": 0, "council": 0, "approval": 0}
    conn = guardrails.connect(db_path)
    try:
        def count(sql, *names):
            if all(conn.execute("SELECT 1 FROM sqlite_master WHERE name=?", (n,)).fetchone() for n in names):
                return conn.execute(sql).fetchone()[0]
            return 0
        held = {r[0] for r in conn.execute("SELECT approval_id FROM product_builds WHERE status='needs_fix'")} \
            if conn.execute("SELECT 1 FROM sqlite_master WHERE name='product_builds'").fetchone() else set()
        if conn.execute("SELECT 1 FROM sqlite_master WHERE name='gumroad_settings'").fetchone():
            for key, value in conn.execute("SELECT key, value FROM gumroad_settings WHERE key LIKE 'truth_hold_%'"):
                if value not in ("null", "", "{}"):
                    try:
                        held.add(int(key.rsplit("_", 1)[1]))
                    except ValueError:
                        pass
        out["truth"] = len(held)
        out["council"] = count("SELECT COUNT(*) FROM product_deliveries WHERE status='waiting_ai'", "product_deliveries")
        out["approval"] = count("SELECT COUNT(*) FROM approvals WHERE status='pending' AND kind='public_draft'",
                                "approvals")
    except sqlite3.Error:
        pass
    finally:
        conn.close()
    return out


def empty_line(db_path=None):
    """'Ready to list: 0 — truth hold 3 · council 1 · waiting approval 4; meeru: /todo' ('' when nothing explains it).
    The owner action is named only when the owner can act (Drafts waiting); holds and the council are robot work."""
    r = empty_reasons(db_path)
    parts = [f"{name} {r[key]}" for key, name in (("truth", "truth hold"), ("council", "council"),
                                                   ("approval", "waiting approval")) if r[key]]
    if not parts:
        return ""
    action = "meeru: /todo lo Drafts approve cheyandi" if r["approval"] else "robot fix chestundi, meeru emi cheyakkarledu"
    return "Ready to list: 0 — " + " · ".join(parts) + "; " + action


def line(db_path=None, products_dir=None, now=None):
    try:
        c = counts(db_path, products_dir, now)
    except Exception:
        return ""   # the evening card must never fail because of this line
    if not c["ready"]:   # B12-F: an empty shelf always says why
        try:
            why = empty_line(db_path)
        except Exception:
            why = ""
        if why:
            return why + (f" · listed today {c['today']} · total {c['total']}" if c["today"] or c["total"] else "")
    if not (c["ready"] or c["today"] or c["total"]):
        return ""
    return f"Ready to list: {c['ready']} · listed today {c['today']} · total {c['total']}"
