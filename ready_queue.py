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
            for key, value in conn.execute("SELECT key, value FROM gumroad_settings WHERE key LIKE 'truth_hold_%' OR key LIKE 'text_hold_%'"):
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


BLOCK_WORDS = {
    "title": "title same undi", "truth": "page text files tho match kaaledu", "text": "listing text sari ledu",
    "quality": "quality check pass kaaledu", "files": "files purthi kaaledu", "buyer": "buyer check pass kaaledu",
    "tried": "ee roju already try ayyindi"}


def _short(reason):
    """The robot's own reason words, without the detail after ':' or ';' (it can hold title words)."""
    import re
    return re.split(r"[;:]", str(reason or ""))[0].strip()[:60]


def why_not_listed(db_path=None, now=None):
    """R1-A-4: the ONE real reason nothing was listed today, in plain words ('' when something was listed).
    From saved state only: no network, no titles, no private text."""
    import guardrails
    import gumroad_autolist as auto
    if auto.listed_today(db_path, now):
        return ""
    if not guardrails.automation_allowed(db_path):
        return "robot pause lo undi"
    if auto.get("owner_off", False, db_path) is True:
        return "/autolist meeru OFF chesaru"
    waiting = auto.unclear(db_path)
    if waiting:
        return f"Pack #{waiting[0]} Gumroad result robot malli check chestundi"
    probe = auto.get("probe", {}, db_path) or {}
    if probe.get("ok") is not True:
        return "Gumroad test OK kaaledu: " + _short(probe.get("reason") or "inka run avvaledu")
    if auto.get("enabled", False, db_path) is not True:
        return "Autolist OFF lo undi"
    day = auto.local_day(now)
    fail = auto.get("last_fail", {}, db_path) or {}
    rows = auto.records(db_path).values()
    failed = sum(r["state"] == "failed" and r["day"] == day for r in rows)
    if failed and fail.get("day") == day:
        return f"{failed} pack try fail ayyindi: " + _short(fail.get("reason"))
    last = auto.get("autolist_run", {}, db_path) or {}
    if last.get("day") != day:
        return ("list step madhyalo aagindi; next run malli chestundi" if auto.get("autolist_started", "", db_path) == day
                else "list step inka run avvaledu")
    if last.get("stop") == "api":
        return "Gumroad list chadavaledu; next run malli chestundi"
    if last.get("stop") == "slots":
        return "ee roju 2 slots vadesam"
    blocks = {}
    for code in (last.get("blocks") or {}).values():
        blocks[code] = blocks.get(code, 0) + 1
    if blocks:
        code, n = max(blocks.items(), key=lambda row: (row[1], row[0]))
        rest = sum(blocks.values()) - n
        return f"{n} packs {BLOCK_WORDS.get(code, code)}" + (f" (inka {rest} vere reason)" if rest else "")
    spent = sum(r["state"] == "failed" and r["tries"] >= 2 for r in rows)
    if spent:
        return f"{spent} packs 2 sarlu fail ayyayi; kotha pack ledu"
    return "kotha ready pack ledu"


def log_line(db_path=None, now=None):
    """The GitHub step log line (public log: counts and the plain reason only)."""
    try:
        import gumroad_autolist
        why = why_not_listed(db_path, now)
        return f"Autolist: listed {gumroad_autolist.listed_today(db_path, now)}/2" + (" - " + why if why else "")
    except Exception as exc:
        return "Autolist: reason chadavaledu (" + type(exc).__name__ + ")"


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
    text = f"Ready to list: {c['ready']} · listed today {c['today']} · total {c['total']}"
    if c["ready"] and not c["today"]:   # R1-A-4: 0 listed always says why
        try:
            why = why_not_listed(db_path, now)
        except Exception:
            why = ""
        text += " (" + why + ")" if why else ""
    return text
